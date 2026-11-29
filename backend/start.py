"""Production startup entrypoint using validated Settings and Uvicorn."""

import uvicorn

try:
    from backend.config import get_settings
    from backend.main import create_app
except ImportError:
    from config import get_settings
    from main import create_app


def main() -> None:
    """Validate configuration and start Uvicorn with a single bounded worker."""
    settings = get_settings()
    application = create_app(settings=settings)
    uvicorn.run(
        application,
        host=settings.host,
        port=settings.port,
        workers=1,
        reload=False,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
