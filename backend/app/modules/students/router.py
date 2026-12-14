from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_admin
from app.modules.auth.models import User
from app.modules.students import service
from app.modules.students.schemas import (
    GuardianCreate,
    GuardianOut,
    StudentCreate,
    StudentOut,
    StudentUpdate,
)

guardians_router = APIRouter(prefix="/guardians", tags=["guardians"])
students_router = APIRouter(prefix="/students", tags=["students"])


@guardians_router.post(
    "", response_model=GuardianOut, status_code=status.HTTP_201_CREATED
)
def create_guardian(
    data: GuardianCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    guardian = service.create_guardian(db, data)
    if guardian is None:
        raise HTTPException(
            status_code=409, detail="Já existe um responsável com este CPF."
        )
    return guardian


@guardians_router.get("", response_model=list[GuardianOut])
def read_guardians(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
    search: str | None = Query(default=None, max_length=150),
):
    return service.list_guardians(db, search)


@students_router.post(
    "", response_model=StudentOut, status_code=status.HTTP_201_CREATED
)
def create_student(
    data: StudentCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        return service.create_student(db, data)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except IntegrityError as error:
        if (
            getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            == "uq_students_cpf"
        ):
            raise HTTPException(
                status_code=409, detail="Já existe um aluno com este CPF."
            ) from error
        raise


@students_router.get("", response_model=list[StudentOut])
def read_students(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
    search: str | None = Query(default=None, max_length=150),
    is_active: bool | None = Query(default=None),
):
    return service.list_students(db, search, is_active)


@students_router.get("/{student_id}", response_model=StudentOut)
def read_student(
    student_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    student = service.get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Aluno não encontrado.")
    return student


@students_router.patch("/{student_id}", response_model=StudentOut)
def patch_student(
    student_id: int,
    data: StudentUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
):
    try:
        student = service.update_student(db, student_id, data)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except IntegrityError as error:
        if (
            getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            == "uq_students_cpf"
        ):
            raise HTTPException(
                status_code=409, detail="Já existe um aluno com este CPF."
            ) from error
        raise
    if student is None:
        raise HTTPException(status_code=404, detail="Aluno não encontrado.")
    return student
