from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.academic.models import Class, Course
from app.modules.attendance.models import Attendance, Lesson
from app.modules.enrollments.models import Enrollment, PreEnrollment
from app.modules.finance.models import Invoice, Payment
from app.modules.students.models import Student


def _month_bounds(today: date) -> tuple[date, date, str]:
    start = today.replace(day=1)
    if start.month == 12:
        next_month = date(start.year + 1, 1, 1)
    else:
        next_month = date(start.year, start.month + 1, 1)
    return start, next_month, start.strftime("%Y-%m")


def get_summary(db: Session) -> dict:
    today = date.today()
    month_start, next_month, reference_month = _month_bounds(today)

    active_students_count = (
        db.scalar(select(func.count(Student.id)).where(Student.is_active.is_(True)))
        or 0
    )
    active_enrollments_count = (
        db.scalar(
            select(func.count(Enrollment.id)).where(Enrollment.status == "ACTIVE")
        )
        or 0
    )

    occupancy_rows = db.execute(
        select(
            Class.id.label("class_id"),
            Class.name.label("class_name"),
            Course.name.label("course_name"),
            Class.max_students.label("max_students"),
            func.count(Enrollment.id)
            .filter(Enrollment.status == "ACTIVE")
            .label("enrolled_count"),
        )
        .join(Course, Course.id == Class.course_id)
        .outerjoin(Enrollment, Enrollment.class_id == Class.id)
        .group_by(Class.id, Class.name, Course.name, Class.max_students)
        .order_by(Class.start_date, Class.id)
    )
    classes_occupancy = []
    for row in occupancy_rows:
        enrolled_count = int(row.enrolled_count or 0)
        classes_occupancy.append(
            {
                "class_id": row.class_id,
                "class_name": row.class_name,
                "course_name": row.course_name,
                "enrolled_count": enrolled_count,
                "max_students": row.max_students,
                "occupancy_rate": round(enrolled_count / row.max_students * 100, 1),
            }
        )

    pending_pre_enrollments = (
        db.scalar(
            select(func.count(PreEnrollment.id)).where(
                PreEnrollment.status == "PENDING"
            )
        )
        or 0
    )
    monthly_conversions = (
        db.scalar(
            select(func.count(Enrollment.id)).where(
                Enrollment.pre_enrollment_id.is_not(None),
                Enrollment.created_at >= month_start,
                Enrollment.created_at < next_month,
            )
        )
        or 0
    )
    expected_monthly_revenue = db.scalar(
        select(func.coalesce(func.sum(Invoice.amount - Invoice.discount), 0)).where(
            Invoice.reference_month == reference_month,
            Invoice.status != "CANCELLED",
        )
    ) or Decimal("0.00")
    collected_monthly_revenue = db.scalar(
        select(func.coalesce(func.sum(Payment.paid_amount), 0)).where(
            Payment.payment_date >= month_start,
            Payment.payment_date < next_month,
        )
    ) or Decimal("0.00")

    overdue_invoices_count = (
        db.scalar(
            select(func.count(Invoice.id)).where(
                Invoice.status == "PENDING", Invoice.due_date < today
            )
        )
        or 0
    )
    overdue_total_amount = db.scalar(
        select(func.coalesce(func.sum(Invoice.amount - Invoice.discount), 0)).where(
            Invoice.status == "PENDING", Invoice.due_date < today
        )
    ) or Decimal("0.00")

    lesson_counts = (
        select(
            Lesson.class_id.label("class_id"),
            func.count(Lesson.id).label("total_lessons"),
        )
        .group_by(Lesson.class_id)
        .subquery()
    )
    attendance_counts = (
        select(
            Lesson.class_id.label("class_id"),
            Attendance.enrollment_id.label("enrollment_id"),
            func.count(Attendance.id)
            .filter(Attendance.present.is_(True))
            .label("present_count"),
        )
        .join(Attendance, Attendance.lesson_id == Lesson.id)
        .group_by(Lesson.class_id, Attendance.enrollment_id)
        .subquery()
    )
    low_attendance_rows = db.execute(
        select(
            Class.id.label("class_id"),
            Class.name.label("class_name"),
            Enrollment.id.label("enrollment_id"),
            Student.id.label("student_id"),
            Student.full_name.label("student_name"),
            func.coalesce(attendance_counts.c.present_count, 0).label("present_count"),
            lesson_counts.c.total_lessons.label("total_lessons"),
        )
        .join(lesson_counts, lesson_counts.c.class_id == Class.id)
        .join(Enrollment, Enrollment.class_id == Class.id)
        .join(Student, Student.id == Enrollment.student_id)
        .outerjoin(
            attendance_counts,
            (attendance_counts.c.class_id == Class.id)
            & (attendance_counts.c.enrollment_id == Enrollment.id),
        )
        .where(
            Enrollment.status == "ACTIVE",
            lesson_counts.c.total_lessons >= 3,
            func.coalesce(attendance_counts.c.present_count, 0) * 100.0
            < lesson_counts.c.total_lessons * 75.0,
        )
        .order_by(Class.id, Student.full_name)
    )
    low_attendance_students = [
        {
            "class_id": row.class_id,
            "class_name": row.class_name,
            "enrollment_id": row.enrollment_id,
            "student_id": row.student_id,
            "student_name": row.student_name,
            "present_count": int(row.present_count),
            "total_lessons": int(row.total_lessons),
            "attendance_rate": round(
                int(row.present_count) / int(row.total_lessons) * 100, 1
            ),
        }
        for row in low_attendance_rows
    ]

    return {
        "active_students_count": int(active_students_count),
        "active_enrollments_count": int(active_enrollments_count),
        "classes_occupancy": classes_occupancy,
        "pending_pre_enrollments": int(pending_pre_enrollments),
        "monthly_conversions": int(monthly_conversions),
        "expected_monthly_revenue": expected_monthly_revenue,
        "collected_monthly_revenue": collected_monthly_revenue,
        "overdue_invoices_count": int(overdue_invoices_count),
        "overdue_total_amount": overdue_total_amount,
        "low_attendance_students": low_attendance_students,
    }
