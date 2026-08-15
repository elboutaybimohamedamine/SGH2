import json
from sqlalchemy.orm import Session
from app.database.models.audit_log import AuditLog

def log_action(db: Session, user_id: int | None, action: str, entity: str | None = None, entity_id: int | None = None, metadata: dict | None = None) -> None:
    db.add(AuditLog(user_id=user_id, action=action, entity=entity, entity_id=entity_id, metadata_json=json.dumps(metadata or {}, ensure_ascii=False)))
