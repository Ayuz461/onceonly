"""The OnceOnly web server. Day 1: only enough to prove that deployment works."""

import os

from fastapi import FastAPI

app = FastAPI(title="OnceOnly")


@app.get("/")
def home() -> dict[str, str]:
    return {"message": "Hello from OnceOnly"}


@app.get("/health")
def health() -> dict[str, str]:
    # The image build sets COMMIT. The deploy script reads it back from here
    # to check that the new version is the one answering.
    return {"status": "ok", "commit": os.environ.get("COMMIT", "dev")}
