"""Calibrate on separate excerpts, then evaluate both local music matchers.

Uses real open-licensed recordings with controlled distortions, not a physical
microphone benchmark. The two unknown songs are disjoint between calibration/test.
"""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import time
import wave
from zipfile import ZIP_DEFLATED, ZipFile
import numpy as np
from app.services.landmark_fingerprint import fingerprint_wav
from app.services.local_recognition import candidates, load_references
from app.services.mfcc_dtw import mfcc_features, read_pcm
from tools.recognition_benchmark_inputs import benchmark_inputs


def pcm16_bytes(samples):
    return np.clip(samples * 32768, -32768, 32767).astype("<i2").tobytes()


def write_wav(path, samples):
    write_pcm16_wav(path, pcm16_bytes(samples))


def write_pcm16_wav(path, pcm):
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(11025)
        audio.writeframes(pcm)


def choose_threshold(rows):
    qualities = sorted({row["score"] for row in rows})
    thresholds = [0.000001, 1.000001] + [
        (left + right) / 2 for left, right in zip(qualities, qualities[1:]) if right > 0
    ]

    def objective(threshold):
        positive = [row for row in rows if row["expected"] is not None]
        negative = [row for row in rows if row["expected"] is None]
        recall = sum(
            row["predicted"] == row["expected"] and row["score"] >= threshold for row in positive
        ) / max(1, len(positive))
        rejection = sum(row["score"] < threshold for row in negative) / max(1, len(negative))
        return ((recall + rejection) / 2, rejection, threshold)

    return max(thresholds, key=objective)


def summarize(rows):
    total = len(rows)
    known = [row for row in rows if row["expected"] is not None]
    unknown = [row for row in rows if row["expected"] is None]
    tp = sum(row["predicted"] == row["expected"] for row in known)
    fp = sum(row["predicted"] is not None and row["predicted"] != row["expected"] for row in rows)
    false_unknown = sum(row["predicted"] is not None for row in unknown)
    return {
        "queries": total,
        "known_queries": len(known),
        "unknown_queries": len(unknown),
        "top1_accuracy": round(
            sum(row["predicted"] == row["expected"] for row in rows) / max(1, total), 6
        ),
        "known_recall": round(tp / max(1, len(known)), 6),
        "precision": round(tp / max(1, tp + fp), 6),
        "unknown_false_accept_rate": round(false_unknown / max(1, len(unknown)), 6),
        "latency_ms_p50": round(float(np.percentile([row["elapsed_ms"] for row in rows], 50)), 3),
        "latency_ms_p95": round(float(np.percentile([row["elapsed_ms"] for row in rows], 95)), 3),
    }


def query_windows(duration, split, *, full_reference=False):
    if full_reference and duration >= 16:
        last = duration - 8.025
        if split == "calibration":
            return [("calibration", last * 0.28)]
        return [("early", last * 0.12), ("middle", last * 0.56), ("late", last)]
    if split == "calibration":
        return [("calibration", 3.137)]
    windows = [("early", 20.319), ("early", 30.173)]
    middle, late = max(60.4, duration * 0.6), duration - 8.25
    if middle + 8 <= duration and late - middle >= 8:
        windows.append(("middle", middle))
    if late >= 60:
        windows.append(("late", late))
    return windows


def build_reference_bundle(target, references, query_points, *, full_reference=False):
    """Write each recording to the NPZ as it is extracted to bound peak memory."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".npz", delete=False) as temporary:
        temp_path = Path(temporary.name)
    max_seconds = 0
    try:
        with ZipFile(temp_path, "w", compression=ZIP_DEFLATED, compresslevel=1) as bundle:

            def write_array(name, value):
                with bundle.open(f"{name}.npy", "w", force_zip64=True) as destination:
                    np.lib.format.write_array(destination, value, allow_pickle=False)

            for index, (track, path) in enumerate(references):
                limit = None if full_reference else 120
                points = fingerprint_wav(path, max_points=200000, max_seconds=limit)
                samples = read_pcm(path, max_seconds=limit)
                write_array(
                    f"hashes_{index}", np.array([digest for digest, _ in points], dtype="U16")
                )
                write_array(
                    f"offsets_{index}", np.array([offset for _, offset in points], dtype=np.int32)
                )
                write_array(f"mfcc_{index}", mfcc_features(samples))
                max_seconds = max(max_seconds, round(len(samples) / 11025, 3))
                if (index + 1) % 25 == 0 or index + 1 == len(references):
                    print(
                        f"Indexed {index + 1}/{len(references)} for Landmark and MFCC + DTW",
                        flush=True,
                    )
            metadata = {
                "version": 1,
                "tracks": [track for track, _ in references],
                "landmark_query_points": query_points,
            }
            write_array("metadata", np.array(json.dumps(metadata, ensure_ascii=False)))
        temp_path.replace(target)
    finally:
        temp_path.unlink(missing_ok=True)
    return max_seconds


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sources = cli.add_mutually_exclusive_group()
    sources.add_argument("--manifest", type=Path, default=Path("data/recognition/manifest.json"))
    sources.add_argument("--catalog", type=Path)
    cli.add_argument("--unknown-manifest", type=Path)
    cli.add_argument("--benchmark-sample-per-genre", type=int, default=0)
    cli.add_argument("--reference-limit", type=int)
    cli.add_argument(
        "--full-reference",
        action="store_true",
        help="Index each WAV through the end of the recording",
    )
    cli.add_argument(
        "--calibration-only",
        action="store_true",
        help="Build the runtime index and thresholds without a separate accuracy test",
    )
    cli.add_argument("--output", type=Path, default=Path("artifacts/recognition_evaluation.json"))
    cli.add_argument("--bundle", type=Path, default=Path("artifacts/local_recognition.npz"))
    cli.add_argument(
        "--landmark-query-points", type=int, default=700, choices=(400, 700, 1000, 1600)
    )
    cli.add_argument(
        "--hard-calibration",
        action="store_true",
        help="Include 0 dB noise in calibration, using a separate random stream",
    )
    args = cli.parse_args()
    if args.catalog and not args.unknown_manifest:
        cli.error("--catalog requires --unknown-manifest")
    if args.benchmark_sample_per_genre < 0 or (
        args.reference_limit is not None and args.reference_limit < 2
    ):
        cli.error("Invalid benchmark sample size or reference limit")
    manifest = args.catalog or args.manifest
    try:
        references, unknown, benchmark_tracks, known_count = benchmark_inputs(
            manifest,
            args.unknown_manifest,
            catalog=args.catalog is not None,
            reference_limit=args.reference_limit,
            per_genre=args.benchmark_sample_per_genre,
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        cli.error(str(exc))
    started = time.perf_counter()
    target = args.bundle
    max_reference_seconds = build_reference_bundle(
        target, references, args.landmark_query_points, full_reference=args.full_reference
    )
    index_seconds = time.perf_counter() - started
    indexed = load_references(str(target))
    rows = []
    rng = np.random.default_rng(20261119)
    calibration_noise = np.random.default_rng(20261120)
    calibration_conditions = ["clean", "noise_10db"]
    if args.hard_calibration:
        calibration_conditions.append("noise_0db")
    splits = [("calibration", calibration_conditions)]
    if not args.calibration_only:
        splits.append(("test", ["clean", "gain_03", "noise_10db", "noise_0db"]))
    with tempfile.TemporaryDirectory(prefix="mdvn-benchmark-") as temp:
        wav = Path(temp) / "query.wav"
        for split, conditions in splits:
            for track, path in benchmark_tracks:
                if track["role"] not in ("reference", f"{split}_unknown"):
                    continue
                samples = read_pcm(path, max_seconds=None if args.full_reference else 120)
                for position, offset in query_windows(
                    len(samples) / 11025, split, full_reference=args.full_reference
                ):
                    begin = int(offset * 11025)
                    original = samples[begin : begin + 8 * 11025]
                    if len(original) != 8 * 11025:
                        cli.error("A recording is too short for the declared query protocol")
                    for condition in conditions:
                        query = original.copy()
                        if condition == "gain_03":
                            query *= 0.3
                        if condition.startswith("noise_"):
                            snr = 10 if condition == "noise_10db" else 0
                            rms = np.sqrt(np.mean(query * query))
                            noise_rng = (
                                calibration_noise
                                if split == "calibration" and condition == "noise_0db"
                                else rng
                            )
                            query += noise_rng.normal(0, rms / (10 ** (snr / 20)), len(query))
                        pcm = pcm16_bytes(query)
                        query_hash = sha256(pcm).hexdigest()
                        write_pcm16_wav(wav, pcm)
                        for method in ("landmark", "mfcc_dtw"):
                            started = time.perf_counter()
                            matches = candidates(wav, indexed, method)
                            elapsed = (time.perf_counter() - started) * 1000
                            best = matches[0] if matches else {"id": None, "score": 0.0}
                            rows.append(
                                {
                                    "split": split,
                                    "method": method,
                                    "track": track["id"],
                                    "condition": condition,
                                    "position": position,
                                    "offset_seconds": offset,
                                    "expected": track["id"]
                                    if track["role"] == "reference"
                                    else None,
                                    "predicted": best["id"],
                                    "score": best["score"],
                                    "elapsed_ms": elapsed,
                                    "query_sha256": query_hash,
                                }
                            )
                print(f"{split}: {track['title']} ({len(rows)} results recorded)", flush=True)
    thresholds = {
        method: choose_threshold(
            [row for row in rows if row["method"] == method and row["split"] == "calibration"]
        )
        for method in ("landmark", "mfcc_dtw")
    }
    for row in rows:
        if row["score"] < thresholds[row["method"]]:
            row["predicted"] = None
    results = {}
    calibration = {}
    for method in thresholds:
        test = [row for row in rows if row["split"] == "test" and row["method"] == method]
        calibration[method] = summarize(
            [row for row in rows if row["split"] == "calibration" and row["method"] == method]
        )
        results[method] = {"threshold": thresholds[method]}
        if test:
            results[method].update(
                {
                    **summarize(test),
                    "conditions": {
                        condition: summarize([row for row in test if row["condition"] == condition])
                        for condition in sorted({row["condition"] for row in test})
                    },
                    "positions": {
                        position: summarize([row for row in test if row["position"] == position])
                        for position in sorted({row["position"] for row in test})
                    },
                }
            )
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": str(manifest),
        "reference_tracks": len(references),
        "max_reference_seconds": max_reference_seconds,
        "benchmarked_known_tracks": known_count,
        "manifest_sha256": sha256(manifest.read_bytes()).hexdigest(),
        "index_seconds": round(index_seconds, 3),
        "index_bytes": target.stat().st_size,
        "protocol": "8-second excerpts; calibration at 3.137s; disjoint tests at 20.319/30.173s and after 60s when long enough; distinct unknown recordings; seed=20261119",
        "threshold_selection": "Maximize calibration balanced known-recall/unknown-rejection; test never used to select threshold",
        "evaluation_scope": "calibration_only" if args.calibration_only else "calibration_and_test",
        "landmark_query_points": args.landmark_query_points,
        "calibration_conditions": calibration_conditions,
        "calibration": calibration,
        "results": results,
        "limitations": [
            "Results apply to this catalog and query sample",
            "Controlled digital noise/gain, not physical microphone recordings",
            "No learned neural audio model; MFCC-DTW is a signal-processing baseline",
            f"References are indexed for at most {max_reference_seconds:g} seconds per file",
        ],
    }
    if args.unknown_manifest:
        report["unknown_manifest_sha256"] = sha256(args.unknown_manifest.read_bytes()).hexdigest()
    if args.full_reference:
        report["protocol"] = (
            "8-second excerpts from complete recordings, with disjoint known offsets and unknown recordings"
        )
        report["limitations"][-1] = "References cover each WAV through the end of the recording"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    with args.output.with_suffix(".csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
