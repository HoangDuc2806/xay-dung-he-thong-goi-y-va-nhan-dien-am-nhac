"""Independent offset-aware spectral-landmark fingerprinting for licensed audio.

mdvn-landmark-v2 is *not* compatible with AcoustID or Spotify. Index only audio
whose owner has authorized fingerprinting. Scores must be calibrated on real clips.
"""

from __future__ import annotations
from array import array
from collections import defaultdict
from collections.abc import Mapping
from functools import lru_cache
import hashlib
from pathlib import Path
import wave

import numpy as np

ALGORITHM = "mdvn-landmark-v2"
SAMPLE_RATE = 11025
_TRACK_INDEX_BASE = 1 << 32


@lru_cache(maxsize=65536)
def _pair_digest(anchor: int, target: int, delta: int) -> str:
    return hashlib.blake2s(f"{anchor}:{target}:{delta}".encode(), digest_size=8).hexdigest()


def sample_query_points(points: list[tuple[str, int]], limit: int = 400) -> list[tuple[str, int]]:
    """RPC counts distinct hashes, so repeated tones must not consume query slots."""
    if limit < 1:
        return []
    by_hash = {}
    for digest, offset in points:
        by_hash.setdefault(digest, (digest, offset))
    unique = sorted(by_hash.values(), key=lambda point: (point[1], point[0]))
    if len(unique) <= limit:
        return unique
    return [unique[int(i)] for i in np.linspace(0, len(unique) - 1, limit)]


def fingerprint_wav(
    path: Path, *, max_points: int = 11000, max_seconds: int | None = 120
) -> list[tuple[str, int]]:
    if max_points < 1 or (max_seconds is not None and max_seconds <= 0):
        raise ValueError("Fingerprint limits must be positive.")
    with wave.open(str(path), "rb") as wf:
        if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getframerate() != SAMPLE_RATE:
            raise ValueError(
                "Fingerprint requires 16-bit mono PCM WAV at 11025 Hz; decode audio first."
            )
        sample_rate = wf.getframerate()
        frames = wf.getnframes()
        if max_seconds is not None:
            frames = min(frames, max_seconds * sample_rate)
        samples = np.frombuffer(wf.readframes(frames), dtype="<i2").astype(np.float32)
    window = 2048
    hop = 512
    if len(samples) < window:
        return []
    frames = np.lib.stride_tricks.sliding_window_view(samples, window)[::hop]
    lower = max(1, int(260 * window / sample_rate))
    upper = min(window // 2, int(3500 * window / sample_rate))
    peaks_by_frame = []
    # Batch STFT to bound FFT memory even when indexing a complete recording.
    for start in range(0, len(frames), 512):
        batch = frames[start : start + 512]
        spectrum = np.abs(np.fft.rfft(batch * np.hanning(window), axis=1))
        for frame, row in zip(batch, spectrum):
            # Avoid indexing digital silence and near-silent quantization noise.
            if np.sqrt(np.mean(frame * frame)) < 20:
                peaks_by_frame.append([])
                continue
            band = row[lower:upper]
            candidates = (
                np.flatnonzero((band[1:-1] > band[:-2]) & (band[1:-1] >= band[2:])) + lower + 1
            )
            if not len(candidates):
                peaks_by_frame.append([])
                continue
            k = min(4, len(candidates))
            chosen = candidates[np.argpartition(row[candidates], -k)[-k:]]
            peaks_by_frame.append(sorted({int(freq // 3) for freq in chosen}))
    result = []
    # Pair anchor and target peaks, encode frequency bands + time distance.
    for frame_index in range(0, len(peaks_by_frame), 2):
        anchors = peaks_by_frame[frame_index]
        offset = round(frame_index * hop * 1000 / sample_rate)
        for dt in (5, 8, 12, 18, 25, 35):
            end = frame_index + dt
            if end >= len(peaks_by_frame):
                continue
            for a in anchors:
                for b in peaks_by_frame[end]:
                    result.append((_pair_digest(a, b, dt), offset))
    if len(result) > max_points:
        # Keep hashes sampled throughout the full segment instead of truncating
        # to the beginning; preserves matching late portions of the recording.
        step = max(1, (len(result) + max_points - 1) // max_points)
        result = result[::step][:max_points]
    return result


class LandmarkIndex:
    """Index a reference collection once and reuse it across recorded queries."""

    def __init__(self, references):
        items = references.items() if isinstance(references, Mapping) else references
        tracks = []
        # Store each posting in eight bytes so large catalogs fit in memory.
        postings = defaultdict(lambda: array("q"))
        for index, (track_id, points) in enumerate(items):
            tracks.append(track_id)
            for digest, time_ms in points:
                postings[digest].append(int(time_ms) * _TRACK_INDEX_BASE + index)
        self.tracks = tuple(tracks)
        self.postings = dict(postings)

    def match(self, query, *, tolerance_ms=125):
        # Each digest contributes at most one vote per track/offset bucket.
        query_offsets = defaultdict(list)
        for digest, time_ms in query:
            query_offsets[digest].append(time_ms)
        buckets_by_digest = []
        for digest, offsets in query_offsets.items():
            postings = self.postings.get(digest)
            if postings is None or not len(postings):
                continue
            packed = np.frombuffer(postings, dtype=np.int64)
            times, tracks = packed >> 32, packed & 0xFFFFFFFF
            keys = []
            for offset in offsets:
                delta = times - offset
                shift = (2 * np.abs(delta) + tolerance_ms) // (2 * tolerance_ms)
                keys.append(np.where(delta < 0, -shift, shift) * len(self.tracks) + tracks)
            buckets_by_digest.append(np.unique(keys[0] if len(keys) == 1 else np.concatenate(keys)))
        if not buckets_by_digest:
            return []
        buckets, counts = np.unique(np.concatenate(buckets_by_digest), return_counts=True)
        best = np.zeros(len(self.tracks), dtype=np.int64)
        np.maximum.at(best, buckets % len(self.tracks), counts)
        ranked = sorted(np.flatnonzero(best >= 7), key=lambda track: (-best[track], track))
        return [
            (self.tracks[track], int(best[track]), min(1.0, int(best[track]) / max(10, len(query))))
            for track in ranked
        ]


def offset_vote_matches(
    query: list[tuple[str, int]],
    references: dict[str, list[tuple[str, int]]],
    *,
    tolerance_ms: int = 125,
) -> list[tuple[str, int, float]]:
    return LandmarkIndex(references).match(query, tolerance_ms=tolerance_ms) if query else []
