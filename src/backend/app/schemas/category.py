from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

CategoryType = Literal["Need", "Want", "Saving/Debt"]

class CategoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=100)
    type: CategoryType

class CategoryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    type: CategoryType | None = None

class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)


    id: UUID
    name: str
    type: CategoryType
    is_custom: bool
    is_active: bool