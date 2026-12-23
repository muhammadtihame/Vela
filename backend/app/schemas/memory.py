"""Memory schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

MemoryCategory = Literal["preference", "profile", "summary", "instruction", "fact", "task_context"]


class MemoryCreateRequest(BaseModel):
    category: MemoryCategory
    content: str = Field(..., min_length=1, max_length=4000)
    expires_in_days: int | None = Field(default=None, ge=1, le=3650)
    user_approved: bool = True


class MemoryResponse(BaseModel):
    id: str
    user_id: str
    category: MemoryCategory
    content: str
    created_at: datetime
    expires_at: datetime | None
    user_approved: bool


class MemoryExportResponse(BaseModel):
    user_id: str
    exported_at: datetime
    count: int
    records: list[MemoryResponse]
