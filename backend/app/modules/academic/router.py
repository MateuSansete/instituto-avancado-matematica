from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import (
    get_db,
    require_admin,
    require_teacher_or_admin,
)
from app.modules.academic import service
from app.modules.academic.schemas import (
    ClassCreate,
    ClassOut,
    ClassScheduleCreate,
    ClassScheduleOut,
    ClassUpdate,
    CourseCreate,
    CourseOut,
    CourseUpdate,
    PublicCourseOut,
)
from app.modules.auth.models import User

courses_router = APIRouter(prefix="/courses", tags=["courses"])
classes_router = APIRouter(prefix="/classes", tags=["classes"])
public_courses_router = APIRouter(prefix="/public/courses", tags=["public"])


@public_courses_router.get("", response_model=list[PublicCourseOut])
def read_public_courses(db: Annotated[Session, Depends(get_db)]):
    return service.list_public_courses(db)


@courses_router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(
    data: CourseCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        course = service.create_course(db, data)
    except IntegrityError as error:
        raise HTTPException(
            status_code=409, detail="Não foi possível criar o curso."
        ) from error
    if course is None:
        raise HTTPException(status_code=409, detail="Já existe um curso com este slug.")
    return course


@courses_router.get("", response_model=list[CourseOut])
def read_courses(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_teacher_or_admin)],
):
    return service.list_courses(db)


@courses_router.patch("/{course_id}", response_model=CourseOut)
def patch_course(
    course_id: int,
    data: CourseUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        course = service.update_course(db, course_id, data)
    except IntegrityError as error:
        raise HTTPException(
            status_code=409, detail="Não foi possível atualizar o curso."
        ) from error
    if course is None:
        raise HTTPException(
            status_code=404, detail="Curso não encontrado ou slug já cadastrado."
        )
    return course


@classes_router.post("", response_model=ClassOut, status_code=status.HTTP_201_CREATED)
def create_class(
    data: ClassCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        return service.create_class(db, data)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except IntegrityError as error:
        raise HTTPException(
            status_code=422, detail="Curso ou professor inválido."
        ) from error


@classes_router.get("", response_model=list[ClassOut])
def read_classes(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_teacher_or_admin)],
):
    teacher_id = current_user.id if current_user.role == "TEACHER" else None
    return service.list_classes(db, teacher_id=teacher_id)


@classes_router.get("/{class_id}", response_model=ClassOut)
def read_class(
    class_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_teacher_or_admin)],
):
    class_ = service.get_class(db, class_id)
    if class_ is None or (
        current_user.role == "TEACHER" and class_.teacher_id != current_user.id
    ):
        raise HTTPException(status_code=404, detail="Turma não encontrada.")
    return class_


@classes_router.patch("/{class_id}", response_model=ClassOut)
def patch_class(
    class_id: int,
    data: ClassUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        class_ = service.update_class(db, class_id, data)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if class_ is None:
        raise HTTPException(status_code=404, detail="Turma não encontrada.")
    return class_


@classes_router.post(
    "/{class_id}/schedules",
    response_model=ClassScheduleOut,
    status_code=status.HTTP_201_CREATED,
)
def create_schedule(
    class_id: int,
    data: ClassScheduleCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        return service.create_schedule(db, class_id, data)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@classes_router.delete("/{class_id}/schedules/{schedule_id}", status_code=204)
def remove_schedule(
    class_id: int,
    schedule_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    if not service.delete_schedule(db, class_id, schedule_id):
        raise HTTPException(status_code=404, detail="Horário não encontrado.")
