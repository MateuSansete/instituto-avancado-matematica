from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class PreEnrollment(Base):
    __tablename__ = "pre_enrollments"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING', 'CONTACTED', 'CONVERTED', 'REJECTED')",
            name="ck_pre_enrollments_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False
    )
    class_id: Mapped[int | None] = mapped_column(
        ForeignKey("classes.id", ondelete="SET NULL"), nullable=True
    )
    student_name: Mapped[str] = mapped_column(String(150), nullable=False)
    student_birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    student_email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    student_phone: Mapped[str] = mapped_column(String(20), nullable=False)
    guardian_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    guardian_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    preferred_shift: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'PENDING'")
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    course = relationship("Course")
    class_ = relationship("Class")


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (
        CheckConstraint("monthly_fee >= 0", name="ck_enrollments_monthly_fee"),
        CheckConstraint("due_day BETWEEN 1 AND 28", name="ck_enrollments_due_day"),
        CheckConstraint(
            "status IN ('ACTIVE', 'LOCKED', 'CANCELLED', 'COMPLETED')",
            name="ck_enrollments_status",
        ),
        UniqueConstraint("student_id", "class_id", name="uq_enrollments_student_class"),
        UniqueConstraint("pre_enrollment_id", name="uq_enrollments_pre_enrollment_id"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"), nullable=False
    )
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False
    )
    pre_enrollment_id: Mapped[int | None] = mapped_column(
        ForeignKey("pre_enrollments.id", ondelete="SET NULL"), nullable=True
    )
    enrollment_date: Mapped[date] = mapped_column(
        Date, nullable=False, server_default=text("CURRENT_DATE")
    )
    monthly_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    due_day: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("10")
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'ACTIVE'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    student = relationship("Student")
    class_ = relationship("Class")
    pre_enrollment = relationship("PreEnrollment")
