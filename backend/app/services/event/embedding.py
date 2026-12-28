"""事件聚合的可选语义向量。

优先使用 sentence-transformers 的中文向量模型；如果未安装依赖、模型下载失败或推理异常，
返回 None，由调用方自动回退到字符二元组相似度。
"""

from __future__ import annotations

import logging
import math
import os
import threading

from app.core.config import get_settings

logger = logging.getLogger(__name__)
_model = None
_failed = False
_lock = threading.Lock()


def _get_model():
    global _model, _failed
    settings = get_settings()
    if not settings.embedding_enabled or _failed:
        return None
    if _model is not None:
        return _model

    with _lock:
        if _model is not None or _failed:
            return _model
        try:
            if settings.hf_endpoint:
                os.environ.setdefault("HF_ENDPOINT", settings.hf_endpoint)
            from sentence_transformers import SentenceTransformer

            try:
                # 已下载过的模型优先离线加载，避免每次启动都访问 Hub。
                _model = SentenceTransformer(
                    settings.embedding_model,
                    device=settings.embedding_device,
                    local_files_only=True,
                )
            except Exception:
                _model = SentenceTransformer(
                    settings.embedding_model,
                    device=settings.embedding_device,
                )
        except Exception as exc:
            _failed = True
            logger.warning("embedding model unavailable, fallback to bigram: %s", exc)
            return None
    return _model


def embed_texts(texts: list[str]) -> list[list[float]] | None:
    """返回归一化后的向量；模型不可用时返回 None。"""
    if not texts:
        return []
    model = _get_model()
    if model is None:
        return None
    try:
        vectors = model.encode(
            list(texts),
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
            batch_size=32,
        )
        return vectors.tolist()
    except Exception as exc:
        logger.warning("embedding failed, fallback to bigram: %s", exc)
        return None


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for x, y in zip(a, b):
        dot += x * y
        norm_a += x * x
        norm_b += y * y
    if norm_a <= 0 or norm_b <= 0:
        return 0.0
    return dot / (math.sqrt(norm_a) * math.sqrt(norm_b))
