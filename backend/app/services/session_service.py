import secrets
from datetime import datetime, timedelta
from sqlalchemy.orm import Session as DBSession
from app.database.models.session import Session
SESSION_DURATION_HOURS = 8

def create_session(db: DBSession, user_id: int) -> str:
    session_id = secrets.token_urlsafe(48)
    new_session = Session(id=session_id, user_id=user_id, expires_at=datetime.utcnow() + timedelta(hours=SESSION_DURATION_HOURS))
    db.add(new_session); db.flush(); return session_id

def get_session(db: DBSession, session_id: str) -> Session | None:
    session = db.query(Session).filter(Session.id == session_id).first()
    if not session: return None
    if session.expires_at <= datetime.utcnow():
        db.delete(session); db.commit(); return None
    return session

def delete_session(db: DBSession, session_id: str) -> None:
    session = db.query(Session).filter(Session.id == session_id).first()
    if session: db.delete(session); db.commit()
