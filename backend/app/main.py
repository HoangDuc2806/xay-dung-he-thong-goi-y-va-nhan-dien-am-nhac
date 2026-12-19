import os

# DTW repeatedly multiplies matrices with just 13 feature columns. Starting a
# BLAS team for each product adds latency. Respect explicit deployment settings.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import setup_logging
from app.routers import (
    health,
    account,
    profile,
    favorites,
    playlists,
    playlist_tracks,
    playlist_items,
    history,
    identify,
    spotify,
    recommendations,
)


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "DELETE", "PUT", "PATCH"],
        allow_headers=["Authorization", "Content-Type", "X-Spotify-Access-Token"],
    )
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(account.router)
    app.include_router(profile.router)
    app.include_router(favorites.router)
    app.include_router(playlists.router)
    app.include_router(playlist_tracks.router)
    app.include_router(playlist_items.router)
    app.include_router(history.router)
    app.include_router(identify.router)
    app.include_router(spotify.router)
    app.include_router(recommendations.router)
    return app


app = create_app()
