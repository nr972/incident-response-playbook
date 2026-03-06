import os
import signal
import threading

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check() -> dict:
    return {"status": "healthy", "service": "incident-response-playbook"}


@router.post("/shutdown")
def shutdown() -> dict:
    """Gracefully shut down the application.

    Sends SIGTERM to the process group after a short delay so the
    HTTP response is returned first. The startup script's trap
    handles cleanup of all child processes.
    """
    def _terminate():
        # Send SIGTERM to the entire process group so start.sh's
        # trap fires and cleans up both API and frontend processes.
        try:
            os.killpg(os.getpgid(os.getpid()), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            # Fallback: terminate just this process
            os.kill(os.getpid(), signal.SIGTERM)

    # Delay to allow the HTTP 200 response to be sent
    threading.Timer(0.5, _terminate).start()
    return {"status": "shutting_down", "message": "Server will shut down momentarily."}
