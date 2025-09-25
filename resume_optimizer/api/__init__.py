"""API components and routing for the resume optimizer platform."""

from .server import run_server

def get_app():
    """Get the FastAPI application instance."""
    from .main import get_app as _get_app
    return _get_app()

def create_app():
    """Create a new FastAPI application instance."""
    from .main import create_app as _create_app
    return _create_app()

__all__ = ["get_app", "create_app", "run_server"]