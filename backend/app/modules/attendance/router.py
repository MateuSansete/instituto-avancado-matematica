from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_teacher_or_admin
from app.modules.attendance import service
from app.modules.attendance.schemas import (
    AttendanceSummaryOut,
    LessonAttendanceUpdate,
    LessonCreate,
    LessonOut,
)
from app.modules.auth.models import User

class_lessons_router = APIRouter(
    prefix="/classes/{class_id}/lessons", tags=["attendance"]
)
lessons_router = APIRouter(prefix="/lessons", tags=["attendance"])
attendance_summary_router = APIRouter(
    prefix="/classes/{class_id}/attendance-summary", tags=["attendance"]
)


@class_lessons_router.post(
    "", response_model=LessonOut, status_code=status.HTTP_201_CREATED
)
def create_lesson(
    class_id: int,
    data: LessonCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_teacher_or_admin)],
):
    try:
        service.get_authorized_class(db, class_id, current_user)
        return service.create_lesson(db, class_id, data)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except service.InvalidAttendanceError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except service.DuplicateLessonError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@class_lessons_router.get("", response_model=list[LessonOut])
def read_class_lessons(
    class_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_teacher_or_admin)],
):
    try:
        service.get_authorized_class(db, class_id, current_user)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    return service.list_lessons(db, class_id)


@lessons_router.get("/{lesson_id}", response_model=LessonOut)
def read_lesson(
    lesson_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_teacher_or_admin)],
):
    lesson = service.get_lesson(db, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Aula não encontrada.")
    try:
        service.get_authorized_class(db, lesson.class_id, current_user)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    return lesson


@lessons_router.put("/{lesson_id}/attendances", response_model=LessonOut)
def replace_lesson_attendances(
    lesson_id: int,
    data: LessonAttendanceUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_teacher_or_admin)],
):
    lesson = service.get_lesson(db, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Aula não encontrada.")
    try:
        service.get_authorized_class(db, lesson.class_id, current_user)
        return service.update_lesson_attendances(db, lesson, data.attendances)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except service.InvalidAttendanceError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@attendance_summary_router.get("", response_model=AttendanceSummaryOut)
def read_attendance_summary(
    class_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_teacher_or_admin)],
):
    try:
        service.get_authorized_class(db, class_id, current_user)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    return service.attendance_summary(db, class_id)
