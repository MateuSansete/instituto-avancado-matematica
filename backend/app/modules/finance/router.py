from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_admin
from app.modules.auth.models import User
from app.modules.finance import service
from app.modules.finance.schemas import (
    InvoiceCancelResponse,
    InvoiceGenerateRequest,
    InvoiceGenerationResponse,
    InvoiceOut,
    InvoiceStatus,
    PaymentCreate,
    PaymentOut,
)

invoices_router = APIRouter(prefix="/invoices", tags=["finance"])
payments_router = APIRouter(prefix="/payments", tags=["finance"])


@invoices_router.post(
    "/generate",
    response_model=InvoiceGenerationResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_invoices(
    data: InvoiceGenerateRequest,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        created_count, skipped_count, invoices = service.generate_invoices(db, data)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return InvoiceGenerationResponse(
        created_count=created_count,
        skipped_count=skipped_count,
        invoices=invoices,
    )


@invoices_router.get("", response_model=list[InvoiceOut])
def read_invoices(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
    reference_month: Annotated[
        str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    ] = None,
    status_filter: Annotated[InvoiceStatus | None, Query(alias="status")] = None,
    overdue_only: bool = False,
    student_id: int | None = None,
):
    return service.list_invoices(
        db,
        reference_month=reference_month,
        status=status_filter,
        overdue_only=overdue_only,
        student_id=student_id,
    )


@invoices_router.patch("/{invoice_id}/cancel", response_model=InvoiceCancelResponse)
def cancel_invoice(
    invoice_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        invoice = service.cancel_invoice(db, invoice_id)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if invoice is None:
        raise HTTPException(status_code=404, detail="Mensalidade não encontrada.")
    return invoice


@invoices_router.post(
    "/{invoice_id}/payments",
    response_model=PaymentOut,
    status_code=status.HTTP_201_CREATED,
)
def register_payment(
    invoice_id: int,
    data: PaymentCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        return service.register_payment(db, invoice_id, data)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except service.InsufficientPaymentError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@payments_router.get("", response_model=list[PaymentOut])
def read_payments(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
    start_date: date | None = None,
    end_date: date | None = None,
):
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="A data inicial deve ser anterior ou igual à data final.",
        )
    return service.list_payments(db, start_date=start_date, end_date=end_date)
