"""Content-based ranking from tags inferred from full-length audio."""

from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

from app.services.audio_embedding import file_hash


ARTIFACT_NAME = "audio-content-tags.json"
VERSION = 1


@dataclass
class AudioContentCatalog:
    tracks: list[dict]
    tags: list[dict]
    weights: np.ndarray
    evaluation: dict

    def __post_init__(self):
        self.indices = {row["id"]: index for index, row in enumerate(self.tracks)}
        if (
            len(self.indices) != len(self.tracks)
            or self.weights.shape != (len(self.tracks), len(self.tags))
            or not np.isfinite(self.weights).all()
            or (self.weights < 0).any()
        ):
            raise ValueError("Invalid audio tag catalog")
        self.recordings = np.asarray([row["sha256"] for row in self.tracks])
        self.groups = {
            group: [index for index, tag in enumerate(self.tags) if tag["group"] == group]
            for group in dict.fromkeys(tag["group"] for tag in self.tags)
        }
        # Equal weight across a group means that its tags provide no evidence
        # of similarity. Compare each track's departure from that neutral mix.
        centered = self.weights.copy()
        for columns in self.groups.values():
            centered[:, columns] -= 1 / len(columns)
        self.prominence = np.maximum(centered, 0)
        self.vectors = centered / np.maximum(np.linalg.norm(centered, axis=1, keepdims=True), 1e-8)

    def ranked(self, seed, limit, recent=()):
        recent_indices = [self.indices[key] for key in recent if key in self.indices]
        heard = {self.recordings[index] for index in (seed, *recent_indices)}
        seed_audio = self.recordings[seed]
        previous = {}
        for index in recent_indices:
            if self.recordings[index] != seed_audio:
                previous.setdefault(self.recordings[index], index)
        context = self.vectors[seed]
        if previous:
            recency = 0.65 ** np.arange(len(previous))
            history_vector = np.average(
                self.vectors[list(previous.values())], axis=0, weights=recency
            )
            context = 0.8 * context + 0.2 * history_vector
        scores = self.vectors @ context
        matches = []
        for index in np.argsort(-scores, kind="stable"):
            if self.recordings[index] in heard:
                continue
            heard.add(self.recordings[index])
            matches.append((int(index), float((np.clip(scores[index], -1, 1) + 1) / 2)))
            if len(matches) == limit:
                break
        return matches

    def track(self, index, *, score=None):
        row = self.tracks[index]
        item = {field: row.get(field) for field in ("id", "title", "artist", "duration_seconds")}
        if score is not None:
            item["score"] = round(score, 4)
        return item

    def describe(self, index, *, score=None, seed=None):
        item = self.track(index, score=score)
        weights = self.weights[index]
        item["tags"] = [
            {**self.tags[column], "weight": round(float(weights[column]), 4)}
            for columns in self.groups.values()
            for column in sorted(columns, key=lambda column: -weights[column])[:2]
        ]
        if seed is not None:
            contributions = self.prominence[index] * self.prominence[seed]
            top = np.argsort(-contributions, kind="stable")[:3]
            item["shared_tags"] = [
                self.tags[column]["label"] for column in top if contributions[column] > 0
            ]
        return item


@lru_cache(maxsize=1)
def _load(bundle, _bundle_stamp, artifact, _artifact_stamp):
    data = json.loads(artifact.read_text(encoding="utf-8"))
    if data["version"] != VERSION or data["embedding_index_sha256"] != file_hash(bundle):
        raise ValueError("Audio tags do not match the selected reference index")
    return AudioContentCatalog(
        data["tracks"],
        data["tags"],
        np.asarray(data["weights"], dtype=np.float32),
        data["evaluation"],
    )


def load_audio_content(bundle_path):
    bundle = Path(bundle_path).resolve()
    artifact = bundle.with_name(ARTIFACT_NAME)
    return _load(bundle, bundle.stat().st_mtime_ns, artifact, artifact.stat().st_mtime_ns)
