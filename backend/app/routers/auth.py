from datetime import datetime
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database.models.user import User
from app.schemas.auth import LoginRequest, UserResponse, ChangePasswordRequest
from app.security import verify_password, hash_password
from app.services.session_service import create_session, get_session, delete_session
from app.services.audit_service import log_action
from app.dependencies.auth import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=UserResponse)
def login(data: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username.strip()).first()
    if not user or not user.is_active or not verify_password(data.password, user.password_hash):
        if user: log_action(db, user.id, "LOGIN_FAILURE", "user", user.id)
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    session_id = create_session(db, user.id)
    user.last_login_at = datetime.utcnow()
    log_action(db, user.id, "LOGIN_SUCCESS", "user", user.id)
    db.commit()
    response.set_cookie(key="session", value=session_id, httponly=True, secure=False, samesite="lax", max_age=60*60*8, path="/")
    return user

@router.post("/change-password")
def change_password(data: ChangePasswordRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="La contraseña actual no es correcta")
    current_user.password_hash = hash_password(data.new_password)
    log_action(db, current_user.id, "PASSWORD_CHANGED", "user", current_user.id)
    db.commit()
    return {"message": "Contraseña actualizada correctamente"}

@router.get("/me", response_model=UserResponse)
def me(session: str | None = Cookie(default=None), db: Session = Depends(get_db)):
    if not session: raise HTTPException(401, "Not authenticated")
    current_session = get_session(db, session)
    if not current_session: raise HTTPException(401, "Invalid or expired session")
    user = db.query(User).filter(User.id == current_session.user_id).first()
    if not user or not user.is_active: raise HTTPException(401, "User not found or inactive")
    return user

@router.post("/logout")
def logout(response: Response, session: str | None = Cookie(default=None), db: Session = Depends(get_db)):
    if session: delete_session(db, session)
    response.delete_cookie(key="session", path="/")
    return {"message": "Logged out successfully"}
