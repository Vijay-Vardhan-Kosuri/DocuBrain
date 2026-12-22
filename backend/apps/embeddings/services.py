"""Embedding generation and similarity search services (provider-independent)."""
import hashlib
import math
import re
from typing import Sequence

import httpx
from django.conf import settings

from apps.documents.models import DocumentChunk
from apps.embeddings.models import DocumentEmbeddingReference

TOKEN_RE = re.compile(r"[a-zA-Z0-9_]{2,}")


def _deterministic_local_embedding(text: str, dims: int = 128) -> list[float]:
    """
    Deterministic feature-hashing embedding vector for offline/dev/test mode.
    Produces L2-normalized dense vectors capturing lexical & bigram overlap.
    """
    vec = [0.0] * dims
    tokens = TOKEN_RE.findall(text.lower())
    if not tokens:
        return vec
    for i, tok in enumerate(tokens):
        h1 = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=4).hexdigest(), 16)
        idx = h1 % dims
        sign = 1.0 if (h1 & 1) == 0 else -1.0
        vec[idx] += sign
        if i + 1 < len(tokens):
            bigram = f"{tok}_{tokens[i + 1]}"
            h2 = int(hashlib.blake2b(bigram.encode("utf-8"), digest_size=4).hexdigest(), 16)
            vec[h2 % dims] += 0.5
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def generate_embedding(text: str) -> tuple[list[float], str, str]:
    """Generate an embedding using configured AI provider or deterministic local fallback."""
    api_key = getattr(settings, "AI_API_KEY", "")
    provider = getattr(settings, "AI_PROVIDER", "openai").lower()
    model_name = getattr(settings, "AI_EMBEDDING_MODEL", "text-embedding-3-small")

    if api_key and provider in ("openai", "custom"):
        base_url = getattr(settings, "AI_API_BASE_URL", "") or "https://api.openai.com/v1"
        try:
            resp = httpx.post(
                f"{base_url.rstrip('/')}/embeddings",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model_name, "input": text[:8000]},
                timeout=getattr(settings, "AI_REQUEST_TIMEOUT", 30),
            )
            if resp.status_code == 200:
                data = resp.json()
                vec = data["data"][0]["embedding"]
                return vec, provider, model_name
        except Exception:
            pass

    return _deterministic_local_embedding(text), "local_hash", "hash-128d"


def index_document_chunks(document) -> int:
    """Generate and store embedding references for all chunks of a document."""
    chunks = DocumentChunk.objects.filter(document=document).order_by("chunk_index")
    DocumentEmbeddingReference.objects.filter(document=document).delete()
    created_count = 0
    for chunk in chunks:
        vec, prov, model_name = generate_embedding(chunk.content)
        DocumentEmbeddingReference.objects.create(
            chunk=chunk,
            document=document,
            vector_id=f"{document.id}:{chunk.chunk_index}",
            provider=prov,
            model_name=model_name,
            dimensions=len(vec),
            vector=vec,
        )
        created_count += 1
    return created_count
