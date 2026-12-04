"""Loopback-friendly health surface; no production API is enabled."""

from fastapi import FastAPI
from starlette.middleware.trustedhost import TrustedHostMiddleware


def create_app() -> FastAPI:
    """Create an offline-only API shell without docs or chain connections."""
    app = FastAPI(
        title="Kryptera Sentinel",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "testserver"],
    )

    @app.get("/healthz", include_in_schema=False)
    def health() -> dict[str, str | bool]:
        return {
            "status": "ok",
            "mode": "mock",
            "blockchain_connected": False,
        }

    return app


app = create_app()
