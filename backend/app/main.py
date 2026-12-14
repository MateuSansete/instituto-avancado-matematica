from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_db
from app.modules.academic.router import (
    classes_router,
    courses_router,
    public_courses_router,
)
from app.modules.attendance.router import (
    attendance_summary_router,
    class_lessons_router,
    lessons_router,
)
from app.modules.auth.router import auth_router, users_router
from app.modules.dashboard.router import dashboard_router
from app.modules.enrollments.router import (
    enrollments_router,
    pre_enrollments_router,
    public_pre_enrollments_router,
)
from app.modules.finance.router import invoices_router, payments_router
from app.modules.students.router import guardians_router, students_router

app = FastAPI(title="Instituto Avançado de Matemática API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(guardians_router, prefix="/api/v1")
app.include_router(students_router, prefix="/api/v1")
app.include_router(courses_router, prefix="/api/v1")
app.include_router(classes_router, prefix="/api/v1")
app.include_router(public_courses_router, prefix="/api/v1")
app.include_router(pre_enrollments_router, prefix="/api/v1")
app.include_router(enrollments_router, prefix="/api/v1")
app.include_router(public_pre_enrollments_router, prefix="/api/v1")
app.include_router(invoices_router, prefix="/api/v1")
app.include_router(payments_router, prefix="/api/v1")
app.include_router(class_lessons_router, prefix="/api/v1")
app.include_router(lessons_router, prefix="/api/v1")
app.include_router(attendance_summary_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")


@app.get("/health")
def health(db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
