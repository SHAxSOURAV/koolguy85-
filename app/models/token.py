from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class TokenBlacklistModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    token: str
    blacklisted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
