from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AttendanceInput(BaseModel):
    enrollment_id: int
    present: bool = True
    justification: str | None = Field(default=None, max_length=255)


class LessonCreate(BaseModel):
    lesson_date: date
    topic: str = Field(min_length=1, max_length=200)
    attendances: list[AttendanceInput] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_unique_enrollments(self):
        ids = [attendance.enrollment_id for attendance in self.attendances]
        if len(ids) != len(set(ids)):
            raise ValueError("A chamada contém uma matrícula duplicada.")
        return self


class LessonAttendanceUpdate(BaseModel):
    attendances: list[AttendanceInput]

    @model_validator(mode="after")
    def require_unique_enrollments(self):
        ids = [attendance.enrollment_id for attendance in self.attendances]
        if len(ids) != len(set(ids)):
            raise ValueError("A chamada contém uma matrícula duplicada.")
        return self


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lesson_id: int
    enrollment_id: int
    present: bool
    justification: str | None


class LessonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    class_id: int
    lesson_date: date
    topic: str
    created_at: datetime
    attendances: list[AttendanceOut]


class AttendanceSummaryStudent(BaseModel):
    enrollment_id: int
    student_id: int
    student_name: str
    present_count: int
    attendance_rate: float


class AttendanceSummaryOut(BaseModel):
    class_id: int
    total_lessons: int
    students: list[AttendanceSummaryStudent]
