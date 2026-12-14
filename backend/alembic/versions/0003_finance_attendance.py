"""Add finance and attendance modules."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_finance_attendance"
down_revision: str | None = "0002_students_academic"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "invoices",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("enrollment_id", sa.Integer(), nullable=False),
        sa.Column("reference_month", sa.String(length=7), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column(
            "discount",
            sa.Numeric(10, 2),
            server_default=sa.text("0.00"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'PENDING'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "reference_month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'",
            name="ck_invoices_reference_month",
        ),
        sa.CheckConstraint("amount >= 0", name="ck_invoices_amount"),
        sa.CheckConstraint(
            "discount >= 0 AND discount <= amount",
            name="ck_invoices_discount",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'PAID', 'CANCELLED')",
            name="ck_invoices_status",
        ),
        sa.ForeignKeyConstraint(
            ["enrollment_id"], ["enrollments.id"], ondelete="RESTRICT"
        ),
        sa.UniqueConstraint(
            "enrollment_id",
            "reference_month",
            name="uq_invoices_enrollment_reference_month",
        ),
    )
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("invoice_id", sa.Integer(), nullable=False),
        sa.Column("paid_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column(
            "payment_date",
            sa.Date(),
            server_default=sa.text("CURRENT_DATE"),
            nullable=False,
        ),
        sa.Column("payment_method", sa.String(length=20), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.CheckConstraint("paid_amount > 0", name="ck_payments_paid_amount"),
        sa.CheckConstraint(
            "payment_method IN ('PIX', 'CREDIT_CARD', 'DEBIT_CARD', 'CASH', 'TRANSFER')",
            name="ck_payments_payment_method",
        ),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], ondelete="RESTRICT"),
    )
    op.create_table(
        "lessons",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("lesson_date", sa.Date(), nullable=False),
        sa.Column("topic", sa.String(length=200), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("class_id", "lesson_date", name="uq_lessons_class_date"),
    )
    op.create_table(
        "attendances",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("enrollment_id", sa.Integer(), nullable=False),
        sa.Column(
            "present", sa.Boolean(), server_default=sa.text("TRUE"), nullable=False
        ),
        sa.Column("justification", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["enrollment_id"], ["enrollments.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint(
            "lesson_id",
            "enrollment_id",
            name="uq_attendances_lesson_enrollment",
        ),
    )


def downgrade() -> None:
    op.drop_table("attendances")
    op.drop_table("lessons")
    op.drop_table("payments")
    op.drop_table("invoices")
