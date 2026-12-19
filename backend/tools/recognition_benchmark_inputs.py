"""Read and sample the same recordings for each recognition benchmark."""

from collections import defaultdict
import json

import numpy as np


def source_tracks(manifest, *, catalog=False, unknown_only=False):
    folder = manifest.parent.resolve()
    document = json.loads(manifest.read_text(encoding="utf-8"))
    for item in document["tracks"]:
        track = dict(item)
        if unknown_only and track.get("role") not in {"calibration_unknown", "test_unknown"}:
            continue
        if catalog:
            track["role"] = "reference"
            if document.get("reference_coverage") == "full_recording":
                track["reference_coverage"] = "full_recording"
            track["artist"] = track.get("artist") or "Chưa rõ nghệ sĩ"
            track.setdefault("license", "Giấy phép bản ghi chưa xác minh")
        path = (folder / track["file"]).resolve()
        if not path.is_relative_to(folder) or not path.is_file():
            raise ValueError(f"Invalid audio path: {track.get('id')}")
        if not track.get("license") or not track.get("source_url", "").startswith("https://"):
            raise ValueError(f"Missing audio provenance: {track.get('id')}")
        yield track, path


def sample_references(references, per_genre):
    """Choose known evaluation tracks across the available genres."""
    if not per_genre:
        return references
    genres = defaultdict(list)
    for track, path in references:
        genres[track.get("genre", "unspecified")].append((track, path))
    rng = np.random.default_rng(20261119)
    return [
        group[int(index)]
        for group in genres.values()
        for index in rng.permutation(len(group))[:per_genre]
    ]


def benchmark_inputs(manifest, unknown_manifest, *, catalog, reference_limit, per_genre):
    inputs = list(source_tracks(manifest, catalog=catalog))
    if unknown_manifest:
        inputs.extend(source_tracks(unknown_manifest, unknown_only=True))
    if len({track["id"] for track, _ in inputs}) != len(inputs):
        raise ValueError("Duplicate track IDs")
    references = [(track, path) for track, path in inputs if track["role"] == "reference"][
        :reference_limit
    ]
    unknown = [(track, path) for track, path in inputs if track["role"] != "reference"]
    unknown_roles = {track["role"] for track, _ in unknown}
    if len(references) < 2 or not {"calibration_unknown", "test_unknown"}.issubset(unknown_roles):
        raise ValueError(
            "Need at least two references and separate unknown calibration/test recordings"
        )
    selected = sample_references(references, per_genre)
    selected_ids = {track["id"] for track, _ in [*selected, *unknown]}
    benchmark = [(track, path) for track, path in inputs if track["id"] in selected_ids]
    return references, unknown, benchmark, len(selected)
