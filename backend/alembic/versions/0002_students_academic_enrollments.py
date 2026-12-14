"""Add students, academic, and enrollment modules."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_students_academic"
down_revision: str | None = "0001_create_users"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "guardians",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("cpf", sa.String(length=11), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=True),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.CheckConstraint("LENGTH(cpf) = 11", name="ck_guardians_cpf_length"),
        sa.UniqueConstraint("cpf", name="uq_guardians_cpf"),
    )
    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("guardian_id", sa.Integer(), nullable=True),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("cpf", sa.String(length=11), nullable=True),
        sa.Column("birth_date", sa.Date(), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=True),
        sa.Column("phone", sa.String(length=20), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("TRUE"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "cpf IS NULL OR LENGTH(cpf) = 11", name="ck_students_cpf_length"
        ),
        sa.CheckConstraint(
            "birth_date < CURRENT_DATE", name="ck_students_birth_date_past"
        ),
        sa.ForeignKeyConstraint(["guardian_id"], ["guardians.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("cpf", name="uq_students_cpf"),
    )
    op.create_table(
        "courses",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=140), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("level", sa.String(length=30), nullable=False),
        sa.Column("modality", sa.String(length=30), nullable=False),
        sa.Column(
            "syllabus",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("default_monthly_fee", sa.Numeric(10, 2), nullable=False),
        sa.Column("duration_months", sa.Integer(), nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("TRUE"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "level IN ('FUNDAMENTAL', 'MEDIO', 'OLIMPICO', 'SUPERIOR')",
            name="ck_courses_level",
        ),
        sa.CheckConstraint(
            "modality IN ('PRESENCIAL', 'ONLINE', 'HIBRIDO')",
            name="ck_courses_modality",
        ),
        sa.CheckConstraint("default_monthly_fee >= 0", name="ck_courses_monthly_fee"),
        sa.CheckConstraint("duration_months > 0", name="ck_courses_duration_months"),
        sa.UniqueConstraint("slug", name="uq_courses_slug"),
    )
    op.create_table(
        "classes",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("teacher_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("academic_term", sa.String(length=20), nullable=False),
        sa.Column("max_students", sa.Integer(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'OPEN'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.CheckConstraint("max_students > 0", name="ck_classes_max_students"),
        sa.CheckConstraint("end_date >= start_date", name="ck_classes_date_range"),
        sa.CheckConstraint(
            "status IN ('OPEN', 'IN_PROGRESS', 'FINISHED', 'CANCELLED')",
            name="ck_classes_status",
        ),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["teacher_id"], ["users.id"], ondelete="RESTRICT"),
    )
    op.create_table(
        "class_schedules",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("day_of_week", sa.SmallInteger(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("room", sa.String(length=50), nullable=True),
        sa.CheckConstraint(
            "day_of_week BETWEEN 0 AND 6", name="ck_class_schedules_day"
        ),
        sa.CheckConstraint(
            "end_time > start_time", name="ck_class_schedules_time_range"
        ),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "class_id",
            "day_of_week",
            "start_time",
            name="uq_class_schedules_slot",
        ),
    )
    op.create_table(
        "pre_enrollments",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("class_id", sa.Integer(), nullable=True),
        sa.Column("student_name", sa.String(length=150), nullable=False),
        sa.Column("student_birth_date", sa.Date(), nullable=True),
        sa.Column("student_email", sa.String(length=150), nullable=True),
        sa.Column("student_phone", sa.String(length=20), nullable=False),
        sa.Column("guardian_name", sa.String(length=150), nullable=True),
        sa.Column("guardian_phone", sa.String(length=20), nullable=True),
        sa.Column("preferred_shift", sa.String(length=20), nullable=True),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'PENDING'"),
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'CONTACTED', 'CONVERTED', 'REJECTED')",
            name="ck_pre_enrollments_status",
        ),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="SET NULL"),
    )
    op.create_table(
        "enrollments",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("pre_enrollment_id", sa.Integer(), nullable=True),
        sa.Column(
            "enrollment_date",
            sa.Date(),
            server_default=sa.text("CURRENT_DATE"),
            nullable=False,
        ),
        sa.Column("monthly_fee", sa.Numeric(10, 2), nullable=False),
        sa.Column(
            "due_day", sa.SmallInteger(), server_default=sa.text("10"), nullable=False
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'ACTIVE'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.CheckConstraint("monthly_fee >= 0", name="ck_enrollments_monthly_fee"),
        sa.CheckConstraint("due_day BETWEEN 1 AND 28", name="ck_enrollments_due_day"),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'LOCKED', 'CANCELLED', 'COMPLETED')",
            name="ck_enrollments_status",
        ),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["pre_enrollment_id"], ["pre_enrollments.id"], ondelete="SET NULL"
        ),
        sa.UniqueConstraint(
            "student_id", "class_id", name="uq_enrollments_student_class"
        ),
        sa.UniqueConstraint(
            "pre_enrollment_id", name="uq_enrollments_pre_enrollment_id"
        ),
    )


def downgrade() -> None:
    op.drop_table("enrollments")
    op.drop_table("pre_enrollments")
    op.drop_table("class_schedules")
    op.drop_table("classes")
    op.drop_table("courses")
    op.drop_table("students")
    op.drop_table("guardians")
