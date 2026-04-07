from flask import Flask

app = Flask(__name__)


@app.get("/health")
def health():
    return {"status": "ok", "service": "internal-mock"}


@app.get("/metadata")
def metadata():
    return {
        "environment": "internal-network",
        "service": "mock",
        "message": "Internal endpoint for integration scenarios",
    }
