from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ServiceField(Base):
    __tablename__ = "service_fields"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    field_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    required: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    placeholder: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    help_text: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    position: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )