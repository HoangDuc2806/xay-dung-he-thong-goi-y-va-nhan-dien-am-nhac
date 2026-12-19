"""Index and calibrate pretrained CLAP, then test on the existing disjoint query protocol.

No fine-tuning. Same 8-second excerpts/noise streams as evaluate_recognition --hard-calibration.
"""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import time
import numpy as np
from app.core.config import Settings
from app.services.audio_embedding import (
    MODEL_ID,
    REVISION,
    PROTOCOL,
    ClapEncoder,
    windows,
    rank_embeddings,
    file_hash,
    unit_vectors,
    SAMPLE_RATE,
    WINDOW_SECONDS,
)
from app.services.mfcc_dtw import read_pcm
from tools.evaluate_recognition import pcm16_bytes, query_windows, summarize
from tools.recognition_benchmark_inputs import benchmark_inputs


def calibrate(rows):
    if not any(r["expected"] is None for r in rows) or not any(
        r["expected"] is not None for r in rows
    ):
        raise ValueError("Calibration requires known and unknown recordings")
    scores = sorted({r["score"] for r in rows})
    thresholds = [0.0, 1.000001] + [(a + b) / 2 for a, b in zip(scores, scores[1:])]

    def quality(threshold, margin):
        known = [r for r in rows if r["expected"] is not None]
        unknown = [r for r in rows if r["expected"] is None]
        accepts = lambda r: r["score"] >= threshold and r["margin"] >= margin
        recall = sum(accepts(r) and r["predicted"] == r["expected"] for r in known) / len(known)
        reject = sum(not accepts(r) for r in unknown) / len(unknown)
        return ((recall + reject) / 2, reject, threshold, margin)

    best = max((quality(t, m) for t in thresholds for m in (0.0, 0.01, 0.02, 0.04, 0.06)))
    return {"threshold": best[2], "margin": best[3], "balanced_accuracy": best[0]}


def encode_reference(path, encoder, cache_dir, checkpoint, *, full_reference=False):
    segments, offsets = windows(read_pcm(path, max_seconds=None if full_reference else 120))
    if cache_dir is None:
        return encoder.encode(segments), offsets
    cached = cache_dir / f"{PROTOCOL}-{checkpoint}-{file_hash(path)}.npz"
    try:
        with np.load(cached, allow_pickle=False) as data:
            vectors = data["vectors"]
            if vectors.shape == (len(offsets), 512) and np.array_equal(data["offsets"], offsets):
                return unit_vectors(vectors), offsets
    except (OSError, ValueError, KeyError):
        pass
    vectors = encoder.encode(segments)
    with NamedTemporaryFile(dir=cache_dir, suffix=".npz", delete=False) as temporary:
        temp_path = Path(temporary.name)
    try:
        np.savez(temp_path, vectors=vectors, offsets=offsets)
        temp_path.replace(cached)
    finally:
        temp_path.unlink(missing_ok=True)
    return vectors, offsets


def main():
    config = Settings()
    cli = argparse.ArgumentParser(description=__doc__)
    sources = cli.add_mutually_exclusive_group()
    sources.add_argument("--manifest", type=Path, default=Path("data/recognition/manifest.json"))
    sources.add_argument(
        "--catalog", type=Path, help="Index the WAVs listed in a verified audio catalog"
    )
    cli.add_argument(
        "--unknown-manifest", type=Path, help="Separate manifest for recordings outside the catalog"
    )
    cli.add_argument(
        "--cache-dir", type=Path, help="Reuse completed reference vectors when restarting"
    )
    cli.add_argument(
        "--benchmark-sample-per-genre",
        type=int,
        default=0,
        help="Evaluate this many known recordings per genre; still indexes the whole catalog",
    )
    cli.add_argument(
        "--reference-limit", type=int, help="Index a smaller catalog for a local smoke run"
    )
    cli.add_argument(
        "--full-reference",
        action="store_true",
        help="Index each WAV through the end of the recording",
    )
    cli.add_argument(
        "--calibration-only",
        action="store_true",
        help="Build the runtime index without separate test queries",
    )
    cli.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    cli.add_argument("--model-dir", default=config.recognition_embedding_model_dir)
    cli.add_argument("--bundle", type=Path, default=Path(config.recognition_embedding_bundle))
    cli.add_argument("--output", type=Path, default=Path(config.recognition_embedding_evaluation))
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
    if args.cache_dir is not None:
        args.cache_dir.mkdir(parents=True, exist_ok=True)
    print(f"Loading pretrained CLAP on {args.device.upper()}...", flush=True)
    encoder = ClapEncoder(args.model_dir, device=args.device)
    checkpoint = json.loads((Path(args.model_dir) / "provenance.json").read_text(encoding="utf-8"))[
        "checkpoint_sha256"
    ]
    vectors = []
    offsets = []
    indices = []
    started = time.perf_counter()
    for index, (track, path) in enumerate(references):
        features, times = encode_reference(
            path, encoder, args.cache_dir, checkpoint, full_reference=args.full_reference
        )
        vectors.append(features)
        offsets.extend(times)
        indices.extend([index] * len(times))
        print(
            f"Indexed {index + 1}/{len(references)}: {track['title']} ({len(times)} windows)",
            flush=True,
        )
    vectors = np.concatenate(vectors)
    offsets = np.asarray(offsets, dtype=np.float32)
    indices = np.asarray(indices, dtype=np.int32)
    public = [track for track, _ in references]
    meta = {
        "protocol": PROTOCOL,
        "model_id": MODEL_ID,
        "model_revision": REVISION,
        "tracks": public,
        "manifest_sha256": file_hash(manifest),
        "window_seconds": 8,
        "hop_seconds": 4,
    }
    if args.unknown_manifest:
        meta["unknown_manifest_sha256"] = file_hash(args.unknown_manifest)
    index_seconds = time.perf_counter() - started
    rows = []
    rng = np.random.default_rng(20261119)
    calibration_noise = np.random.default_rng(20261120)
    splits = [("calibration", ["clean", "noise_10db", "noise_0db"])]
    if not args.calibration_only:
        splits.append(("test", ["clean", "gain_03", "noise_10db", "noise_0db"]))
    for split, conditions in splits:
        for track, path in benchmark_tracks:
            if track["role"] not in ("reference", f"{split}_unknown"):
                continue
            samples = read_pcm(path, max_seconds=None if args.full_reference else 120)
            for position, offset in query_windows(
                len(samples) / SAMPLE_RATE, split, full_reference=args.full_reference
            ):
                begin = int(offset * SAMPLE_RATE)
                original = samples[begin : begin + WINDOW_SECONDS * SAMPLE_RATE]
                if len(original) != WINDOW_SECONDS * SAMPLE_RATE:
                    cli.error(f"Recording too short for protocol: {track['id']}")
                for condition in conditions:
                    query = original.copy()
                    if condition == "gain_03":
                        query *= 0.3
                    if condition.startswith("noise_"):
                        snr = 10 if condition == "noise_10db" else 0
                        noise = (
                            calibration_noise
                            if split == "calibration" and condition == "noise_0db"
                            else rng
                        )
                        query += noise.normal(
                            0, np.sqrt(np.mean(query * query)) / (10 ** (snr / 20)), len(query)
                        )
                    # Same PCM16 quantization/clipping as the existing benchmark.
                    pcm = pcm16_bytes(query)
                    query = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
                    started = time.perf_counter()
                    segments, qt = windows(query)
                    ranked = rank_embeddings(
                        encoder.encode(segments), qt, vectors, offsets, indices, public
                    )
                    elapsed = (time.perf_counter() - started) * 1000
                    best = ranked[0]
                    rows.append(
                        {
                            "split": split,
                            "method": "audio_embedding",
                            "track": track["id"],
                            "condition": condition,
                            "position": position,
                            "offset_seconds": offset,
                            "expected": track["id"] if track["role"] == "reference" else None,
                            "predicted": best["id"],
                            "score": best["score"],
                            "margin": best["score"] - ranked[1]["score"],
                            "elapsed_ms": elapsed,
                            "query_sha256": sha256(pcm).hexdigest(),
                        }
                    )
            print(f"{split}: {track['title']} ({len(rows)} queries completed)", flush=True)
    calibration = calibrate([r for r in rows if r["split"] == "calibration"])
    for row in rows:
        row["raw_predicted"] = row["predicted"]
        if row["score"] < calibration["threshold"] or row["margin"] < calibration["margin"]:
            row["predicted"] = None
    test = [r for r in rows if r["split"] == "test"]
    args.bundle.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        args.bundle,
        metadata=np.array(json.dumps(meta, ensure_ascii=False)),
        vectors=vectors,
        offsets=offsets,
        track_indices=indices,
    )
    unknown_count = sum(track["role"] == "test_unknown" for track, _ in unknown)
    calibration_unknown_count = sum(track["role"] == "calibration_unknown" for track, _ in unknown)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "protocol": PROTOCOL,
        "model_id": MODEL_ID,
        "model_revision": REVISION,
        "training": "Pretrained checkpoint; no fine-tuning on benchmark",
        "reference_tracks": len(public),
        "reference_windows": len(vectors),
        "bundle_sha256": file_hash(args.bundle),
        "manifest_sha256": meta["manifest_sha256"],
        "index_seconds": round(index_seconds, 2),
        "benchmarked_known_tracks": known_count,
        "calibration": {
            **calibration,
            **summarize([r for r in rows if r["split"] == "calibration"]),
        },
        "evaluation_scope": "calibration_only" if args.calibration_only else "calibration_and_test",
        "results": {
            "audio_embedding": {
                **summarize(test),
                "conditions": {
                    c: summarize([r for r in test if r["condition"] == c])
                    for c in sorted({r["condition"] for r in test})
                },
            }
        }
        if test
        else {},
        "limitations": [
            "Semantic audio embeddings, not a dedicated neural fingerprint model",
            f"{len(public)} reference songs, {unknown_count} unknown test songs; not representative",
            "Controlled digital noise; not a physical microphone benchmark",
            "Model pretraining overlap with public recordings is unknown",
            f"Calibration uses {calibration_unknown_count} unknown recording(s); thresholds need broader validation",
        ],
    }
    if args.unknown_manifest:
        report["unknown_manifest_sha256"] = meta["unknown_manifest_sha256"]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    with args.output.with_suffix(".csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(report["results"], indent=2), flush=True)


if __name__ == "__main__":
    main()
