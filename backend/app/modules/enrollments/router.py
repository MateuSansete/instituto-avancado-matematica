from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_admin
from app.modules.auth.models import User
from app.modules.enrollments import service
from app.modules.enrollments.schemas import (
    ConvertPreEnrollment,
    EnrollmentCreate,
    EnrollmentOut,
    EnrollmentStatus,
    EnrollmentStatusUpdate,
    PreEnrollmentCreate,
    PreEnrollmentOut,
    PreEnrollmentStatus,
    PreEnrollmentUpdate,
    PublicPreEnrollmentCreate,
)

pre_enrollments_router = APIRouter(prefix="/pre-enrollments", tags=["pre-enrollments"])
enrollments_router = APIRouter(prefix="/enrollments", tags=["enrollments"])
public_pre_enrollments_router = APIRouter(
    prefix="/public/pre-enrollments", tags=["public"]
)


@public_pre_enrollments_router.post(
    "", response_model=PreEnrollmentOut, status_code=status.HTTP_201_CREATED
)
def create_public_pre_enrollment(
    data: PublicPreEnrollmentCreate,
    db: Annotated[Session, Depends(get_db)],
):
    try:
        return service.create_public_pre_enrollment(db, data)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@pre_enrollments_router.post(
    "", response_model=PreEnrollmentOut, status_code=status.HTTP_201_CREATED
)
def create_pre_enrollment(
    data: PreEnrollmentCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        return service.create_pre_enrollment(db, data)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@pre_enrollments_router.get("", response_model=list[PreEnrollmentOut])
def read_pre_enrollments(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
    status_filter: Annotated[PreEnrollmentStatus | None, Query(alias="status")] = None,
    course_id: Annotated[int | None, Query()] = None,
):
    return service.list_pre_enrollments(db, status=status_filter, course_id=course_id)


@pre_enrollments_router.patch("/{pre_enrollment_id}", response_model=PreEnrollmentOut)
def patch_pre_enrollment(
    pre_enrollment_id: int,
    data: PreEnrollmentUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        pre_enrollment = service.update_pre_enrollment(db, pre_enrollment_id, data)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if pre_enrollment is None:
        raise HTTPException(status_code=404, detail="Pré-matrícula não encontrada.")
    return pre_enrollment


@pre_enrollments_router.post(
    "/{pre_enrollment_id}/convert",
    response_model=EnrollmentOut,
    status_code=status.HTTP_201_CREATED,
)
def convert_pre_enrollment(
    pre_enrollment_id: int,
    data: ConvertPreEnrollment,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        return service.convert_pre_enrollment(db, pre_enrollment_id, data)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@enrollments_router.post(
    "", response_model=EnrollmentOut, status_code=status.HTTP_201_CREATED
)
def create_enrollment(
    data: EnrollmentCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        return service.create_enrollment(db, data)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except IntegrityError as error:
        raise HTTPException(
            status_code=409, detail="Não foi possível registrar a matrícula."
        ) from error


@enrollments_router.get("", response_model=list[EnrollmentOut])
def read_enrollments(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
    class_id: Annotated[int | None, Query()] = None,
    student_id: Annotated[int | None, Query()] = None,
    status_filter: Annotated[EnrollmentStatus | None, Query(alias="status")] = None,
):
    return service.list_enrollments(
        db, class_id=class_id, student_id=student_id, status=status_filter
    )


@enrollments_router.patch("/{enrollment_id}/status", response_model=EnrollmentOut)
def patch_enrollment_status(
    enrollment_id: int,
    data: EnrollmentStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        enrollment = service.update_enrollment_status(db, enrollment_id, data)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except LookupError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if enrollment is None:
        raise HTTPException(status_code=404, detail="Matrícula não encontrada.")
    return enrollment
