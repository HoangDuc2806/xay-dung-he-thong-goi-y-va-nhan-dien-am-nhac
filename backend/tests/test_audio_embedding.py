"""Contract tests use synthetic vectors; measured CLAP accuracy lives in artifacts."""

import json
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.core.auth import get_auth_context
from app.core.config import Settings, get_settings
from app.services import audio_embedding as ai
from tests.test_recommendation_integration import FakeDb, make_app
from tools.evaluate_audio_embedding import calibrate
from tools.evaluate_recognition import write_wav


def test_window_coverage_and_invalid_audio():
    segments, offsets = ai.windows(np.ones(15 * 11025))
    assert list(offsets) == [0, 4, 7]
    assert all(len(segment) == 8 * 11025 for segment in segments)
    assert len(ai.windows(np.ones(5 * 11025))[0][0]) == 5 * 11025
    with pytest.raises(ValueError):
        ai.windows(np.ones(4 * 11025))
    with pytest.raises(ValueError):
        ai.unit_vectors([[0, 0]])


def test_time_alignment_rejects_unordered_similar_windows_and_margin_is_between_songs():
    # A matches both windows in order; B has the same windows in reverse order.
    vectors = np.array([[1, 0], [0, 1], [0, 1], [1, 0]], dtype=np.float32)
    rows = ai.rank_embeddings(
        np.eye(2),
        np.array([0, 4]),
        vectors,
        np.array([0, 4, 0, 4]),
        np.array([0, 0, 1, 1]),
        [{"id": "A"}, {"id": "B"}],
    )
    assert [r["id"] for r in rows] == ["A", "B"]
    assert rows[0]["score"] == pytest.approx(1)
    assert ai.accept_match(rows, 0.9, 0.1)["id"] == "A"
    assert ai.accept_match([{"score": 0.95}, {"score": 0.94}], 0.9, 0.02) is None
    assert ai.accept_match(rows, 1.000001, 0) is None


def test_calibration_requires_unknowns_and_can_reject_everything():
    with pytest.raises(ValueError):
        calibrate([{"expected": "A", "predicted": "A", "score": 0.9, "margin": 0.1}])
    rows = [
        {"expected": "A", "predicted": "A", "score": 0.95, "margin": 0.2},
        {"expected": None, "predicted": "B", "score": 0.7, "margin": 0.2},
    ]
    fitted = calibrate(rows)
    assert fitted["balanced_accuracy"] == 1 and 0.7 < fitted["threshold"] <= 0.95


def test_calibration_must_belong_to_exact_index(tmp_path):
    bundle = tmp_path / "index.npz"
    metadata = {
        "protocol": ai.PROTOCOL,
        "model_revision": ai.REVISION,
        "tracks": [{"id": "A"}, {"id": "B"}],
    }
    np.savez_compressed(
        bundle,
        metadata=np.array(json.dumps(metadata)),
        vectors=np.eye(2),
        offsets=np.array([0, 0]),
        track_indices=np.array([0, 1]),
    )
    report = tmp_path / "report.json"
    content = {
        "protocol": ai.PROTOCOL,
        "bundle_sha256": ai.file_hash(bundle),
        "calibration": {"threshold": 0.8, "margin": 0.1},
    }
    report.write_text(json.dumps(content))
    settings = SimpleNamespace(
        recognition_embedding_bundle=str(bundle), recognition_embedding_evaluation=str(report)
    )
    assert ai.load_index(settings)[4:] == (0.8, 0.1)
    content["bundle_sha256"] = "wrong"
    report.write_text(json.dumps(content))
    ai._load_index.cache_clear()
    with pytest.raises(ai.EmbeddingUnavailable):
        ai.load_index(settings)


def test_ai_endpoint_source_auth_and_unavailable_are_not_false_not_found(tmp_path, monkeypatch):
    db = FakeDb()
    app = make_app(db)
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    client = TestClient(app)
    wav = tmp_path / "query.wav"
    write_wav(wav, np.ones(6 * 11025) * 0.1)
    upload = {"file": ("query.wav", wav.read_bytes(), "audio/wav")}

    def unavailable(*args):
        raise ai.EmbeddingUnavailable("Model unavailable")

    monkeypatch.setattr(ai, "recognize_embedding", unavailable)
    assert (
        client.post("/api/identify/local?method=audio_embedding", files=upload).status_code == 503
    )
    monkeypatch.setattr(
        ai,
        "recognize_embedding",
        lambda *args: (
            [
                {
                    "id": "785978599e1ee8e2",
                    "title": "Example",
                    "artist": "Composer",
                    "duration_seconds": 120,
                    "reference_coverage": "full_recording",
                }
            ],
            {"id": "785978599e1ee8e2", "score": 0.9},
        ),
    )
    response = client.post("/api/identify/local?method=audio_embedding", files=upload)
    assert response.status_code == 200
    assert response.json()["results"][0]["recognition_method"] == "audio_embedding"
    assert response.json()["results"][0]["reference_track_id"] == "785978599e1ee8e2"
    assert db.seen == []
    app.dependency_overrides.pop(get_auth_context)
    assert (
        client.post("/api/identify/local?method=audio_embedding", files=upload).status_code == 401
    )


def test_ai_comparison_opt_in_preserves_two_method_default(tmp_path, monkeypatch):
    from app.routers import identify

    captured = []

    def run(wav, settings, methods):
        captured.append(methods)
        return [], [
            identify.LocalComparisonResult(method=m, track_id=None, track=None, elapsed_ms=1)
            for m in methods
        ]

    monkeypatch.setattr(identify, "run_local_methods", run)
    app = make_app(FakeDb())
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    client = TestClient(app)
    wav = tmp_path / "query.wav"
    write_wav(wav, np.zeros(6 * 11025))
    for suffix in ("", "?include_embedding=true"):
        assert (
            client.post(
                "/api/identify/local/compare" + suffix,
                files={"file": ("query.wav", wav.read_bytes(), "audio/wav")},
            ).status_code
            == 200
        )
    assert captured == [("landmark", "mfcc_dtw"), ("landmark", "mfcc_dtw", "audio_embedding")]


@pytest.mark.parametrize("matched", [False, True])
def test_web_history_keeps_one_row_with_each_method(tmp_path, monkeypatch, matched):
    from app.routers import identify

    class HistoryDb(FakeDb):
        rows = []

        async def insert(self, table, values, **kwargs):
            assert table == "recognition_history"
            self.rows.insert(0, values)
            return [values]

        async def select(self, table, **kwargs):
            assert table == "recognition_history"
            return self.rows

    def run(wav, settings, methods):
        results = []
        for method in methods:
            track = (
                identify.RecognizedTrack(
                    title="Example",
                    recognition_method=("mdvn_landmark" if method == "landmark" else method),
                )
                if matched
                else None
            )
            results.append(
                identify.LocalComparisonResult(
                    method=method, track_id="example" if track else None, track=track, elapsed_ms=1
                )
            )
        return [], results

    monkeypatch.setattr(identify, "run_local_methods", run)
    client = TestClient(make_app(HistoryDb()))
    wav = tmp_path / "query.wav"
    write_wav(wav, np.zeros(6 * 11025))
    for index, (path, methods) in enumerate(
        [
            ("local?method=landmark", ["landmark"]),
            ("local?method=mfcc_dtw", ["mfcc_dtw"]),
            ("local?method=audio_embedding", ["audio_embedding"]),
            ("local/compare?include_embedding=false", ["landmark", "mfcc_dtw"]),
            ("local/compare?include_embedding=true", ["landmark", "mfcc_dtw", "audio_embedding"]),
        ],
        start=1,
    ):
        response = client.post(
            "/api/identify/" + path + "&save_history=true",
            files={"file": ("query.wav", wav.read_bytes(), "audio/wav")},
        )
        assert response.json()["history_saved"] is True
        history = client.get("/api/identify/history").json()
        assert len(history) == index
        assert history[0]["status"] == ("matched" if matched else "not_found")
        if matched:
            assert history[0]["results"][0]["title"] == "Example"
            assert all(item["track"]["title"] == "Example" for item in history[0]["methods"])
        assert [item["method"] for item in history[0]["methods"]] == methods
