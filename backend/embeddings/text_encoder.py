from __future__ import annotations

import torch
from transformers import AutoModel, AutoTokenizer

from config import settings

_model: AutoModel | None = None
_tokenizer: AutoTokenizer | None = None
_loaded_model_id: str | None = None


def _model_id() -> str:
    return settings.text_embedding_model_id


def _load() -> None:
    global _model, _tokenizer, _loaded_model_id
    mid = _model_id()
    if _model is None or _loaded_model_id != mid:
        _tokenizer = AutoTokenizer.from_pretrained(mid)
        _model = AutoModel.from_pretrained(mid)
        _model.eval()
        _loaded_model_id = mid


def get_embedding_dimension() -> int:
    """Vector size for the configured dedicated text embedding model."""
    _load()
    assert _model is not None
    return int(getattr(_model.config, "hidden_size", 384))


def _mean_pool(last_hidden_state: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
    mask = attention_mask.unsqueeze(-1).expand(last_hidden_state.size()).float()
    masked_embeddings = last_hidden_state * mask
    summed = masked_embeddings.sum(dim=1)
    counts = mask.sum(dim=1).clamp(min=1e-9)
    return summed / counts


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    _load()
    assert _tokenizer is not None
    assert _model is not None

    encoded = _tokenizer(
        texts,
        padding=True,
        truncation=True,
        return_tensors="pt",
    )

    with torch.no_grad():
        outputs = _model(**encoded)
        pooled = _mean_pool(outputs.last_hidden_state, encoded["attention_mask"])
        pooled = torch.nn.functional.normalize(pooled, p=2, dim=1)

    return pooled.cpu().tolist()


def embed_text(text: str) -> list[float]:
    return embed_texts([text])[0]
