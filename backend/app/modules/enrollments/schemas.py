from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)

from app.modules.students.schemas import validate_cpf

PreEnrollmentStatus = Literal["PENDING", "CONTACTED", "CONVERTED", "REJECTED"]
PreEnrollmentEditableStatus = Literal["PENDING", "CONTACTED", "REJECTED"]
EnrollmentStatus = Literal["ACTIVE", "LOCKED", "CANCELLED", "COMPLETED"]


class PublicPreEnrollmentCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    student_name: str = Field(
        min_length=1,
        max_length=150,
        validation_alias=AliasChoices("student_name", "studentName", "fullName"),
    )
    student_phone: str = Field(
        min_length=1,
        max_length=20,
        validation_alias=AliasChoices("student_phone", "studentPhone", "phone"),
    )
    student_email: EmailStr | None = Field(
        default=None,
        max_length=150,
        validation_alias=AliasChoices("student_email", "studentEmail", "email"),
    )
    course_id: str = Field(
        min_length=1,
        validation_alias=AliasChoices("course_id", "courseId"),
    )
    class_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("class_id", "classId", "groupId"),
    )
    notes: str | None = None


class PreEnrollmentCreate(BaseModel):
    course_id: int
    class_id: int | None = None
    student_name: str = Field(min_length=1, max_length=150)
    student_birth_date: date | None = None
    student_email: EmailStr | None = Field(default=None, max_length=150)
    student_phone: str = Field(min_length=1, max_length=20)
    guardian_name: str | None = Field(default=None, max_length=150)
    guardian_phone: str | None = Field(default=None, max_length=20)
    preferred_shift: str | None = Field(default=None, max_length=20)
    notes: str | None = None


class PreEnrollmentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: PreEnrollmentEditableStatus | None = None
    class_id: int | None = None
    notes: str | None = None

    @field_validator("status")
    @classmethod
    def reject_null_status(
        cls, value: PreEnrollmentEditableStatus | None
    ) -> PreEnrollmentEditableStatus:
        if value is None:
            raise ValueError("O status não pode ser nulo.")
        return value


class PreEnrollmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    class_id: int | None
    student_name: str
    student_birth_date: date | None
    student_email: EmailStr | None
    student_phone: str
    guardian_name: str | None
    guardian_phone: str | None
    preferred_shift: str | None
    status: PreEnrollmentStatus
    notes: str | None
    created_at: datetime


class ConvertPreEnrollment(BaseModel):
    class_id: int
    student_birth_date: date
    student_cpf: str | None = Field(default=None, min_length=11, max_length=11)
    guardian_id: int | None = None
    guardian_cpf: str | None = Field(default=None, min_length=11, max_length=11)
    guardian_name: str | None = Field(default=None, max_length=150)
    guardian_phone: str | None = Field(default=None, max_length=20)
    guardian_email: EmailStr | None = Field(default=None, max_length=150)
    monthly_fee: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    due_day: int = Field(default=10, ge=1, le=28)

    _student_cpf = field_validator("student_cpf")(validate_cpf)
    _guardian_cpf = field_validator("guardian_cpf")(validate_cpf)

    @field_validator("guardian_name", "guardian_phone")
    @classmethod
    def reject_empty_guardian_details(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Os dados do responsável não podem estar vazios.")
        return value

    @field_validator("student_birth_date")
    @classmethod
    def birth_date_must_be_past(cls, value: date) -> date:
        if value >= date.today():
            raise ValueError("A data de nascimento deve ser anterior à data atual.")
        return value


class EnrollmentCreate(BaseModel):
    student_id: int
    class_id: int
    monthly_fee: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    due_day: int = Field(default=10, ge=1, le=28)
    status: EnrollmentStatus = "ACTIVE"


class EnrollmentStatusUpdate(BaseModel):
    status: EnrollmentStatus


class EnrollmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    class_id: int
    pre_enrollment_id: int | None
    enrollment_date: date
    monthly_fee: Decimal
    due_day: int
    status: EnrollmentStatus
    created_at: datetime
