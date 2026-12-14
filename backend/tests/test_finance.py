from datetime import date, timedelta
from decimal import Decimal

from app.core.security import create_access_token
from app.modules.academic.models import Class, Course
from app.modules.auth.models import User
from app.modules.enrollments.models import Enrollment
from app.modules.finance.models import Invoice, Payment
from app.modules.students.models import Student


def add_user(db_session, email: str, role: str = "ADMIN") -> User:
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


def add_active_enrollment(db_session, due_day: int = 10) -> Enrollment:
    teacher = add_user(db_session, "teacher@example.com", "TEACHER")
    course = Course(
        name="Finance course",
        slug="finance-course",
        level="MEDIO",
        modality="ONLINE",
        syllabus=[],
        default_monthly_fee=Decimal("125.00"),
        duration_months=4,
    )
    db_session.add(course)
    db_session.flush()
    today = date.today()
    class_ = Class(
        course_id=course.id,
        teacher_id=teacher.id,
        name="Finance class",
        academic_term=str(today.year),
        max_students=10,
        start_date=today,
        end_date=today + timedelta(days=120),
        status="OPEN",
    )
    student = Student(
        full_name="Finance Student",
        cpf="11111111111",
        birth_date=date(2000, 1, 1),
        is_active=True,
    )
    db_session.add_all([class_, student])
    db_session.flush()
    enrollment = Enrollment(
        student_id=student.id,
        class_id=class_.id,
        monthly_fee=Decimal("125.00"),
        due_day=due_day,
        status="ACTIVE",
    )
    db_session.add(enrollment)
    db_session.flush()
    return enrollment


def previous_month(today: date) -> str:
    year, month = today.year, today.month - 1
    if month == 0:
        year, month = year - 1, 12
    return f"{year:04d}-{month:02d}"


def test_invoice_generation_is_idempotent_and_computes_overdue_status(
    client, db_session
):
    admin = add_user(db_session, "admin@example.com")
    enrollment = add_active_enrollment(db_session)
    db_session.commit()
    payload = {
        "reference_month": previous_month(date.today()),
        "enrollment_id": enrollment.id,
    }

    first = client.post(
        "/api/v1/invoices/generate",
        headers=auth_headers(admin),
        json=payload,
    )
    second = client.post(
        "/api/v1/invoices/generate",
        headers=auth_headers(admin),
        json=payload,
    )

    assert first.status_code == 201
    assert first.json()["created_count"] == 1
    assert first.json()["skipped_count"] == 0
    assert first.json()["invoices"][0]["effective_status"] == "OVERDUE"
    assert second.status_code == 201
    assert second.json()["created_count"] == 0
    assert second.json()["skipped_count"] == 1


def test_payment_requires_full_amount_and_cannot_be_recorded_twice(client, db_session):
    admin = add_user(db_session, "admin@example.com")
    enrollment = add_active_enrollment(db_session)
    invoice = Invoice(
        enrollment_id=enrollment.id,
        reference_month=date.today().strftime("%Y-%m"),
        due_date=date.today() + timedelta(days=10),
        amount=Decimal("100.00"),
        discount=Decimal("10.00"),
        status="PENDING",
    )
    db_session.add(invoice)
    db_session.flush()
    db_session.commit()
    endpoint = f"/api/v1/invoices/{invoice.id}/payments"
    headers = auth_headers(admin)

    insufficient = client.post(
        endpoint,
        headers=headers,
        json={"paid_amount": "89.99", "payment_method": "PIX"},
    )
    assert insufficient.status_code == 422
    assert db_session.get(Invoice, invoice.id).status == "PENDING"

    paid = client.post(
        endpoint,
        headers=headers,
        json={"paid_amount": "90.00", "payment_method": "PIX"},
    )
    duplicate = client.post(
        endpoint,
        headers=headers,
        json={"paid_amount": "90.00", "payment_method": "PIX"},
    )

    assert paid.status_code == 201
    assert paid.json()["paid_amount"] == "90.00"
    assert db_session.query(Payment).filter_by(invoice_id=invoice.id).count() == 1
    assert db_session.get(Invoice, invoice.id).status == "PAID"
    assert duplicate.status_code == 409
