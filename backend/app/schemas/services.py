from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field

class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    price: Decimal = Field(ge=0, decimal_places=2)
    currency: str = Field(default="EUR", min_length=3, max_length=10)
    estimated_duration_minutes: int | None = Field(default=None, ge=1, le=10080)

class ServiceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=10)
    estimated_duration_minutes: int | None = Field(default=None, ge=1, le=10080)

class ServiceResponse(BaseModel):
    id: int
    name: str
    description: str | None
    price: Decimal
    currency: str
    estimated_duration_minutes: int | None
    template_file: str | None
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True
