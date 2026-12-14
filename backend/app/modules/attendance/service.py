from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.modules.academic.models import Class
from app.modules.attendance.models import Attendance, Lesson
from app.modules.attendance.schemas import AttendanceInput, LessonCreate
from app.modules.auth.models import User
from app.modules.enrollments.models import Enrollment
from app.modules.students.models import Student


class InvalidAttendanceError(ValueError):
    pass


class DuplicateLessonError(ValueError):
    pass


def get_authorized_class(db: Session, class_id: int, current_user: User) -> Class:
    class_ = db.get(Class, class_id)
    if class_ is None:
        raise LookupError("Turma não encontrada.")
    if current_user.role == "TEACHER" and class_.teacher_id != current_user.id:
        raise PermissionError("Acesso restrito às turmas do professor.")
    return class_


def _validate_enrollments(
    db: Session, class_id: int, attendances: list[AttendanceInput]
) -> None:
    enrollment_ids = [item.enrollment_id for item in attendances]
    if not enrollment_ids:
        return
    valid_ids = set(
        db.scalars(
            select(Enrollment.id).where(
                Enrollment.id.in_(enrollment_ids),
                Enrollment.class_id == class_id,
                Enrollment.status == "ACTIVE",
            )
        ).all()
    )
    if valid_ids != set(enrollment_ids):
        raise InvalidAttendanceError(
            "Todas as matrículas devem estar ativas e pertencer à turma."
        )


def create_lesson(db: Session, class_id: int, data: LessonCreate) -> Lesson:
    try:
        _validate_enrollments(db, class_id, data.attendances)
        lesson = Lesson(
            class_id=class_id,
            lesson_date=data.lesson_date,
            topic=data.topic,
            attendances=[
                Attendance(**attendance.model_dump()) for attendance in data.attendances
            ],
        )
        db.add(lesson)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if (
            getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            == "uq_lessons_class_date"
        ):
            raise DuplicateLessonError(
                "Já existe uma aula registrada nesta data."
            ) from error
        raise
    except Exception:
        db.rollback()
        raise
    return get_lesson(db, lesson.id)


def list_lessons(db: Session, class_id: int) -> list[Lesson]:
    statement = (
        select(Lesson)
        .options(joinedload(Lesson.attendances))
        .where(Lesson.class_id == class_id)
        .order_by(Lesson.lesson_date, Lesson.id)
    )
    return list(db.scalars(statement).unique().all())


def get_lesson(db: Session, lesson_id: int) -> Lesson | None:
    statement = (
        select(Lesson)
        .options(joinedload(Lesson.attendances))
        .where(Lesson.id == lesson_id)
    )
    return db.scalars(statement).unique().one_or_none()


def update_lesson_attendances(
    db: Session, lesson: Lesson, attendances: list[AttendanceInput]
) -> Lesson:
    try:
        _validate_enrollments(db, lesson.class_id, attendances)
        db.query(Attendance).filter(Attendance.lesson_id == lesson.id).delete(
            synchronize_session=False
        )
        db.add_all(
            [
                Attendance(
                    lesson_id=lesson.id,
                    **attendance.model_dump(),
                )
                for attendance in attendances
            ]
        )
        db.commit()
        db.expire(lesson, ["attendances"])
    except Exception:
        db.rollback()
        raise
    refreshed = get_lesson(db, lesson.id)
    if refreshed is None:
        raise LookupError("Aula não encontrada.")
    return refreshed


def attendance_summary(db: Session, class_id: int) -> dict:
    total_lessons = (
        db.scalar(select(func.count(Lesson.id)).where(Lesson.class_id == class_id)) or 0
    )
    attendance_counts = (
        select(
            Attendance.enrollment_id.label("enrollment_id"),
            func.count(Attendance.id)
            .filter(Attendance.present.is_(True))
            .label("present_count"),
        )
        .join(Lesson, Lesson.id == Attendance.lesson_id)
        .where(Lesson.class_id == class_id)
        .group_by(Attendance.enrollment_id)
        .subquery()
    )
    rows = db.execute(
        select(
            Enrollment.id.label("enrollment_id"),
            Student.id.label("student_id"),
            Student.full_name.label("student_name"),
            func.coalesce(attendance_counts.c.present_count, 0).label("present_count"),
        )
        .join(Student, Enrollment.student_id == Student.id)
        .outerjoin(
            attendance_counts,
            attendance_counts.c.enrollment_id == Enrollment.id,
        )
        .where(
            Enrollment.class_id == class_id,
            Enrollment.status == "ACTIVE",
        )
        .group_by(
            Enrollment.id,
            Student.id,
            Student.full_name,
            attendance_counts.c.present_count,
        )
        .order_by(Student.full_name)
    )
    students = []
    for row in rows:
        present_count = int(row.present_count or 0)
        rate = (present_count / total_lessons * 100) if total_lessons else 0.0
        students.append(
            {
                "enrollment_id": row.enrollment_id,
                "student_id": row.student_id,
                "student_name": row.student_name,
                "present_count": present_count,
                "attendance_rate": round(rate, 1),
            }
        )
    return {
        "class_id": class_id,
        "total_lessons": total_lessons,
        "students": students,
    }
