from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy import create_engine
from sqlalchemy.orm import Session as DBSession

from app.core.config import settings
from app.database.models.user import User
from app.services.session_service import get_session


engine = create_engine(settings.DATABASE_URL)


def get_current_user(
    session: str | None = Cookie(default=None),
) -> User:

    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    with DBSession(engine) as db:

        current_session = get_session(
            db=db,
            session_id=session,
        )

        if not current_session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired session",
            )

        user = db.query(User).filter(
            User.id == current_session.user_id
        ).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled",
            )

        return user
def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:

    if current_user.role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    return current_user


def require_employee(
    current_user: User = Depends(get_current_user),
) -> User:

    if current_user.role != "EMPLOYEE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employee access required",
        )

    return current_user