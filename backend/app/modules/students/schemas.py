from datetime import date, datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


def validate_cpf(value: str | None) -> str | None:
    if value is not None and (len(value) != 11 or not value.isdigit()):
        raise ValueError("O CPF deve conter exatamente 11 dígitos.")
    return value


def is_minor(birth_date: date) -> bool:
    today = date.today()
    age = (
        today.year
        - birth_date.year
        - ((today.month, today.day) < (birth_date.month, birth_date.day))
    )
    return age < 18


def reject_null_fields(value, field_messages: dict[str, str]):
    if isinstance(value, dict):
        for field, message in field_messages.items():
            if field in value and value[field] is None:
                raise ValueError(message)
    return value


class GuardianCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=150)
    cpf: str = Field(min_length=11, max_length=11)
    email: EmailStr | None = Field(default=None, max_length=150)
    phone: str = Field(min_length=1, max_length=20)

    _cpf = field_validator("cpf")(validate_cpf)


class GuardianOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    cpf: str
    email: EmailStr | None
    phone: str
    created_at: datetime


class StudentCreate(BaseModel):
    guardian_id: int | None = None
    full_name: str = Field(min_length=1, max_length=150)
    cpf: str | None = Field(default=None, min_length=11, max_length=11)
    birth_date: date
    email: EmailStr | None = Field(default=None, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    is_active: bool = True

    _cpf = field_validator("cpf")(validate_cpf)

    @model_validator(mode="after")
    def require_guardian_for_minor(self):
        if is_minor(self.birth_date) and self.guardian_id is None:
            raise ValueError("Aluno menor de idade deve ter um responsável.")
        return self


class StudentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    guardian_id: int | None = None
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    cpf: str | None = Field(default=None, min_length=11, max_length=11)
    birth_date: date | None = None
    email: EmailStr | None = Field(default=None, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None

    _cpf = field_validator("cpf")(validate_cpf)

    @model_validator(mode="before")
    @classmethod
    def reject_null_required_values(cls, value):
        return reject_null_fields(
            value,
            {
                "full_name": "O nome completo não pode ser nulo.",
                "birth_date": "A data de nascimento não pode ser nula.",
                "is_active": "O estado ativo não pode ser nulo.",
            },
        )


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    guardian_id: int | None
    full_name: str
    cpf: str | None
    birth_date: date
    email: EmailStr | None
    phone: str | None
    is_active: bool
    created_at: datetime
