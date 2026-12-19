from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal
from pydantic import Field
from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env.local", extra="ignore")

    app_name: str = "Music Discovery Vietnam API"
    environment: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Supabase Auth
    supabase_url: str = ""
    supabase_publishable_key: str = ""

    # Chỉ dùng nếu sau này cần Alembic migration
    database_url: str = ""

    # Spotify catalog search (server-side only; never expose client secret to frontend).
    spotify_client_id: str = ""
    spotify_client_secret: str = ""
    # Giới hạn yêu cầu/phút cho mỗi IP với /api/spotify/search (0 = tắt).
    spotify_search_rate_limit_per_minute: int = 120
    # Chỉ bật khi backend nằm sau reverse proxy đáng tin cậy (Render, Railway, Nginx...).
    rate_limit_trust_forwarded_for: bool = False
    recommendation_model_path: str = str(
        Path(__file__).resolve().parents[2] / "artifacts" / "recommender.json"
    )
    discovery_cache_path: Path | None = (
        Path(__file__).resolve().parents[2] / "data" / "discovery.sqlite3"
    )
    recognition_local_bundle: str = str(
        Path(__file__).resolve().parents[2] / "artifacts" / "local_recognition.npz"
    )
    recognition_local_evaluation: str = str(
        Path(__file__).resolve().parents[2] / "artifacts" / "recognition_evaluation.json"
    )
    recognition_embedding_model_dir: str = str(
        Path(__file__).resolve().parents[2] / "data" / "models" / "clap-music"
    )
    recognition_embedding_bundle: str = str(
        Path(__file__).resolve().parents[2] / "artifacts" / "audio_embedding.npz"
    )
    recognition_embedding_evaluation: str = str(
        Path(__file__).resolve().parents[2] / "artifacts" / "audio_embedding_evaluation.json"
    )

    # Music recognition: Chromaprint fpcalc + AcoustID public lookup API.
    acoustid_client_key: str = ""
    chromaprint_fpcalc_path: str = "fpcalc"
    recognition_ffmpeg_path: str = "ffmpeg"
    recognition_ffprobe_path: str = "ffprobe"
    recognition_max_upload_bytes: int = 20 * 1024 * 1024
    recognition_fingerprint_length_seconds: int = 120
    recognition_min_duration_seconds: int = 5
    recognition_max_duration_seconds: int = 1800
    recognition_mode: Literal["hybrid", "landmark", "acoustid", "audd"] = "hybrid"
    audd_api_token: str = ""
    recognition_landmark_min_votes: int = Field(12, ge=7, le=400)
    recognition_landmark_min_score: float = Field(0.05, ge=0, le=1)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def _settings_for_file(_modified_ns: int | None) -> Settings:
    return Settings()


def get_settings() -> Settings:
    env_file = Path(".env.local")
    try:
        modified_ns = env_file.stat().st_mtime_ns
    except FileNotFoundError:
        modified_ns = None
    return _settings_for_file(modified_ns)
