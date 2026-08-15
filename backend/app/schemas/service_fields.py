from pydantic import BaseModel, Field


class ServiceFieldCreate(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=100
    )

    field_type: str = Field(
        min_length=1,
        max_length=30
    )

    required: bool = False

    placeholder: str | None = Field(
        default=None,
        max_length=255
    )

    help_text: str | None = Field(
        default=None,
        max_length=500
    )

    position: int = Field(
        default=0,
        ge=0
    )


class ServiceFieldUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    field_type: str | None = Field(
        default=None,
        min_length=1,
        max_length=30
    )

    required: bool | None = None

    placeholder: str | None = Field(
        default=None,
        max_length=255
    )

    help_text: str | None = Field(
        default=None,
        max_length=500
    )

    position: int | None = Field(
        default=None,
        ge=0
    )


class ServiceFieldResponse(BaseModel):
    id: int
    service_id: int
    name: str
    field_type: str
    required: bool
    placeholder: str | None
    help_text: str | None
    position: int

    class Config:
        from_attributes = True