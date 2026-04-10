"""Internal mock service used for integration and SSRF scenarios."""

from flask import Flask

app = Flask(__name__)


@app.get("/health")
def health():
    """Return service health payload."""
    return {"status": "ok", "service": "internal-mock"}


@app.get("/metadata")
def metadata():
    """Return sample internal metadata payload."""
    return {
        "environment": "internal-network",
        "service": "mock",
        "message": "Internal endpoint for integration scenarios",
    }
