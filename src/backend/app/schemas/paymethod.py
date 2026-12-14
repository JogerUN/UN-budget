from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

PayMethodType = Literal["Bank", "Cash", "Digital Wallet"]

class PayMethodCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=100)
    type: PayMethodType

class PayMethodUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    type: PayMethodType | None = None
    is_active: bool | None = None

class PayMethodRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    type: PayMethodType
    is_active: bool