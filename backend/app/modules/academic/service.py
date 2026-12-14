from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.modules.academic.models import Class, ClassSchedule, Course
from app.modules.academic.schemas import (
    ClassCreate,
    ClassScheduleCreate,
    ClassUpdate,
    CourseCreate,
    CourseUpdate,
)
from app.modules.auth.models import User
from app.modules.enrollments.models import Enrollment

LEVEL_LABELS = {
    "FUNDAMENTAL": "Fundamentos",
    "MEDIO": "Preparatórios",
    "OLIMPICO": "Olimpíadas",
    "SUPERIOR": "Ensino superior",
}
COURSE_GOALS = {
    "matematica-basica": "Reforçar a matemática no Fundamental I e II",
    "enem-e-vestibulares": "Preparar para PAS, ENEM e vestibulares",
    "calculo": "Fortalecer a matemática no Ensino Médio",
}
MODALITY_LABELS = {
    "PRESENCIAL": "Presencial",
    "ONLINE": "On-line ao vivo",
    "HIBRIDO": "Híbrido",
}
COURSE_IMAGE_ALTS = {
    "matematica-basica": "Caderno com um triângulo e o teorema de Pitágoras",
    "enem-e-vestibulares": "Equação do segundo grau resolvida em um quadro verde",
    "calculo": "Anotações de integrais e derivadas em um caderno de matemática",
}
WEEKDAYS = ("Segundas", "Terças", "Quartas", "Quintas", "Sextas", "Sábados", "Domingos")


def create_course(db: Session, data: CourseCreate) -> Course | None:
    course = Course(**data.model_dump())
    db.add(course)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if (
            getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            == "uq_courses_slug"
        ):
            return None
        raise
    db.refresh(course)
    return course


def list_courses(db: Session, *, active_only: bool = False) -> list[Course]:
    statement = select(Course).order_by(Course.name)
    if active_only:
        statement = statement.where(Course.is_active.is_(True))
    return list(db.scalars(statement).all())


def update_course(db: Session, course_id: int, data: CourseUpdate) -> Course | None:
    course = db.get(Course, course_id)
    if course is None:
        return None
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(course, key, value)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if (
            getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            == "uq_courses_slug"
        ):
            return None
        raise
    db.refresh(course)
    return course


def create_class(db: Session, data: ClassCreate) -> Class:
    course = db.get(Course, data.course_id)
    if course is None:
        raise ValueError("Curso não encontrado.")
    teacher = db.get(User, data.teacher_id)
    if teacher is None or teacher.role != "TEACHER" or not teacher.is_active:
        raise ValueError("A turma deve estar vinculada a um professor ativo.")
    class_ = Class(**data.model_dump())
    db.add(class_)
    db.commit()
    db.refresh(class_)
    return class_


def list_classes(
    db: Session,
    *,
    teacher_id: int | None = None,
) -> list[Class]:
    statement = (
        select(Class)
        .options(joinedload(Class.schedules))
        .order_by(Class.start_date.desc(), Class.id)
    )
    if teacher_id is not None:
        statement = statement.where(Class.teacher_id == teacher_id)
    return list(db.scalars(statement).unique().all())


def get_class(db: Session, class_id: int) -> Class | None:
    statement = (
        select(Class).options(joinedload(Class.schedules)).where(Class.id == class_id)
    )
    return db.scalars(statement).unique().one_or_none()


def update_class(db: Session, class_id: int, data: ClassUpdate) -> Class | None:
    class_ = db.get(Class, class_id)
    if class_ is None:
        return None
    changes = data.model_dump(exclude_unset=True)
    course_id = changes.get("course_id", class_.course_id)
    teacher_id = changes.get("teacher_id", class_.teacher_id)
    if db.get(Course, course_id) is None:
        raise ValueError("Curso não encontrado.")
    teacher = db.get(User, teacher_id)
    if teacher is None or teacher.role != "TEACHER" or not teacher.is_active:
        raise ValueError("A turma deve estar vinculada a um professor ativo.")
    if "max_students" in changes:
        active_count = db.scalar(
            select(func.count(Enrollment.id)).where(
                Enrollment.class_id == class_id, Enrollment.status == "ACTIVE"
            )
        )
        if active_count and changes["max_students"] < active_count:
            raise ValueError("A capacidade não pode ser inferior às matrículas ativas.")
    proposed_start = changes.get("start_date", class_.start_date)
    proposed_end = changes.get("end_date", class_.end_date)
    if proposed_end < proposed_start:
        raise ValueError("A data final deve ser igual ou posterior à data inicial.")
    for key, value in changes.items():
        setattr(class_, key, value)
    db.commit()
    db.refresh(class_)
    return class_


def create_schedule(
    db: Session, class_id: int, data: ClassScheduleCreate
) -> ClassSchedule:
    if db.get(Class, class_id) is None:
        raise LookupError("Turma não encontrada.")
    schedule = ClassSchedule(class_id=class_id, **data.model_dump())
    db.add(schedule)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if (
            getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            == "uq_class_schedules_slot"
        ):
            raise ValueError(
                "Já existe um horário neste dia e horário inicial."
            ) from error
        raise
    db.refresh(schedule)
    return schedule


def delete_schedule(db: Session, class_id: int, schedule_id: int) -> bool:
    schedule = db.scalar(
        select(ClassSchedule).where(
            ClassSchedule.id == schedule_id, ClassSchedule.class_id == class_id
        )
    )
    if schedule is None:
        return False
    db.delete(schedule)
    db.commit()
    return True


def format_schedule(schedule: ClassSchedule) -> str:
    start = (
        f"{schedule.start_time.hour}h"
        if schedule.start_time.minute == 0
        else f"{schedule.start_time.hour}h{schedule.start_time.minute:02d}"
    )
    end = (
        f"{schedule.end_time.hour}h"
        if schedule.end_time.minute == 0
        else f"{schedule.end_time.hour}h{schedule.end_time.minute:02d}"
    )
    return f"{WEEKDAYS[schedule.day_of_week]}, das {start} às {end}"


def list_public_courses(db: Session) -> list[dict]:
    courses = (
        db.scalars(
            select(Course)
            .options(joinedload(Course.classes).joinedload(Class.schedules))
            .where(Course.is_active.is_(True))
            .order_by(Course.name)
        )
        .unique()
        .all()
    )
    result = []
    for course in courses:
        groups = []
        for class_ in course.classes:
            if class_.status != "OPEN":
                continue
            active_count = (
                db.scalar(
                    select(func.count(Enrollment.id)).where(
                        Enrollment.class_id == class_.id, Enrollment.status == "ACTIVE"
                    )
                )
                or 0
            )
            available_spots = max(class_.max_students - active_count, 0)
            if available_spots == 0:
                continue
            schedules = sorted(
                class_.schedules, key=lambda item: (item.day_of_week, item.start_time)
            )
            groups.append(
                {
                    "id": str(class_.id),
                    "name": class_.name,
                    "schedule": "; ".join(format_schedule(item) for item in schedules),
                    "class_id": class_.id,
                    "available_spots": available_spots,
                    "schedules": schedules,
                }
            )
        result.append(
            {
                "id": course.slug,
                "name": course.name,
                "category": LEVEL_LABELS[course.level],
                "goal": COURSE_GOALS.get(
                    course.slug, course.description or course.name
                ),
                "description": course.description or "",
                "syllabus": course.syllabus,
                "modality": MODALITY_LABELS[course.modality],
                "imageAlt": COURSE_IMAGE_ALTS.get(course.slug, course.name),
                "groups": groups,
            }
        )
    return result
