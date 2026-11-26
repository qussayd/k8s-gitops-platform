import os
import socket
from fastapi import FastAPI

app = FastAPI(title="Kubernetes GitOps Service")

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
ENVIRONMENT = os.getenv("ENVIRONMENT", "production")

@app.get("/")
def read_root():
    return {
        "service": "cloud-api",
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "pod_hostname": socket.gethostname()
    }

@app.get("/healthz")
def liveness_probe():
    return {"status": "alive"}

@app.get("/readyz")
def readiness_probe():
    return {"status": "ready"}
