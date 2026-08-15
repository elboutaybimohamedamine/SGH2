from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models.service import Service
from app.dependencies.auth import require_admin, get_current_user
from app.schemas.services import ServiceResponse, ServiceUpdate
from app.services.audit_service import log_action

router = APIRouter(prefix="/services", tags=["Services"])
UPLOAD_DIR = Path("uploads/services")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_TEMPLATE_SIZE = 5 * 1024 * 1024
ALLOWED_DOCX = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",
}

@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
async def create_service(
    name: str = Form(...),
    description: str | None = Form(None),
    price: float = Form(...),
    currency: str = Form("EUR"),
    estimated_duration_minutes: int | None = Form(None),
    template_file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    name = name.strip()
    if len(name) < 2:
        raise HTTPException(400, "El nombre del servicio debe tener al menos 2 caracteres")
    if price < 0:
        raise HTTPException(400, "El precio no puede ser negativo")
    if estimated_duration_minutes is not None and estimated_duration_minutes < 1:
        raise HTTPException(400, "La duración debe ser mayor que 0")

    saved_filename = None
    file_path = None

    if template_file:
        filename = template_file.filename or ""
        if Path(filename).suffix.lower() != ".docx":
            raise HTTPException(400, "Solo se permiten archivos Word .docx")
        if template_file.content_type not in ALLOWED_DOCX:
            raise HTTPException(400, "El archivo debe ser un documento Word .docx")
        content = await template_file.read()
        if not content:
            raise HTTPException(400, "El archivo está vacío")
        if len(content) > MAX_TEMPLATE_SIZE:
            raise HTTPException(413, "El archivo no puede superar 5 MB")
        saved_filename = f"{uuid4().hex}.docx"
        file_path = UPLOAD_DIR / saved_filename
        try:
            file_path.write_bytes(content)
        except OSError as exc:
            raise HTTPException(500, "No se pudo guardar el archivo") from exc

    service = Service(
        name=name,
        description=description.strip() if description else None,
        price=price,
        currency=currency.upper(),
        estimated_duration_minutes=estimated_duration_minutes,
        template_file=saved_filename,
        is_active=True,
    )
    try:
        db.add(service)
        db.flush()
        log_action(db, current_user.id, "SERVICE_CREATED", "service", service.id, {"name": service.name})
        db.commit()
        db.refresh(service)
        return service
    except Exception:
        db.rollback()
        if file_path and file_path.exists():
            try: file_path.unlink()
            except OSError: pass
        raise

@router.get("", response_model=list[ServiceResponse])
def get_services(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    query = db.query(Service).order_by(Service.created_at.desc())
    if current_user.role != "ADMIN":
        query = query.filter(Service.is_active.is_(True))
    return query.all()

@router.get("/{service_id}/demo")
def download_service_demo(service_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service or (current_user.role != "ADMIN" and not service.is_active):
        raise HTTPException(404, "Service not found")
    if not service.template_file:
        raise HTTPException(404, "No hay demo para este servicio")
    path = UPLOAD_DIR / service.template_file
    if not path.exists():
        raise HTTPException(404, "Archivo demo no encontrado")
    return FileResponse(path, filename=f"{service.name}.docx", media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(service_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service or (current_user.role != "ADMIN" and not service.is_active):
        raise HTTPException(404, "Service not found")
    return service

@router.put("/{service_id}", response_model=ServiceResponse)
def update_service(service_id: int, data: ServiceUpdate, db: Session = Depends(get_db), current_user=Depends(require_admin)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service: raise HTTPException(404, "Service not found")
    values = data.model_dump(exclude_unset=True)
    if "name" in values and values["name"]: values["name"] = values["name"].strip()
    if "description" in values and values["description"]: values["description"] = values["description"].strip()
    if "currency" in values and values["currency"]: values["currency"] = values["currency"].upper()
    for key, value in values.items(): setattr(service, key, value)
    log_action(db, current_user.id, "SERVICE_UPDATED", "service", service.id, values)
    db.commit(); db.refresh(service)
    return service

@router.patch("/{service_id}/status", response_model=ServiceResponse)
def change_service_status(service_id: int, db: Session = Depends(get_db), current_user=Depends(require_admin)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service: raise HTTPException(404, "Service not found")
    service.is_active = not service.is_active
    log_action(db, current_user.id, "SERVICE_STATUS_CHANGED", "service", service.id, {"is_active": service.is_active})
    db.commit(); db.refresh(service)
    return service

@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(service_id: int, db: Session = Depends(get_db), current_user=Depends(require_admin)):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service: raise HTTPException(404, "Service not found")
    filename = service.template_file
    db.delete(service)
    try:
        log_action(db, current_user.id, "SERVICE_DELETED", "service", service_id, {"name": service.name})
        db.commit()
    except Exception:
        db.rollback()
        raise
    if filename:
        path = UPLOAD_DIR / filename
        if path.exists():
            try: path.unlink()
            except OSError: pass
    return None
