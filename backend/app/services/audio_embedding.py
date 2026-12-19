"""Offline CLAP audio retrieval baseline, not Shazam or neural fingerprint training.

Only local, pinned model files are loaded. No audio is sent to Hugging Face.
Index and calibrated thresholds must be from the same evaluation run.
"""

from functools import lru_cache
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
from threading import Lock

import numpy as np
from app.services.mfcc_dtw import read_pcm

MODEL_ID = "laion/larger_clap_music"
REVISION = "a0b4534a14f58e20944452dff00a22a06ce629d1"
PROTOCOL = "clap-music-v1-8s-hop4-aligned-cosine"
SAMPLE_RATE = 11025
WINDOW_SECONDS = 8
HOP_SECONDS = 4


class EmbeddingUnavailable(RuntimeError):
    pass


def unit_vectors(values):
    values = np.asarray(values, dtype=np.float32)
    if values.ndim != 2 or not np.isfinite(values).all():
        raise ValueError("Invalid embedding matrix")
    norms = np.linalg.norm(values, axis=1, keepdims=True)
    if np.any(norms < 1e-8):
        raise ValueError("Empty embedding")
    return values / norms


def windows(samples):
    samples = np.asarray(samples, dtype=np.float32)
    if samples.ndim != 1 or not np.isfinite(samples).all():
        raise ValueError("Invalid PCM samples")
    size = WINDOW_SECONDS * SAMPLE_RATE
    if len(samples) < 5 * SAMPLE_RATE:
        raise ValueError("Need at least five seconds")
    offsets = list(range(0, max(1, len(samples) - size + 1), HOP_SECONDS * SAMPLE_RATE))
    tail = max(0, len(samples) - size)
    if offsets[-1] != tail:
        offsets.append(tail)
    return [samples[start : start + size] for start in offsets], np.array(
        offsets, dtype=np.float32
    ) / SAMPLE_RATE


class ClapEncoder:
    def __init__(self, model_dir, *, device="cpu"):
        try:
            provenance = json.loads(
                (Path(model_dir) / "provenance.json").read_text(encoding="utf-8")
            )
            if provenance.get("revision") != REVISION or provenance.get(
                "checkpoint_sha256"
            ) != file_hash(Path(model_dir) / "pytorch_model.bin"):
                raise ValueError("Model provenance mismatch")
            import torch
            from transformers import ClapAudioModelWithProjection, ClapFeatureExtractor

            torch.set_num_threads(min(4, os.cpu_count() or 1))
            # Using the projection head gives the learned audio embedding space.
            self.extractor = ClapFeatureExtractor.from_pretrained(model_dir, local_files_only=True)
            model, loading = ClapAudioModelWithProjection.from_pretrained(
                model_dir, local_files_only=True, weights_only=True, output_loading_info=True
            )
            if loading["missing_keys"] or loading["mismatched_keys"] or loading["error_msgs"]:
                raise ValueError("Incomplete pretrained audio model")
            # Unused text encoder weights are expected in the full CLAP checkpoint.
            self.device = device
            self.model = model.eval().to(device)
            if device == "cuda" and self.extractor.truncation == "rand_trunc":
                self.fft_window = torch.hann_window(self.extractor.fft_window_size, device=device)
                self.mel_filters = torch.as_tensor(
                    self.extractor.mel_filters_slaney.copy(), dtype=torch.float32, device=device
                )
            else:
                self.fft_window = None
        except (ImportError, OSError, ValueError, RuntimeError) as exc:
            raise EmbeddingUnavailable(
                "Chưa tải được mô hình CLAP. Chạy công cụ setup_audio_embedding."
            ) from exc
        self.lock = Lock()

    def _features(self, audio):
        import torch

        length = self.extractor.nb_max_samples
        if self.fft_window is None or any(len(clip) > length for clip in audio):
            return self.extractor(
                audio, sampling_rate=48000, return_tensors="pt", padding="repeatpad"
            ).to(self.device)

        # The pretrained extractor repeats short clips, pads to ten seconds,
        # then converts their Hann-windowed power spectra to log Mel bands.
        padded = np.zeros((len(audio), length), dtype=np.float32)
        for index, clip in enumerate(audio):
            repeated = np.tile(clip, length // len(clip))
            padded[index, : len(repeated)] = repeated
        waveform = torch.as_tensor(padded, device=self.device)
        spectrum = torch.stft(
            waveform,
            n_fft=self.extractor.fft_window_size,
            hop_length=self.extractor.hop_length,
            window=self.fft_window,
            return_complex=True,
        )
        mel = spectrum.abs().square().transpose(1, 2) @ self.mel_filters
        return {
            "input_features": 10 * mel.clamp_min(1e-10).log10().unsqueeze(1),
            "is_longer": torch.zeros((len(audio), 1), dtype=torch.bool, device=self.device),
        }

    def encode(self, segments):
        import torch
        from scipy.signal import resample_poly

        if not segments:
            return np.empty((0, 512), dtype=np.float32)
        vectors = []
        batch_size = 16 if self.fft_window is not None else 4
        with self.lock, torch.inference_mode():
            for begin in range(0, len(segments), batch_size):
                audio = [
                    resample_poly(x, 640, 147).astype(np.float32)
                    for x in segments[begin : begin + batch_size]
                ]
                inputs = self._features(audio)
                output = self.model(**inputs).audio_embeds.cpu().numpy()
                vectors.append(output)
        return unit_vectors(np.concatenate(vectors))


@lru_cache(maxsize=1)
def _cached_encoder(model_dir):
    return ClapEncoder(str(Path(model_dir).resolve()))


_encoder_lock = Lock()


def get_encoder(model_dir):
    # lru_cache alone permits duplicate initialization on simultaneous first requests.
    with _encoder_lock:
        return _cached_encoder(str(Path(model_dir).resolve()))


def rank_embeddings(query_vectors, query_offsets, vectors, offsets, track_indices, tracks):
    """Score time-aligned windows; margin is between distinct tracks, not windows."""
    query_vectors, vectors = unit_vectors(query_vectors), unit_vectors(vectors)
    scores = query_vectors @ vectors.T
    ranked = []
    for index, track in enumerate(tracks):
        columns = np.flatnonzero(track_indices == index)
        if not len(columns):
            continue
        times = offsets[columns]
        expected = times[:, None] + query_offsets[None, :]
        if np.all(times[1:] >= times[:-1]):
            right = np.minimum(np.searchsorted(times, expected), len(times) - 1)
            left = np.maximum(right - 1, 0)
            nearest = np.where(
                abs(times[left] - expected) <= abs(times[right] - expected), left, right
            )
        else:
            nearest = np.abs(expected[:, :, None] - times[None, None, :]).argmin(axis=2)
        aligned = (np.abs(times[nearest] - expected) <= HOP_SECONDS / 2 + 0.001).all(axis=1)
        best, best_start = -1.0, 0.0
        if aligned.any():
            starts = np.flatnonzero(aligned)
            aligned_scores = scores[np.arange(len(query_offsets)), columns[nearest[starts]]].mean(
                axis=1
            )
            winner = int(aligned_scores.argmax())
            best, best_start = float(aligned_scores[winner]), float(times[starts[winner]])
        ranked.append(
            {"id": track["id"], "score": max(0.0, min(1.0, best)), "offset_seconds": best_start}
        )
    ranked.sort(key=lambda row: (-row["score"], row["id"]))
    return ranked


def accept_match(ranked, threshold, margin):
    if not ranked:
        return None
    gap = ranked[0]["score"] - (ranked[1]["score"] if len(ranked) > 1 else 0.0)
    return ranked[0] if ranked[0]["score"] >= threshold and gap >= margin else None


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@lru_cache(maxsize=2)
def _load_index(bundle_path, bundle_stamp, evaluation_path, evaluation_stamp):
    with np.load(bundle_path, allow_pickle=False) as data:
        meta = json.loads(str(data["metadata"]))
        vectors = unit_vectors(data["vectors"])
        offsets = data["offsets"].astype(np.float32)
        indices = data["track_indices"].astype(np.int32)
    evaluation = json.loads(Path(evaluation_path).read_text(encoding="utf-8"))
    if meta.get("protocol") != PROTOCOL or meta.get("model_revision") != REVISION:
        raise ValueError("Incompatible embedding index")
    if (
        evaluation.get("bundle_sha256") != file_hash(bundle_path)
        or evaluation.get("protocol") != PROTOCOL
    ):
        raise ValueError("Calibration does not match index")
    threshold = float(evaluation["calibration"]["threshold"])
    margin = float(evaluation["calibration"]["margin"])
    if not (
        math.isfinite(threshold)
        and 0 <= threshold <= 1.000001
        and math.isfinite(margin)
        and 0 <= margin <= 1
    ):
        raise ValueError("Invalid calibration")
    tracks = meta["tracks"]
    if len(tracks) < 2 or not (len(vectors) == len(offsets) == len(indices)) or len(vectors) == 0:
        raise ValueError("Invalid index shape")
    if (
        not np.isfinite(offsets).all()
        or np.any(offsets < 0)
        or np.any(indices < 0)
        or np.any(indices >= len(tracks))
    ):
        raise ValueError("Invalid reference windows")
    if len({track["id"] for track in tracks}) != len(tracks) or set(indices.tolist()) != set(
        range(len(tracks))
    ):
        raise ValueError("Duplicate or unindexed reference tracks")
    return meta, vectors, offsets, indices, threshold, margin


def load_index(settings):
    bundle = Path(settings.recognition_embedding_bundle)
    evaluation = Path(settings.recognition_embedding_evaluation)
    try:
        return _load_index(
            str(bundle.resolve()),
            bundle.stat().st_mtime_ns,
            str(evaluation.resolve()),
            evaluation.stat().st_mtime_ns,
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise EmbeddingUnavailable(
            "Kho AI hoặc ngưỡng chưa sẵn sàng. Chạy setup_audio_embedding và evaluate_audio_embedding."
        ) from exc


def readiness(settings):
    if any(importlib.util.find_spec(name) is None for name in ("torch", "transformers", "scipy")):
        return False, "Chưa cài thư viện Audio Embedding AI."
    directory = Path(settings.recognition_embedding_model_dir)
    if not all(
        (directory / name).is_file()
        for name in (
            "config.json",
            "preprocessor_config.json",
            "pytorch_model.bin",
            "provenance.json",
        )
    ):
        return False, "Chưa tải mô hình CLAP về máy chủ."
    try:
        load_index(settings)
    except EmbeddingUnavailable as exc:
        return False, str(exc)
    return True, "CLAP đã có kho tham chiếu và ngưỡng hiệu chỉnh."


def recognize_embedding(wav, settings):
    meta, vectors, offsets, indices, threshold, margin = load_index(settings)
    samples = read_pcm(wav, max_seconds=15)
    if np.sqrt(np.mean(samples * samples)) < 1e-4:
        return meta["tracks"], None
    segments, query_offsets = windows(samples)
    encoder = get_encoder(settings.recognition_embedding_model_dir)
    ranked = rank_embeddings(
        encoder.encode(segments), query_offsets, vectors, offsets, indices, meta["tracks"]
    )
    return meta["tracks"], accept_match(ranked, threshold, margin)
