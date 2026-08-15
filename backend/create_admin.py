from getpass import getpass

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.models.user import User
from app.security import hash_password


def create_admin():
    username = input("Admin username: ").strip()
    full_name = input("Admin full name: ").strip()
    password = getpass("Admin password: ")

    if not username or not full_name or not password:
        print("All fields are required.")
        return

    if len(password) < 8:
        print("Password must contain at least 8 characters.")
        return

    engine = create_engine(settings.DATABASE_URL)

    with Session(engine) as session:
        existing_user = session.query(User).filter(
            User.username == username
        ).first()

        if existing_user:
            print("Username already exists.")
            return

        admin = User(
            username=username,
            full_name=full_name,
            password_hash=hash_password(password),
            role="ADMIN",
            is_active=True,
        )

        session.add(admin)
        session.commit()

        print("Admin created successfully.")


if __name__ == "__main__":
    create_admin()