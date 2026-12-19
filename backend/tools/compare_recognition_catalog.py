"""Build three recognizers on a shared catalog and compare identical test clips."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile
from uuid import UUID
import wave


METHODS = ("landmark", "mfcc_dtw", "audio_embedding")
QUERY_FIELDS = (
    "split",
    "track",
    "position",
    "offset_seconds",
    "condition",
    "expected",
    "query_sha256",
)


def comparison_report(classic_path, clap_path):
    classic = json.loads(classic_path.read_text(encoding="utf-8"))
    ai = json.loads(clap_path.read_text(encoding="utf-8"))
    for key in (
        "manifest_sha256",
        "unknown_manifest_sha256",
        "reference_tracks",
        "benchmarked_known_tracks",
    ):
        if classic[key] != ai[key]:
            raise ValueError(f"The two evaluations disagree on {key}")

    trials = {method: Counter() for method in METHODS}
    for report in (classic_path, clap_path):
        with report.with_suffix(".csv").open(encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file):
                if not row["query_sha256"]:
                    raise ValueError("Missing audio checksum for a benchmark query")
                trials[row["method"]][tuple(row[field] for field in QUERY_FIELDS)] += 1
    if not trials["landmark"] or any(
        trials[method] != trials["landmark"] for method in METHODS[1:]
    ):
        raise ValueError("The recognizers did not receive the same audio queries")

    stats_by_method = {**classic["results"], **ai["results"]}
    ranked = []
    for method in METHODS:
        stats = stats_by_method[method]
        recall = stats["known_recall"]
        false_accept = stats["unknown_false_accept_rate"]
        ranked.append(
            {
                "method": method,
                "known_recall": recall,
                "unknown_false_accept_rate": false_accept,
                "balanced_score": round((recall + 1 - false_accept) / 2, 6),
                "latency_ms_p95": stats["latency_ms_p95"],
            }
        )
    ranked.sort(
        key=lambda result: (
            -result["balanced_score"],
            result["unknown_false_accept_rate"],
            result["latency_ms_p95"],
        )
    )
    return {
        "reference_tracks": classic["reference_tracks"],
        "benchmarked_known_tracks": classic["benchmarked_known_tracks"],
        "known_test_queries": classic["results"]["landmark"]["known_queries"],
        "unknown_test_queries": classic["results"]["landmark"]["unknown_queries"],
        "matching_audio_verified": True,
        "leading_method_on_this_test": ranked[0]["method"],
        "selection_rule": "Mean of known-track recall and unknown-track rejection; ties favor fewer false accepts, then lower P95 latency.",
        "methods": ranked,
        "limitations": [
            "The automatic test uses excerpts and simulated degradation. Confirm the result through physical microphone recordings.",
            "Use representative out-of-catalog songs, distinct between calibration and testing; several excerpts of one song are not several independent songs.",
        ],
    }


def verify_full_catalog(catalog, classic_path, clap_path, classic_bundle, clap_bundle):
    import numpy as np
    from app.core.auth import AuthContext, AuthenticatedUser, get_auth_context
    from app.core.config import Settings, get_settings
    from app.main import create_app
    from fastapi.testclient import TestClient

    document = json.loads(catalog.read_text(encoding="utf-8"))
    if document.get("reference_coverage") != "full_recording":
        raise ValueError("Expected a catalog of complete recordings")
    tracks = document["tracks"]
    expected = [(track["id"], track["sha256"], track["duration_seconds"]) for track in tracks]
    with (
        np.load(classic_bundle, allow_pickle=False) as classic,
        np.load(clap_bundle, allow_pickle=False) as ai,
    ):
        for bundle in (classic, ai):
            metadata = json.loads(str(bundle["metadata"]))
            actual = [
                (track["id"], track["sha256"], track["duration_seconds"])
                for track in metadata["tracks"]
            ]
            if actual != expected:
                raise ValueError(
                    "The index does not contain the exact full recordings in the catalog"
                )
        offsets, track_indices = ai["offsets"], ai["track_indices"]
        last_windows = np.full(len(tracks), -np.inf)
        np.maximum.at(last_windows, track_indices, offsets)
        for index, (_, _, duration) in enumerate(expected):
            if abs(last_windows[index] - max(0, duration - 8)) > 0.002:
                raise ValueError("CLAP reference does not cover the end of the WAV")
            frames = (round(duration * 11025) - 1024) // 512 + 1
            if classic[f"mfcc_{index}"].shape != (frames, 13):
                raise ValueError("MFCC reference does not cover the end of the WAV")

    matches = {}
    for report in (classic_path, clap_path):
        with report.with_suffix(".csv").open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                offset = float(row["offset_seconds"])
                if (
                    row["split"] == "test"
                    and row["condition"] == "clean"
                    and offset > 45
                    and row["expected"]
                    and row["expected"] == row["predicted"]
                ):
                    matches.setdefault((row["expected"], offset), set()).add(row["method"])
    landmark_matches = [key for key, methods in matches.items() if "landmark" in methods]
    expected_id, offset = max(landmark_matches, key=lambda key: (len(matches[key]), key[1]))
    track = next(track for track in tracks if track["id"] == expected_id)
    clip = io.BytesIO()
    with (
        wave.open(str(catalog.parent / track["file"]), "rb") as source,
        wave.open(clip, "wb") as target,
    ):
        target.setparams(source.getparams())
        source.setpos(int(offset * source.getframerate()))
        target.writeframes(source.readframes(8 * source.getframerate()))

    app = create_app()
    settings = Settings(
        recognition_local_bundle=str(classic_bundle),
        recognition_local_evaluation=str(classic_path),
        recognition_embedding_bundle=str(clap_bundle),
        recognition_embedding_evaluation=str(clap_path),
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_auth_context] = lambda: AuthContext(
        user=AuthenticatedUser(id=UUID(int=1)), access_token="local-smoke-test"
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/identify/local/compare?include_embedding=true",
            files={"file": ("late-clip.wav", clip.getvalue(), "audio/wav")},
        )
    response.raise_for_status()
    results = response.json()["results"]
    if {row["method"] for row in results} != set(METHODS) or not any(
        row["method"] == "landmark" and row["track_id"] == track["id"] for row in results
    ):
        raise ValueError("The three-method endpoint failed to verify the late clip")
    return {
        "expected_title": track["title"],
        "expected_track_id": track["id"],
        "start_seconds": offset,
        "results": results,
    }


def activate_local_environment(classic_path, clap_path, classic_bundle, clap_bundle):
    env_file = Path(".env.local")
    raw = env_file.read_bytes()
    newline = b"\r\n" if b"\r\n" in raw else b"\n"
    paths = {
        b"RECOGNITION_LOCAL_BUNDLE": classic_bundle,
        b"RECOGNITION_LOCAL_EVALUATION": classic_path,
        b"RECOGNITION_EMBEDDING_BUNDLE": clap_bundle,
        b"RECOGNITION_EMBEDDING_EVALUATION": clap_path,
    }
    lines = []
    for line in raw.splitlines():
        if line.partition(b"=")[0].strip() not in paths:
            lines.append(line)
    lines.extend(
        key + b"=" + path.resolve().relative_to(Path.cwd()).as_posix().encode("utf-8")
        for key, path in paths.items()
    )
    with NamedTemporaryFile(dir=env_file.parent, delete=False) as temporary:
        temporary.write(newline.join(lines) + newline)
        path = Path(temporary.name)
    try:
        path.replace(env_file)
    finally:
        path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--catalog", type=Path, default=Path("data/vietnamese-modern-800/catalog.json")
    )
    parser.add_argument(
        "--unknown-manifest", type=Path, default=Path("data/recognition/manifest.json")
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("data/vietnamese-modern-800/comparison")
    )
    parser.add_argument(
        "--cache-dir", type=Path, default=Path("data/vietnamese-modern-800/clap-cache")
    )
    parser.add_argument("--sample-per-genre", type=int, default=8)
    parser.add_argument("--reference-limit", type=int, help="Use a smaller catalog for a smoke run")
    parser.add_argument(
        "--full-reference", action="store_true", help="Index complete WAV recordings"
    )
    parser.add_argument(
        "--activate-local",
        action="store_true",
        help="Switch the local app after verifying full indexes",
    )
    parser.add_argument(
        "--cuda-torch-dir", type=Path, help="Optional isolated Windows PyTorch CUDA installation"
    )
    args = parser.parse_args()
    if args.sample_per_genre < 0 or (args.reference_limit is not None and args.reference_limit < 2):
        parser.error("Invalid sample size or reference limit")
    if args.activate_local and (not args.full_reference or args.reference_limit is not None):
        parser.error("Activation requires all complete recordings")
    if args.full_reference:
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        if catalog.get("reference_coverage") != "full_recording" or catalog.get("count") != len(
            catalog["tracks"]
        ):
            parser.error("This is not a catalog of verified complete recordings")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    common = [
        "--catalog",
        str(args.catalog),
        "--unknown-manifest",
        str(args.unknown_manifest),
        "--benchmark-sample-per-genre",
        str(args.sample_per_genre),
    ]
    if args.reference_limit is not None:
        common += ["--reference-limit", str(args.reference_limit)]
    if args.full_reference:
        common.append("--full-reference")
    classic_path = args.output_dir / "classic-evaluation.json"
    clap_path = args.output_dir / "clap-evaluation.json"
    classic_bundle = args.output_dir / "classic-index.npz"
    clap_bundle = args.output_dir / "clap-index.npz"
    env = dict(os.environ)
    # The DTW implementation makes many small matrix products.
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    classic_command = [
        sys.executable,
        "-X",
        "utf8",
        "-m",
        "tools.evaluate_recognition",
        *common,
        "--hard-calibration",
        "--bundle",
        str(classic_bundle),
        "--output",
        str(classic_path),
    ]
    clap_args = [
        *common,
        "--cache-dir",
        str(args.cache_dir),
        "--bundle",
        str(clap_bundle),
        "--output",
        str(clap_path),
    ]
    clap_cpu = [sys.executable, "-X", "utf8", "-m", "tools.evaluate_audio_embedding", *clap_args]
    clap_command = clap_cpu
    if args.cuda_torch_dir and (args.cuda_torch_dir / "torch").is_dir():
        clap_command = [
            sys.executable,
            "-X",
            "utf8",
            "-c",
            "import sys; sys.path.insert(0, sys.argv.pop(1)); "
            "from tools.evaluate_audio_embedding import main; main()",
            str(args.cuda_torch_dir.resolve()),
            *clap_args,
            "--device",
            "cuda",
        ]

    manifest_hash = sha256(args.catalog.read_bytes()).hexdigest()
    unknown_hash = sha256(args.unknown_manifest.read_bytes()).hexdigest()

    def existing(bundle, report):
        try:
            data = json.loads(report.read_text(encoding="utf-8"))
            return (
                bundle.is_file()
                and report.with_suffix(".csv").is_file()
                and data["manifest_sha256"] == manifest_hash
                and data["unknown_manifest_sha256"] == unknown_hash
                and data["reference_tracks"] == len(catalog["tracks"])
                and data["evaluation_scope"] == "calibration_and_test"
            )
        except (OSError, KeyError, ValueError):
            return False

    if args.full_reference and not args.reference_limit:
        needs_clap = not existing(clap_bundle, clap_path)
        classic_job = (
            None
            if existing(classic_bundle, classic_path)
            else subprocess.Popen(classic_command, env=env)
        )
        try:
            if needs_clap:
                try:
                    subprocess.run(clap_command, check=True, env=env)
                except subprocess.CalledProcessError:
                    if clap_command is clap_cpu:
                        raise
                    print("CUDA failed, resuming CLAP on CPU", flush=True)
                    subprocess.run(clap_cpu, check=True, env=env)
        finally:
            if classic_job is not None:
                code = classic_job.wait()
        if classic_job is not None and code:
            raise subprocess.CalledProcessError(code, classic_command)
    else:
        subprocess.run(classic_command, check=True, env=env)
        subprocess.run(clap_command, check=True, env=env)

    comparison = comparison_report(classic_path, clap_path)
    if args.activate_local:
        comparison["full_recording_api_check"] = verify_full_catalog(
            args.catalog, classic_path, clap_path, classic_bundle, clap_bundle
        )
    output = args.output_dir / "comparison.json"
    output.write_text(json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.activate_local:
        activate_local_environment(classic_path, clap_path, classic_bundle, clap_bundle)
        print(
            "Activated one verified full-recording catalog for all three local recognizers",
            flush=True,
        )
    print(f"Comparison saved to {output}", flush=True)
    print(json.dumps(comparison, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
