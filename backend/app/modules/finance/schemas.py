from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

InvoiceStatus = Literal["PENDING", "PAID", "CANCELLED"]
EffectiveInvoiceStatus = Literal["PENDING", "PAID", "CANCELLED", "OVERDUE"]
PaymentMethod = Literal["PIX", "CREDIT_CARD", "DEBIT_CARD", "CASH", "TRANSFER"]


class InvoiceGenerateRequest(BaseModel):
    reference_month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    enrollment_id: int | None = None


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    enrollment_id: int
    reference_month: str
    due_date: date
    amount: Decimal
    discount: Decimal
    status: InvoiceStatus
    created_at: datetime

    @computed_field
    @property
    def effective_status(self) -> EffectiveInvoiceStatus:
        if self.status == "PENDING" and self.due_date < date.today():
            return "OVERDUE"
        return self.status


class InvoiceGenerationResponse(BaseModel):
    created_count: int
    skipped_count: int
    invoices: list[InvoiceOut]


class PaymentCreate(BaseModel):
    paid_amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    payment_date: date | None = None
    payment_method: PaymentMethod
    notes: str | None = None


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_id: int
    paid_amount: Decimal
    payment_date: date
    payment_method: PaymentMethod
    notes: str | None
    created_at: datetime


class InvoiceCancelResponse(BaseModel):
    id: int
    status: InvoiceStatus
