from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4
from io import BytesIO

from openpyxl import Workbook

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.database.models.service import Service
from app.database.models.service_field import ServiceField
from app.database.models.service_request import ServiceRequest
from app.database.models.service_request_field import ServiceRequestField
from app.database.models.user import User
from app.dependencies.auth import require_admin, require_employee
from app.schemas.service_requests import ServiceRequestClientDataUpdate, ServiceRequestResponse, ServiceRequestUpdate
from app.services.audit_service import log_action

router = APIRouter(prefix="/service-requests", tags=["Service Requests"])
UPLOAD_DIR = Path("uploads/request_photos")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_PHOTO_SIZE = 5 * 1024 * 1024

def serialize_request(r: ServiceRequest):
    return {
        "id": r.id, "service_id": r.service_id, "employee_id": r.employee_id,
        "price_snapshot": r.price_snapshot, "currency_snapshot": r.currency_snapshot,
        "service_name": r.service.name if r.service else None,
        "employee_username": r.employee.username if r.employee else None,
        "status": r.status, "notes": r.notes,
        "client_name": r.client_name, "client_id": r.client_id,
        "client_languages": r.client_languages, "client_photo": r.client_photo,
        "created_at": r.created_at, "updated_at": r.updated_at, "fields": r.fields,
    }

@router.post("", response_model=ServiceRequestResponse, status_code=status.HTTP_201_CREATED)
def create_service_request(
    service_id: int = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_employee),
):
    """Registra que el empleado ha realizado el servicio.

    El empleado no introduce datos del cliente en SGH.
    """
    service = db.query(Service).filter(
        Service.id == service_id,
        Service.is_active.is_(True),
    ).first()
    if not service:
        raise HTTPException(404, "Servicio no encontrado o inactivo")

    request = ServiceRequest(
        service_id=service.id,
        employee_id=current_user.id,
        price_snapshot=service.price,
        currency_snapshot=service.currency,
        status="COMPLETED",
    )
    try:
        db.add(request)
        db.flush()
        log_action(
            db, current_user.id, "SERVICE_REQUEST_CREATED",
            "service_request", request.id,
            {"service_id": service.id, "price": str(service.price)},
        )
        db.commit()
        db.refresh(request)
        request.service = service
        request.employee = current_user
        return serialize_request(request)
    except Exception:
        db.rollback()
        raise

@router.get("/my", response_model=list[ServiceRequestResponse])
def get_my_requests(db: Session = Depends(get_db), current_user: User = Depends(require_employee)):
    rows = db.query(ServiceRequest).options(joinedload(ServiceRequest.service), joinedload(ServiceRequest.employee)).filter(ServiceRequest.employee_id == current_user.id).order_by(ServiceRequest.created_at.desc()).all()
    return [serialize_request(r) for r in rows]

@router.get("/export")
def export_history(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Exporta el historial operativo a Excel sin datos del cliente."""
    rows = (
        db.query(ServiceRequest)
        .options(
            joinedload(ServiceRequest.service),
            joinedload(ServiceRequest.employee),
        )
        .order_by(ServiceRequest.created_at.desc())
        .all()
    )

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Historial"

    sheet.append([
        "ID", "Servicio", "Empleado", "Precio",
        "Moneda", "Estado", "Fecha", "Notas"
    ])

    for r in rows:
        sheet.append([
            r.id,
            r.service.name if r.service else "",
            r.employee.username if r.employee else "",
            float(r.price_snapshot) if r.price_snapshot is not None else 0,
            r.currency_snapshot or "",
            "Completado" if r.status == "COMPLETED" else r.status,
            r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else "",
            r.notes or "",
        ])

    for column, width in {
        "A":8,"B":28,"C":24,"D":14,"E":12,"F":18,"G":22,"H":50
    }.items():
        sheet.column_dimensions[column].width = width

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="SGH_historial.xlsx"'},
    )

@router.get("/photo/{request_id}")
def get_client_photo(request_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    row=db.query(ServiceRequest).filter(ServiceRequest.id==request_id).first()
    if not row or not row.client_photo: raise HTTPException(404,"Photo not found")
    path=UPLOAD_DIR/row.client_photo
    if not path.exists(): raise HTTPException(404,"Photo not found")
    return FileResponse(path)

@router.get("")
def get_all_requests(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    rows = db.query(ServiceRequest).options(joinedload(ServiceRequest.service), joinedload(ServiceRequest.employee)).order_by(ServiceRequest.created_at.desc()).all()
    return [serialize_request(r) for r in rows]

@router.get("/{request_id}", response_model=ServiceRequestResponse)
def get_request(request_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    row = db.query(ServiceRequest).options(joinedload(ServiceRequest.service), joinedload(ServiceRequest.employee)).filter(ServiceRequest.id == request_id).first()
    if not row: raise HTTPException(404, "Request not found")
    return serialize_request(row)

@router.patch("/{request_id}", response_model=ServiceRequestResponse)
def update_request(request_id: int, data: ServiceRequestUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    row = db.query(ServiceRequest).options(joinedload(ServiceRequest.service), joinedload(ServiceRequest.employee)).filter(ServiceRequest.id == request_id).first()
    if not row: raise HTTPException(404, "Request not found")
    if data.status is not None:
        if data.status not in {"PENDING","IN_PROGRESS","COMPLETED","CANCELLED"}: raise HTTPException(400, "Invalid request status")
        row.status=data.status
    if data.notes is not None: row.notes=data.notes
    log_action(db,current_user.id,"SERVICE_REQUEST_UPDATED","service_request",row.id,{"status":row.status})
    db.commit(); db.refresh(row)
    return serialize_request(row)

@router.patch("/{request_id}/client-data", response_model=ServiceRequestResponse)
def update_client_data(
    request_id: int,
    data: ServiceRequestClientDataUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    row = db.query(ServiceRequest).options(
        joinedload(ServiceRequest.service),
        joinedload(ServiceRequest.employee),
        joinedload(ServiceRequest.fields),
    ).filter(ServiceRequest.id == request_id).first()
    if not row:
        raise HTTPException(404, "Operación no encontrada")

    if data.client_name is not None:
        row.client_name = data.client_name.strip() or None
    if data.client_id is not None:
        row.client_id = data.client_id.strip() or None
    if data.client_languages is not None:
        row.client_languages = data.client_languages.strip() or None
    if data.notes is not None:
        row.notes = data.notes.strip() or None

    valid_fields = {
        f.id for f in db.query(ServiceField).filter(ServiceField.service_id == row.service_id).all()
    }
    for item in data.fields:
        if item.field_id not in valid_fields:
            raise HTTPException(400, "El campo no pertenece a este servicio")
        existing = next((f for f in row.fields if f.field_id == item.field_id), None)
        if existing:
            existing.value = item.value
        else:
            row.fields.append(ServiceRequestField(field_id=item.field_id, value=item.value))

    log_action(db, current_user.id, "SERVICE_REQUEST_CLIENT_DATA_UPDATED", "service_request", row.id)
    db.commit()
    db.refresh(row)
    return serialize_request(row)

@router.delete("/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
def undo_request(request_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_employee)):
    row=db.query(ServiceRequest).filter(ServiceRequest.id==request_id, ServiceRequest.employee_id==current_user.id).first()
    if not row: raise HTTPException(404,"Request not found")
    if datetime.utcnow() - row.created_at > timedelta(minutes=5):
        raise HTTPException(403,"La ventana para deshacer esta operación ha expirado")
    photo=row.client_photo
    db.delete(row)
    log_action(db,current_user.id,"SERVICE_REQUEST_UNDONE","service_request",request_id)
    db.commit()
    if photo:
        path=UPLOAD_DIR/photo
        if path.exists():
            try: path.unlink()
            except OSError: pass
    return None
