import calendar
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.modules.enrollments.models import Enrollment
from app.modules.finance.models import Invoice, Payment
from app.modules.finance.schemas import (
    InvoiceGenerateRequest,
    PaymentCreate,
)


class InsufficientPaymentError(ValueError):
    pass


def due_date_for(reference_month: str, due_day: int) -> date:
    year, month = (int(value) for value in reference_month.split("-"))
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(due_day, last_day))


def generate_invoices(
    db: Session, data: InvoiceGenerateRequest
) -> tuple[int, int, list[Invoice]]:
    statement = select(Enrollment).where(Enrollment.status == "ACTIVE")
    if data.enrollment_id is not None:
        enrollment = db.get(Enrollment, data.enrollment_id)
        if enrollment is None:
            raise LookupError("Matrícula não encontrada.")
        if enrollment.status != "ACTIVE":
            raise ValueError("A matrícula deve estar ativa para gerar mensalidade.")
        statement = statement.where(Enrollment.id == enrollment.id)
    enrollments = list(db.scalars(statement.order_by(Enrollment.id)).all())
    if not enrollments:
        return 0, 0, []

    existing_ids = set(
        db.scalars(
            select(Invoice.enrollment_id).where(
                Invoice.reference_month == data.reference_month,
                Invoice.enrollment_id.in_([item.id for item in enrollments]),
            )
        ).all()
    )
    values = [
        {
            "enrollment_id": enrollment.id,
            "reference_month": data.reference_month,
            "due_date": due_date_for(data.reference_month, enrollment.due_day),
            "amount": enrollment.monthly_fee,
            "discount": Decimal("0.00"),
        }
        for enrollment in enrollments
        if enrollment.id not in existing_ids
    ]

    try:
        created_ids = []
        if values:
            statement = (
                insert(Invoice)
                .values(values)
                .on_conflict_do_nothing(
                    constraint="uq_invoices_enrollment_reference_month"
                )
                .returning(Invoice.id)
            )
            created_ids = list(db.scalars(statement).all())
        db.commit()
    except Exception:
        db.rollback()
        raise

    invoices = (
        list(
            db.scalars(
                select(Invoice)
                .options(joinedload(Invoice.enrollment))
                .where(Invoice.id.in_(created_ids))
                .order_by(Invoice.id)
            ).all()
        )
        if created_ids
        else []
    )
    skipped_count = len(enrollments) - len(created_ids)
    return len(created_ids), skipped_count, invoices


def list_invoices(
    db: Session,
    *,
    reference_month: str | None = None,
    status: str | None = None,
    overdue_only: bool = False,
    student_id: int | None = None,
) -> list[Invoice]:
    statement = select(Invoice).order_by(Invoice.due_date, Invoice.id)
    if reference_month is not None:
        statement = statement.where(Invoice.reference_month == reference_month)
    if status is not None:
        statement = statement.where(Invoice.status == status)
    if overdue_only:
        statement = statement.where(
            Invoice.status == "PENDING", Invoice.due_date < date.today()
        )
    if student_id is not None:
        statement = statement.join(Enrollment).where(
            Enrollment.student_id == student_id
        )
    return list(db.scalars(statement).unique().all())


def cancel_invoice(db: Session, invoice_id: int) -> Invoice | None:
    invoice = db.scalar(
        select(Invoice).where(Invoice.id == invoice_id).with_for_update()
    )
    if invoice is None:
        return None
    if invoice.status != "PENDING":
        raise ValueError("Somente mensalidades pendentes podem ser canceladas.")
    invoice.status = "CANCELLED"
    db.commit()
    db.refresh(invoice)
    return invoice


def register_payment(db: Session, invoice_id: int, data: PaymentCreate) -> Payment:
    try:
        invoice = db.scalar(
            select(Invoice).where(Invoice.id == invoice_id).with_for_update()
        )
        if invoice is None:
            raise LookupError("Mensalidade não encontrada.")
        if invoice.status != "PENDING":
            raise ValueError("A mensalidade não está pendente.")
        net_amount = invoice.amount - invoice.discount
        if data.paid_amount < net_amount:
            raise InsufficientPaymentError(
                "O pagamento deve cobrir o valor líquido da mensalidade."
            )
        payment = Payment(
            invoice_id=invoice.id,
            paid_amount=data.paid_amount,
            payment_date=data.payment_date or date.today(),
            payment_method=data.payment_method,
            notes=data.notes,
        )
        db.add(payment)
        invoice.status = "PAID"
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(payment)
    return payment


def list_payments(
    db: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[Payment]:
    statement = select(Payment).order_by(Payment.payment_date.desc(), Payment.id.desc())
    if start_date is not None:
        statement = statement.where(Payment.payment_date >= start_date)
    if end_date is not None:
        statement = statement.where(Payment.payment_date <= end_date)
    return list(db.scalars(statement).all())
