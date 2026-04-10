"""Standard API response envelope."""

from __future__ import annotations

from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Meta(BaseModel):
    total: Optional[int] = None
    page: Optional[int] = None
    limit: Optional[int] = None


class Envelope(BaseModel, Generic[T]):
    data: Optional[T] = None
    error: Optional[str] = None
    meta: Optional[Meta] = None


def ok(data: Any, meta: Meta | None = None) -> dict:
    return {"data": data, "error": None, "meta": meta.model_dump() if meta else None}


def err(message: str) -> dict:
    return {"data": None, "error": message, "meta": None}
