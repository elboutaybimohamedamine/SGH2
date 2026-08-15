from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models.service import Service
from app.database.models.service_field import ServiceField
from app.dependencies.auth import require_admin
from app.schemas.service_fields import (
    ServiceFieldCreate,
    ServiceFieldResponse,
    ServiceFieldUpdate,
)

router = APIRouter(
    prefix="/services",
    tags=["Service Fields"],
)


ALLOWED_FIELD_TYPES = {
    "text",
    "textarea",
    "email",
    "phone",
    "number",
    "date",
    "select",
    "checkbox",
    "radio",
    "file",
    "image",
}


@router.get(
    "/{service_id}/fields",
    response_model=list[ServiceFieldResponse],
)
def get_service_fields(
    service_id: int,
    db: Session = Depends(get_db),
):
    service = db.query(Service).filter(
        Service.id == service_id
    ).first()

    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found",
        )

    return (
        db.query(ServiceField)
        .filter(ServiceField.service_id == service_id)
        .order_by(ServiceField.position)
        .all()
    )


@router.post(
    "/{service_id}/fields",
    response_model=ServiceFieldResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_service_field(
    service_id: int,
    data: ServiceFieldCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    service = db.query(Service).filter(
        Service.id == service_id
    ).first()

    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found",
        )

    if data.field_type not in ALLOWED_FIELD_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid field type",
        )

    field = ServiceField(
        service_id=service_id,
        name=data.name,
        field_type=data.field_type,
        required=data.required,
        placeholder=data.placeholder,
        help_text=data.help_text,
        position=data.position,
    )

    db.add(field)
    db.commit()
    db.refresh(field)

    return field


@router.put(
    "/fields/{field_id}",
    response_model=ServiceFieldResponse,
)
def update_service_field(
    field_id: int,
    data: ServiceFieldUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    field = db.query(ServiceField).filter(
        ServiceField.id == field_id
    ).first()

    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service field not found",
        )

    update_data = data.model_dump(
        exclude_unset=True
    )

    if (
        "field_type" in update_data
        and update_data["field_type"] not in ALLOWED_FIELD_TYPES
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid field type",
        )

    for key, value in update_data.items():
        setattr(field, key, value)

    db.commit()
    db.refresh(field)

    return field


@router.delete(
    "/fields/{field_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_service_field(
    field_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    field = db.query(ServiceField).filter(
        ServiceField.id == field_id
    ).first()

    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service field not found",
        )

    db.delete(field)
    db.commit()

    return None