import os

import psycopg
from fastapi import FastAPI

app = FastAPI(title="Network Forensics Framework", version="0.1.0")


@app.get("/health")
def health():
    """Check that the API is up and can reach the database."""
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("SELECT 1")
    return {"status": "ok", "database": "ok"}
