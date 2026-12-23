"""Calls to the Google Gemini API.

Records are sent to Google. On the free tier Google may use and review them,
so use this with SYNTHETIC data only.
"""

import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
EMBED_MODEL = os.getenv("EMBED_MODEL", "gemini-embedding-2")
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite")
EMBEDDING_SIZE = 768
RETRY_WAITS = (15, 30, 60, 60, 60)


def _post(path: str, payload: dict) -> dict:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise httpx.HTTPError("GEMINI_API_KEY is missing from .env")

    with httpx.Client(timeout=120) as client:
        for wait in (*RETRY_WAITS, None):
            response = client.post(
                f"{BASE_URL}/{path}",
                json=payload,
                headers={"x-goog-api-key": key},
            )
            # 429: free-tier rate limit. 503: model busy.
            if response.status_code not in (429, 503) or wait is None:
                break
            print(f"Gemini is busy or rate limited; waiting {wait} seconds...")
            time.sleep(wait)

    if response.is_error:
        raise httpx.HTTPError(f"Gemini {response.status_code}: {response.text[:500]}")
    return response.json()


def embed(texts: list[str]) -> list[list[float]]:
    requests = [
        {
            "model": f"models/{EMBED_MODEL}",
            "content": {"parts": [{"text": text}]},
            "outputDimensionality": EMBEDDING_SIZE,
        }
        for text in texts
    ]
    data = _post(f"models/{EMBED_MODEL}:batchEmbedContents", {"requests": requests})
    return [item["values"] for item in data["embeddings"]]


def chat(system: str, user: str) -> str:
    data = _post(
        f"models/{CHAT_MODEL}:generateContent",
        {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
        },
    )
    candidates = data.get("candidates") or [{}]
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    if not text.strip():
        raise httpx.HTTPError("Gemini returned no answer")
    return text.strip()
