"""Two local, reproducible recognition algorithms over an attributed small catalog."""

from functools import lru_cache
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import numpy as np
from app.services.landmark_fingerprint import fingerprint_wav, LandmarkIndex, sample_query_points
from app.services.mfcc_dtw import mfcc_features, read_pcm, subsequence_dtw


class ReferenceCatalog(list):
    def __init__(self, tracks, landmark_query_points=400, landmark_index=None):
        self.landmark_index = (
            landmark_index
            if landmark_index is not None
            else LandmarkIndex({row["id"]: row["landmarks"] for row in tracks})
        )
        super().__init__(
            {key: value for key, value in row.items() if key != "landmarks"} for row in tracks
        )
        self.landmark_query_points = landmark_query_points


def _metadata(data):
    metadata = json.loads(str(data["metadata"]))
    if metadata.get("version") != 1:
        raise ValueError("Unsupported reference bundle")
    return metadata


def load_reference_tracks(path):
    with np.load(path, allow_pickle=False) as data:
        return _metadata(data)["tracks"]


def build_posting_cache(path):
    """Persist the same packed postings so cold requests can map them directly."""
    path = Path(path).resolve()
    stamp = path.stat()
    index = load_references(path).landmark_index
    sizes = {key: len(values) for key, values in index.postings.items()}
    header = json.dumps([stamp.st_size, stamp.st_mtime_ns, sizes], separators=(",", ":")).encode()
    target = path.with_suffix(".postings-v1")
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        with temp.open("wb") as stream:
            stream.write(len(header).to_bytes(8, "little"))
            stream.write(header)
            for values in index.postings.values():
                stream.write(memoryview(values).cast("B"))
        if path.stat().st_mtime_ns != stamp.st_mtime_ns:
            raise ValueError("Reference bundle changed while writing its cache")
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    return target


def _mapped_index(path, modified, tracks):
    bundle = Path(path)
    cache = bundle.with_suffix(".postings-v1")
    try:
        with cache.open("rb") as stream:
            length = int.from_bytes(stream.read(8), "little")
            if not 0 < length < 64 * 1024**2:
                return None
            size, stamp, sizes = json.loads(stream.read(length))
            if (size, stamp) != (bundle.stat().st_size, modified):
                return None
            if cache.stat().st_size != 8 + length + 8 * sum(sizes.values()):
                return None
            packed = np.memmap(stream, mode="r", dtype=np.int64, offset=8 + length)
            index = LandmarkIndex({})
            index.tracks = tuple(t["id"] for t in tracks)
            begin = 0
            for key, count in sizes.items():
                if count < 0:
                    return None
                index.postings[key] = packed[begin : begin + count]
                begin += count
            return index
    except (OSError, ValueError, TypeError, AttributeError):
        return None


@lru_cache(maxsize=1)
def _load(path, modified):
    with np.load(path, allow_pickle=False) as data:
        metadata = _metadata(data)
        tracks = metadata["tracks"]

        def landmark_items():
            for index, track in enumerate(tracks):
                track["mfcc"] = data[f"mfcc_{index}"]
                hashes = data[f"hashes_{index}"].tolist()
                offsets = data[f"offsets_{index}"].tolist()
                yield track["id"], zip(hashes, offsets)

        landmark_index = _mapped_index(path, modified, tracks)
        if landmark_index is None:
            landmark_index = LandmarkIndex(landmark_items())
        else:
            for index, track in enumerate(tracks):
                track["mfcc"] = data[f"mfcc_{index}"]
    query_points = metadata.get("landmark_query_points", 400)
    if type(query_points) is not int or not 100 <= query_points <= 1600:
        raise ValueError("Invalid landmark query limit")
    return ReferenceCatalog(tracks, query_points, landmark_index)


def load_references(path):
    file = Path(path)
    return _load(str(file.resolve()), file.stat().st_mtime_ns)


def candidates(wav, references, method):
    if method == "landmark":
        catalog = (
            references if isinstance(references, ReferenceCatalog) else ReferenceCatalog(references)
        )
        query = sample_query_points(fingerprint_wav(wav), limit=catalog.landmark_query_points)
        votes = catalog.landmark_index.match(query)
        return [
            {"id": key, "score": score if count >= 12 else 0.0, "votes": count}
            for key, count, score in votes
        ]
    if method != "mfcc_dtw":
        raise ValueError("Unsupported local matcher")
    features = mfcc_features(read_pcm(wav, max_seconds=15))
    if not len(features):
        return []
    result = []
    for track in references:
        cost, end_ms = subsequence_dtw(features, track["mfcc"])
        if np.isfinite(cost):
            result.append(
                {
                    "id": track["id"],
                    "score": max(0.0, min(1.0, 1 - cost)),
                    "distance": cost,
                    "end_ms": end_ms,
                }
            )
    return sorted(result, key=lambda value: (-value["score"], value["id"]))


def accepted_candidate(values, threshold):
    return values[0] if values and values[0]["score"] >= threshold else None
