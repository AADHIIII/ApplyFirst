"""Server startup script for the Resume Optimizer API."""

import uvicorn


def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Run the FastAPI server.
    
    Args:
        host: Host to bind to
        port: Port to bind to
        reload: Enable auto-reload for development
    """
    uvicorn.run(
        "resume_optimizer.api.main:get_app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
        factory=True
    )


if __name__ == "__main__":
    run_server(reload=True)