from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.students.models import Guardian, Student
from app.modules.students.schemas import (
    GuardianCreate,
    StudentCreate,
    StudentUpdate,
    is_minor,
)


def create_guardian(db: Session, data: GuardianCreate) -> Guardian | None:
    guardian = Guardian(**data.model_dump())
    db.add(guardian)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if (
            getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            == "uq_guardians_cpf"
        ):
            return None
        raise
    db.refresh(guardian)
    return guardian


def list_guardians(db: Session, search: str | None = None) -> list[Guardian]:
    statement = select(Guardian).order_by(Guardian.full_name)
    if search:
        term = f"%{search}%"
        statement = statement.where(
            or_(Guardian.full_name.ilike(term), Guardian.cpf.ilike(term))
        )
    return list(db.scalars(statement).all())


def create_student(db: Session, data: StudentCreate) -> Student:
    if data.guardian_id is not None and db.get(Guardian, data.guardian_id) is None:
        raise ValueError("Responsável não encontrado.")
    student = Student(**data.model_dump())
    db.add(student)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(student)
    return student


def list_students(
    db: Session,
    search: str | None = None,
    is_active: bool | None = None,
) -> list[Student]:
    statement = select(Student).order_by(Student.full_name)
    if search:
        term = f"%{search}%"
        statement = statement.where(
            or_(Student.full_name.ilike(term), Student.cpf.ilike(term))
        )
    if is_active is not None:
        statement = statement.where(Student.is_active.is_(is_active))
    return list(db.scalars(statement).all())


def get_student(db: Session, student_id: int) -> Student | None:
    return db.get(Student, student_id)


def update_student(db: Session, student_id: int, data: StudentUpdate) -> Student | None:
    student = db.get(Student, student_id)
    if student is None:
        return None
    changes = data.model_dump(exclude_unset=True)
    guardian_id = changes.get("guardian_id", student.guardian_id)
    birth_date = changes.get("birth_date", student.birth_date)
    if guardian_id is not None and db.get(Guardian, guardian_id) is None:
        raise ValueError("Responsável não encontrado.")
    if is_minor(birth_date) and guardian_id is None:
        raise ValueError("Aluno menor de idade deve ter um responsável.")
    for field, value in changes.items():
        setattr(student, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(student)
    return student
