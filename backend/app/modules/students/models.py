from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Guardian(Base):
    __tablename__ = "guardians"
    __table_args__ = (
        CheckConstraint("LENGTH(cpf) = 11", name="ck_guardians_cpf_length"),
        UniqueConstraint("cpf", name="uq_guardians_cpf"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    cpf: Mapped[str] = mapped_column(String(11), nullable=False)
    email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    students: Mapped[list["Student"]] = relationship(back_populates="guardian")


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint(
            "cpf IS NULL OR LENGTH(cpf) = 11", name="ck_students_cpf_length"
        ),
        CheckConstraint(
            "birth_date < CURRENT_DATE", name="ck_students_birth_date_past"
        ),
        UniqueConstraint("cpf", name="uq_students_cpf"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    guardian_id: Mapped[int | None] = mapped_column(
        ForeignKey("guardians.id", ondelete="RESTRICT"), nullable=True
    )
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    cpf: Mapped[str | None] = mapped_column(String(11), nullable=True)
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("TRUE")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    guardian: Mapped[Guardian | None] = relationship(back_populates="students")
