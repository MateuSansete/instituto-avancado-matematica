from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    Boolean,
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
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.modules.auth.models import User


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint(
            "level IN ('FUNDAMENTAL', 'MEDIO', 'OLIMPICO', 'SUPERIOR')",
            name="ck_courses_level",
        ),
        CheckConstraint(
            "modality IN ('PRESENCIAL', 'ONLINE', 'HIBRIDO')",
            name="ck_courses_modality",
        ),
        CheckConstraint("default_monthly_fee >= 0", name="ck_courses_monthly_fee"),
        CheckConstraint("duration_months > 0", name="ck_courses_duration_months"),
        UniqueConstraint("slug", name="uq_courses_slug"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    level: Mapped[str] = mapped_column(String(30), nullable=False)
    modality: Mapped[str] = mapped_column(String(30), nullable=False)
    syllabus: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    default_monthly_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    duration_months: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("TRUE")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    classes: Mapped[list["Class"]] = relationship(back_populates="course")


class Class(Base):
    __tablename__ = "classes"
    __table_args__ = (
        CheckConstraint("max_students > 0", name="ck_classes_max_students"),
        CheckConstraint("end_date >= start_date", name="ck_classes_date_range"),
        CheckConstraint(
            "status IN ('OPEN', 'IN_PROGRESS', 'FINISHED', 'CANCELLED')",
            name="ck_classes_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False
    )
    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    academic_term: Mapped[str] = mapped_column(String(20), nullable=False)
    max_students: Mapped[int] = mapped_column(Integer, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'OPEN'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    course: Mapped[Course] = relationship(back_populates="classes")
    teacher: Mapped[User] = relationship()
    schedules: Mapped[list["ClassSchedule"]] = relationship(
        back_populates="class_", cascade="all, delete-orphan"
    )


class ClassSchedule(Base):
    __tablename__ = "class_schedules"
    __table_args__ = (
        CheckConstraint("day_of_week BETWEEN 0 AND 6", name="ck_class_schedules_day"),
        CheckConstraint("end_time > start_time", name="ck_class_schedules_time_range"),
        UniqueConstraint(
            "class_id", "day_of_week", "start_time", name="uq_class_schedules_slot"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE"), nullable=False
    )
    day_of_week: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    room: Mapped[str | None] = mapped_column(String(50), nullable=True)
    class_: Mapped[Class] = relationship(back_populates="schedules")
