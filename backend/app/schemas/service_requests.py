from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field

class ServiceRequestFieldCreate(BaseModel):
    field_id: int = Field(gt=0)
    value: str | None = None

class ServiceRequestCreate(BaseModel):
    service_id: int = Field(gt=0)
    notes: str | None = Field(default=None, max_length=5000)
    fields: list[ServiceRequestFieldCreate] = Field(default_factory=list)


class ServiceRequestClientDataUpdate(BaseModel):
    client_name: str | None = Field(default=None, max_length=150)
    client_id: str | None = Field(default=None, max_length=100)
    client_languages: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=5000)
    fields: list[ServiceRequestFieldCreate] = Field(default_factory=list)

class ServiceRequestUpdate(BaseModel):
    status: str | None = None
    notes: str | None = Field(default=None, max_length=5000)

class ServiceRequestFieldResponse(BaseModel):
    id: int
    request_id: int
    field_id: int
    value: str | None
    class Config: from_attributes = True

class ServiceRequestResponse(BaseModel):
    id: int
    service_id: int
    employee_id: int
    price_snapshot: Decimal
    currency_snapshot: str
    service_name: str | None = None
    employee_username: str | None = None
    status: str
    notes: str | None
    client_name: str | None
    client_id: str | None
    client_languages: str | None
    client_photo: str | None
    created_at: datetime
    updated_at: datetime
    fields: list[ServiceRequestFieldResponse] = Field(default_factory=list)
    class Config: from_attributes = True
