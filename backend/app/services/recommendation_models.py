"""Scoring from public listener vectors and learned track factors."""

from collections import Counter
import math

import numpy as np


class RecommendationModels:
    def __init__(self, data):
        self.items = tuple(data["track_ids"])
        self.item_index = {key: index for index, key in enumerate(self.items)}
        self.factors = np.asarray(data["item_factors"], dtype=np.float32)
        if (
            len(self.items) != len(self.item_index)
            or self.factors.ndim != 2
            or len(self.factors) != len(self.items)
            or not np.isfinite(self.factors).all()
        ):
            raise ValueError("Invalid recommendation model factors")
        self.profiles = []
        postings = [[] for _ in self.items]
        for row_index, (indices, weights) in enumerate(data["listener_vectors"]):
            vector = tuple(
                (int(index), float(value)) for index, value in zip(indices, weights, strict=True)
            )
            self.profiles.append(vector)
            for index, weight in vector:
                if not 0 <= index < len(self.items) or not math.isfinite(weight) or weight <= 0:
                    raise ValueError("Invalid public listener vector")
                postings[index].append((row_index, weight))
        self.postings = [
            (
                np.asarray([listener for listener, _ in rows], dtype=np.intp),
                np.asarray([weight for _, weight in rows], dtype=np.float32),
            )
            for rows in postings
        ]

    def scores(self, profile, method, *, candidates=None, exclude_listener=None):
        seeds = [
            (self.item_index[key], value)
            for key, value in profile.items()
            if key in self.item_index and value > 0 and math.isfinite(value)
        ]
        if not seeds:
            return {}
        indices, weights = zip(*seeds)
        if method == "ai_based":
            seed_vectors = self.factors[list(indices)]
            taste = np.asarray(weights, dtype=np.float32) @ seed_vectors
            norm = np.linalg.norm(taste)
            if norm <= 1e-8:
                return {}
            scores = enumerate(self.factors @ (taste / norm))
        else:
            similarity = np.zeros(len(self.profiles), dtype=np.float32)
            overlap = np.zeros(len(self.profiles), dtype=np.int32)
            for index, weight in seeds:
                listeners, values = self.postings[index]
                similarity[listeners] += values * weight
                overlap[listeners] += 1
            similarity *= overlap / (overlap + 4) / math.sqrt(sum(weight**2 for weight in weights))
            if exclude_listener is not None:
                similarity[exclude_listener] = 0
            nearest = np.argsort(-similarity, kind="stable")[:40]
            aggregated = Counter()
            for neighbor in nearest:
                if similarity[neighbor] <= 0:
                    break
                for index, weight in self.profiles[neighbor]:
                    aggregated[index] += float(similarity[neighbor]) * weight
            scores = aggregated.items()
        return {
            self.items[index]: float(value)
            for index, value in scores
            if value > 0 and (candidates is None or self.items[index] in candidates)
        }
