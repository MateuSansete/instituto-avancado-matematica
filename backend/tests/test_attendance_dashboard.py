from datetime import date, timedelta
from decimal import Decimal

from app.core.security import create_access_token
from app.modules.academic.models import Class, Course
from app.modules.attendance.models import Attendance, Lesson
from app.modules.auth.models import User
from app.modules.enrollments.models import Enrollment, PreEnrollment
from app.modules.finance.models import Invoice, Payment
from app.modules.students.models import Student


def add_user(db_session, email: str, role: str) -> User:
    user = User(
        full_name=email,
        email=email,
        password_hash="not-used",
        role=role,
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


def auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(user.id, user.role)
    return {"Authorization": f"Bearer {token}"}


def add_class_with_students(db_session, teacher: User, max_students: int = 4):
    course = Course(
        name="Attendance course",
        slug="attendance-course",
        level="MEDIO",
        modality="ONLINE",
        syllabus=[],
        default_monthly_fee=Decimal("100.00"),
        duration_months=6,
    )
    db_session.add(course)
    db_session.flush()
    today = date.today()
    class_ = Class(
        course_id=course.id,
        teacher_id=teacher.id,
        name="Attendance class",
        academic_term=str(today.year),
        max_students=max_students,
        start_date=today,
        end_date=today + timedelta(days=120),
        status="OPEN",
    )
    db_session.add(class_)
    db_session.flush()
    students = [
        Student(
            full_name="Student One",
            cpf="22222222221",
            birth_date=date(2000, 1, 1),
            is_active=True,
        ),
        Student(
            full_name="Student Two",
            cpf="22222222222",
            birth_date=date(2001, 1, 1),
            is_active=True,
        ),
    ]
    db_session.add_all(students)
    db_session.flush()
    enrollments = [
        Enrollment(
            student_id=student.id,
            class_id=class_.id,
            monthly_fee=Decimal("100.00"),
            due_day=10,
            status="ACTIVE",
        )
        for student in students
    ]
    db_session.add_all(enrollments)
    db_session.flush()
    return course, class_, students, enrollments


def test_lesson_and_attendance_are_atomic_and_scoped_to_teacher(client, db_session):
    teacher = add_user(db_session, "teacher@example.com", "TEACHER")
    other_teacher = add_user(db_session, "other@example.com", "TEACHER")
    _, class_, _, enrollments = add_class_with_students(db_session, teacher)
    db_session.commit()
    payload = {
        "lesson_date": date.today().isoformat(),
        "topic": "Equações",
        "attendances": [
            {"enrollment_id": enrollments[0].id, "present": True},
            {
                "enrollment_id": enrollments[1].id,
                "present": False,
                "justification": "Atestado.",
            },
        ],
    }
    endpoint = f"/api/v1/classes/{class_.id}/lessons"

    created = client.post(
        endpoint,
        headers=auth_headers(teacher),
        json=payload,
    )
    updated = client.put(
        f"/api/v1/lessons/{created.json()['id']}/attendances",
        headers=auth_headers(teacher),
        json={
            "attendances": [
                {
                    "enrollment_id": enrollments[0].id,
                    "present": False,
                    "justification": "Falta justificada.",
                }
            ]
        },
    )
    duplicate = client.post(
        endpoint,
        headers=auth_headers(teacher),
        json=payload,
    )
    forbidden = client.post(
        endpoint,
        headers=auth_headers(other_teacher),
        json=payload,
    )

    assert created.status_code == 201
    assert len(created.json()["attendances"]) == 2
    assert updated.status_code == 200
    assert len(updated.json()["attendances"]) == 1
    assert updated.json()["attendances"][0]["present"] is False
    assert duplicate.status_code == 409
    assert forbidden.status_code == 403
    assert db_session.query(Lesson).filter_by(class_id=class_.id).count() == 1
    assert db_session.query(Attendance).count() == 1


def test_dashboard_metrics_and_low_attendance_alerts(client, db_session):
    admin = add_user(db_session, "admin@example.com", "ADMIN")
    teacher = add_user(db_session, "teacher@example.com", "TEACHER")
    course, class_, students, enrollments = add_class_with_students(db_session, teacher)
    today = date.today()
    for offset in (3, 2, 1):
        lesson = Lesson(
            class_id=class_.id,
            lesson_date=today - timedelta(days=offset),
            topic="Frações",
        )
        db_session.add(lesson)
        db_session.flush()
        db_session.add_all(
            [
                Attendance(
                    lesson_id=lesson.id,
                    enrollment_id=enrollments[0].id,
                    present=True,
                ),
                Attendance(
                    lesson_id=lesson.id,
                    enrollment_id=enrollments[1].id,
                    present=offset == 3,
                ),
            ]
        )
    current_month = today.strftime("%Y-%m")
    previous_month = today.replace(day=1) - timedelta(days=1)
    db_session.add_all(
        [
            Invoice(
                enrollment_id=enrollments[0].id,
                reference_month=current_month,
                due_date=today + timedelta(days=10),
                amount=Decimal("100.00"),
                discount=Decimal("10.00"),
                status="PENDING",
            ),
            Invoice(
                enrollment_id=enrollments[1].id,
                reference_month=current_month,
                due_date=today + timedelta(days=10),
                amount=Decimal("100.00"),
                discount=Decimal("20.00"),
                status="PAID",
            ),
            Invoice(
                enrollment_id=enrollments[0].id,
                reference_month=previous_month.strftime("%Y-%m"),
                due_date=previous_month.replace(day=10),
                amount=Decimal("50.00"),
                discount=Decimal("5.00"),
                status="PENDING",
            ),
            PreEnrollment(
                course_id=course.id,
                student_name="Pending prospect",
                student_phone="11999999999",
                status="PENDING",
            ),
            PreEnrollment(
                course_id=course.id,
                student_name="Converted prospect",
                student_phone="11999999998",
                status="CONVERTED",
            ),
        ]
    )
    db_session.flush()
    converted_pre_enrollment = (
        db_session.query(PreEnrollment).filter_by(status="CONVERTED").one()
    )
    converted_class = Class(
        course_id=course.id,
        teacher_id=teacher.id,
        name="Conversion class",
        academic_term=str(today.year),
        max_students=4,
        start_date=today,
        end_date=today + timedelta(days=120),
        status="OPEN",
    )
    db_session.add(converted_class)
    db_session.flush()
    db_session.add(
        Enrollment(
            student_id=students[0].id,
            class_id=converted_class.id,
            pre_enrollment_id=converted_pre_enrollment.id,
            monthly_fee=Decimal("100.00"),
            due_day=10,
            status="ACTIVE",
        )
    )
    paid_invoice = db_session.query(Invoice).filter_by(status="PAID").one()
    db_session.add(
        Payment(
            invoice_id=paid_invoice.id,
            paid_amount=Decimal("80.00"),
            payment_date=today,
            payment_method="PIX",
        )
    )
    db_session.commit()

    response = client.get(
        "/api/v1/dashboard/summary",
        headers=auth_headers(admin),
    )
    attendance_summary = client.get(
        f"/api/v1/classes/{class_.id}/attendance-summary",
        headers=auth_headers(teacher),
    )

    assert response.status_code == 200
    summary = response.json()
    assert summary["active_students_count"] == 2
    assert summary["active_enrollments_count"] == 3
    assert summary["classes_occupancy"][0]["enrolled_count"] == 2
    assert summary["classes_occupancy"][0]["occupancy_rate"] == 50.0
    assert summary["pending_pre_enrollments"] == 1
    assert summary["monthly_conversions"] == 1
    assert Decimal(summary["expected_monthly_revenue"]) == Decimal("170.00")
    assert Decimal(summary["collected_monthly_revenue"]) == Decimal("80.00")
    assert summary["overdue_invoices_count"] == 1
    assert Decimal(summary["overdue_total_amount"]) == Decimal("45.00")
    assert summary["low_attendance_students"][0]["student_id"] == students[1].id
    assert summary["low_attendance_students"][0]["attendance_rate"] == 33.3
    assert attendance_summary.status_code == 200
    assert attendance_summary.json()["total_lessons"] == 3
    assert len(attendance_summary.json()["students"]) == 2
