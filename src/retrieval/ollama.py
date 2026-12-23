"""Calls to the local Ollama server. Patient data stays on this laptop."""

import os

import httpx

BASE_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
CHAT_MODEL = os.getenv("CHAT_MODEL", "llama3.2:3b")


def _post(path: str, payload: dict) -> dict:
    # trust_env=False keeps system proxies away from patient data.
    with httpx.Client(base_url=BASE_URL, timeout=300, trust_env=False) as client:
        response = client.post(path, json=payload)
        response.raise_for_status()
        return response.json()


def embed(texts: list[str]) -> list[list[float]]:
    return _post("/api/embed", {"model": EMBED_MODEL, "input": texts})["embeddings"]


def chat(system: str, user: str) -> str:
    data = _post(
        "/api/chat",
        {
            "model": CHAT_MODEL,
            "stream": False,
            "options": {"temperature": 0, "num_ctx": 4096},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        },
    )
    return data["message"]["content"].strip()
