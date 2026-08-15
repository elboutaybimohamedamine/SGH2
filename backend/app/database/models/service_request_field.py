from sqlalchemy import ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ServiceRequestField(Base):
    __tablename__ = "service_request_fields"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    request_id: Mapped[int] = mapped_column(
        ForeignKey(
            "service_requests.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    field_id: Mapped[int] = mapped_column(
        ForeignKey(
            "service_fields.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    request = relationship(
        "ServiceRequest",
        foreign_keys=[request_id],
    )

    field = relationship(
        "ServiceField",
        foreign_keys=[field_id],
    )