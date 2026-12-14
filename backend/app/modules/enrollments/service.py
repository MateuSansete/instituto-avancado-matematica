from datetime import date

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.academic.models import Class, Course
from app.modules.enrollments.models import Enrollment, PreEnrollment
from app.modules.enrollments.schemas import (
    ConvertPreEnrollment,
    EnrollmentCreate,
    EnrollmentStatusUpdate,
    PreEnrollmentCreate,
    PreEnrollmentUpdate,
    PublicPreEnrollmentCreate,
)
from app.modules.students.models import Guardian, Student
from app.modules.students.schemas import is_minor


def _lock_class(db: Session, class_id: int) -> Class:
    class_ = db.scalar(select(Class).where(Class.id == class_id).with_for_update())
    if class_ is None:
        raise LookupError("Turma não encontrada.")
    if class_.status not in {"OPEN", "IN_PROGRESS"}:
        raise ValueError("A turma não está aberta para matrículas.")
    return class_


def _ensure_capacity(db: Session, class_: Class) -> None:
    active_count = (
        db.scalar(
            select(func.count(Enrollment.id)).where(
                Enrollment.class_id == class_.id, Enrollment.status == "ACTIVE"
            )
        )
        or 0
    )
    if active_count >= class_.max_students:
        raise ValueError("A turma não possui vagas disponíveis.")


def _ensure_not_enrolled(db: Session, student_id: int, class_id: int) -> None:
    existing = db.scalar(
        select(Enrollment.id).where(
            Enrollment.student_id == student_id, Enrollment.class_id == class_id
        )
    )
    if existing is not None:
        raise ValueError("O aluno já possui matrícula nesta turma.")


def create_pre_enrollment(db: Session, data: PreEnrollmentCreate) -> PreEnrollment:
    if db.get(Course, data.course_id) is None:
        raise LookupError("Curso não encontrado.")
    if data.class_id is not None:
        class_ = db.get(Class, data.class_id)
        if class_ is None or class_.course_id != data.course_id:
            raise ValueError("A turma não pertence ao curso selecionado.")
    pre_enrollment = PreEnrollment(**data.model_dump())
    db.add(pre_enrollment)
    db.commit()
    db.refresh(pre_enrollment)
    return pre_enrollment


def create_public_pre_enrollment(
    db: Session, data: PublicPreEnrollmentCreate
) -> PreEnrollment:
    course = db.scalar(
        select(Course).where(Course.slug == data.course_id, Course.is_active.is_(True))
    )
    if course is None:
        raise LookupError("Curso não encontrado.")
    class_id = None
    if data.class_id is not None:
        try:
            class_id = int(data.class_id)
        except ValueError as error:
            raise ValueError("A turma selecionada é inválida.") from error
        class_ = db.get(Class, class_id)
        if class_ is None or class_.course_id != course.id or class_.status != "OPEN":
            raise ValueError("A turma não está disponível para o curso selecionado.")
    return create_pre_enrollment(
        db,
        PreEnrollmentCreate(
            course_id=course.id,
            class_id=class_id,
            student_name=data.student_name,
            student_email=data.student_email,
            student_phone=data.student_phone,
            notes=data.notes,
        ),
    )


def list_pre_enrollments(
    db: Session,
    *,
    status: str | None = None,
    course_id: int | None = None,
) -> list[PreEnrollment]:
    statement = select(PreEnrollment).order_by(PreEnrollment.created_at.desc())
    if status is not None:
        statement = statement.where(PreEnrollment.status == status)
    if course_id is not None:
        statement = statement.where(PreEnrollment.course_id == course_id)
    return list(db.scalars(statement).all())


def update_pre_enrollment(
    db: Session, pre_enrollment_id: int, data: PreEnrollmentUpdate
) -> PreEnrollment | None:
    pre_enrollment = db.get(PreEnrollment, pre_enrollment_id)
    if pre_enrollment is None:
        return None
    if pre_enrollment.status == "CONVERTED" and data.status not in (None, "CONVERTED"):
        raise ValueError("Uma pré-matrícula convertida não pode ser reaberta.")
    changes = data.model_dump(exclude_unset=True)
    if "class_id" in changes and changes["class_id"] is not None:
        class_ = db.get(Class, changes["class_id"])
        if class_ is None or class_.course_id != pre_enrollment.course_id:
            raise ValueError("A turma não pertence ao curso da pré-matrícula.")
    for key, value in changes.items():
        setattr(pre_enrollment, key, value)
    db.commit()
    db.refresh(pre_enrollment)
    return pre_enrollment


def create_enrollment(db: Session, data: EnrollmentCreate) -> Enrollment:
    try:
        class_ = _lock_class(db, data.class_id)
        student = db.get(Student, data.student_id)
        if student is None or not student.is_active:
            raise LookupError("Aluno ativo não encontrado.")
        _ensure_not_enrolled(db, student.id, class_.id)
        _ensure_capacity(db, class_)
        enrollment = Enrollment(**data.model_dump())
        db.add(enrollment)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if (
            getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            == "uq_enrollments_student_class"
        ):
            raise ValueError("O aluno já possui matrícula nesta turma.") from error
        raise
    except Exception:
        db.rollback()
        raise
    db.refresh(enrollment)
    return enrollment


def list_enrollments(
    db: Session,
    *,
    class_id: int | None = None,
    student_id: int | None = None,
    status: str | None = None,
) -> list[Enrollment]:
    statement = select(Enrollment).order_by(Enrollment.created_at.desc())
    if class_id is not None:
        statement = statement.where(Enrollment.class_id == class_id)
    if student_id is not None:
        statement = statement.where(Enrollment.student_id == student_id)
    if status is not None:
        statement = statement.where(Enrollment.status == status)
    return list(db.scalars(statement).all())


def update_enrollment_status(
    db: Session, enrollment_id: int, data: EnrollmentStatusUpdate
) -> Enrollment | None:
    enrollment = db.get(Enrollment, enrollment_id)
    if enrollment is None:
        return None
    try:
        if data.status == "ACTIVE" and enrollment.status != "ACTIVE":
            class_ = _lock_class(db, enrollment.class_id)
            _ensure_capacity(db, class_)
        enrollment.status = data.status
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(enrollment)
    return enrollment


def convert_pre_enrollment(
    db: Session,
    pre_enrollment_id: int,
    data: ConvertPreEnrollment,
) -> Enrollment:
    try:
        pre_enrollment = db.scalar(
            select(PreEnrollment)
            .where(PreEnrollment.id == pre_enrollment_id)
            .with_for_update()
        )
        if pre_enrollment is None:
            raise LookupError("Pré-matrícula não encontrada.")
        if pre_enrollment.status in {"CONVERTED", "REJECTED"}:
            raise ValueError("Esta pré-matrícula não pode ser convertida.")

        class_ = _lock_class(db, data.class_id)
        if class_.course_id != pre_enrollment.course_id:
            raise ValueError("A turma não pertence ao curso da pré-matrícula.")
        course = db.get(Course, pre_enrollment.course_id)
        if course is None:
            raise LookupError("Curso não encontrado.")

        guardian: Guardian | None = None
        if data.guardian_id is not None:
            guardian = db.get(Guardian, data.guardian_id)
            if guardian is None:
                raise LookupError("Responsável não encontrado.")
        elif is_minor(data.student_birth_date):
            if not all((data.guardian_cpf, data.guardian_name, data.guardian_phone)):
                raise ValueError(
                    "Informe CPF, nome e telefone do responsável pelo menor."
                )
            guardian = db.scalar(
                select(Guardian).where(Guardian.cpf == data.guardian_cpf)
            )
            if guardian is None:
                guardian = Guardian(
                    cpf=data.guardian_cpf,
                    full_name=data.guardian_name,
                    phone=data.guardian_phone,
                    email=str(data.guardian_email) if data.guardian_email else None,
                )
                db.add(guardian)
                db.flush()

        student = None
        if data.student_cpf is not None:
            student = db.scalar(select(Student).where(Student.cpf == data.student_cpf))
        if student is None:
            student = Student(
                guardian_id=guardian.id if guardian else None,
                full_name=pre_enrollment.student_name,
                cpf=data.student_cpf,
                birth_date=data.student_birth_date,
                email=pre_enrollment.student_email,
                phone=pre_enrollment.student_phone,
            )
            db.add(student)
            db.flush()
        else:
            if student.birth_date != data.student_birth_date:
                raise ValueError(
                    "A data de nascimento não corresponde ao CPF informado."
                )
            if not student.is_active:
                raise ValueError("O aluno está inativo e não pode ser matriculado.")
            if (
                is_minor(student.birth_date)
                and student.guardian_id is None
                and guardian
            ):
                student.guardian_id = guardian.id
            elif is_minor(student.birth_date) and student.guardian_id is None:
                raise ValueError("O aluno menor de idade precisa de um responsável.")

        _ensure_not_enrolled(db, student.id, class_.id)
        _ensure_capacity(db, class_)
        enrollment = Enrollment(
            student_id=student.id,
            class_id=class_.id,
            pre_enrollment_id=pre_enrollment.id,
            enrollment_date=date.today(),
            monthly_fee=(
                data.monthly_fee
                if data.monthly_fee is not None
                else course.default_monthly_fee
            ),
            due_day=data.due_day,
        )
        db.add(enrollment)
        pre_enrollment.class_id = class_.id
        pre_enrollment.status = "CONVERTED"
        db.commit()
    except IntegrityError as error:
        db.rollback()
        constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
        if constraint in {
            "uq_enrollments_student_class",
            "uq_enrollments_pre_enrollment_id",
            "uq_students_cpf",
            "uq_guardians_cpf",
        }:
            raise ValueError(
                "Já existe uma matrícula ou cadastro com estes dados."
            ) from error
        raise
    except Exception:
        db.rollback()
        raise
    db.refresh(enrollment)
    return enrollment
