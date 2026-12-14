from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

CourseLevel = Literal["FUNDAMENTAL", "MEDIO", "OLIMPICO", "SUPERIOR"]
CourseModality = Literal["PRESENCIAL", "ONLINE", "HIBRIDO"]
ClassStatus = Literal["OPEN", "IN_PROGRESS", "FINISHED", "CANCELLED"]


def reject_null_fields(value, field_messages: dict[str, str]):
    if isinstance(value, dict):
        for field, message in field_messages.items():
            if field in value and value[field] is None:
                raise ValueError(message)
    return value


class CourseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=140)
    description: str | None = None
    level: CourseLevel
    modality: CourseModality
    syllabus: list[str] = Field(default_factory=list)
    default_monthly_fee: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    duration_months: int = Field(gt=0)
    is_active: bool = True


class CourseUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    slug: str | None = Field(default=None, min_length=1, max_length=140)
    description: str | None = None
    level: CourseLevel | None = None
    modality: CourseModality | None = None
    syllabus: list[str] | None = None
    default_monthly_fee: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    duration_months: int | None = Field(default=None, gt=0)
    is_active: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_null_required_values(cls, value):
        return reject_null_fields(
            value,
            {
                "name": "O nome do curso não pode ser nulo.",
                "slug": "O slug do curso não pode ser nulo.",
                "level": "O nível do curso não pode ser nulo.",
                "modality": "A modalidade não pode ser nula.",
                "syllabus": "A ementa não pode ser nula.",
                "default_monthly_fee": "A mensalidade não pode ser nula.",
                "duration_months": "A duração não pode ser nula.",
                "is_active": "O estado ativo não pode ser nulo.",
            },
        )


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None
    level: CourseLevel
    modality: CourseModality
    syllabus: list[str]
    default_monthly_fee: Decimal
    duration_months: int
    is_active: bool
    created_at: datetime


class ClassCreate(BaseModel):
    course_id: int
    teacher_id: int
    name: str = Field(min_length=1, max_length=100)
    academic_term: str = Field(min_length=1, max_length=20)
    max_students: int = Field(gt=0)
    start_date: date
    end_date: date
    status: ClassStatus = "OPEN"

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("A data final deve ser igual ou posterior à data inicial.")
        return self


class ClassUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    course_id: int | None = None
    teacher_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=100)
    academic_term: str | None = Field(default=None, min_length=1, max_length=20)
    max_students: int | None = Field(default=None, gt=0)
    start_date: date | None = None
    end_date: date | None = None
    status: ClassStatus | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_null_required_values(cls, value):
        return reject_null_fields(
            value,
            {
                "course_id": "O curso não pode ser nulo.",
                "teacher_id": "O professor não pode ser nulo.",
                "name": "O nome da turma não pode ser nulo.",
                "academic_term": "O período letivo não pode ser nulo.",
                "max_students": "A capacidade não pode ser nula.",
                "start_date": "A data inicial não pode ser nula.",
                "end_date": "A data final não pode ser nula.",
                "status": "O status não pode ser nulo.",
            },
        )

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("A data final deve ser igual ou posterior à data inicial.")
        return self


class ClassScheduleCreate(BaseModel):
    day_of_week: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    room: str | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def validate_times(self):
        if self.end_time <= self.start_time:
            raise ValueError("O horário final deve ser posterior ao horário inicial.")
        return self


class ClassScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    class_id: int
    day_of_week: int
    start_time: time
    end_time: time
    room: str | None


class ClassOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    teacher_id: int
    name: str
    academic_term: str
    max_students: int
    start_date: date
    end_date: date
    status: ClassStatus
    created_at: datetime
    schedules: list[ClassScheduleOut]


class PublicClassGroup(BaseModel):
    id: str
    name: str
    schedule: str
    class_id: int
    available_spots: int
    schedules: list[ClassScheduleOut]


class PublicCourseOut(BaseModel):
    id: str
    name: str
    category: str
    goal: str
    description: str
    syllabus: list[str]
    modality: str
    imageAlt: str
    groups: list[PublicClassGroup]
