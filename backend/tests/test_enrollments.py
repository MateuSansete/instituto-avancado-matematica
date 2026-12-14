from datetime import date, timedelta

from app.core.security import create_access_token
from app.modules.academic.models import Class, Course
from app.modules.auth.models import User
from app.modules.enrollments.models import Enrollment, PreEnrollment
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


def headers(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}


def add_course(db_session) -> Course:
    course = Course(
        name="Curso",
        slug="curso",
        description="Curso para testes.",
        level="MEDIO",
        modality="ONLINE",
        syllabus=[],
        default_monthly_fee=200,
        duration_months=6,
        is_active=True,
    )
    db_session.add(course)
    db_session.flush()
    return course


def add_class(db_session, course: Course, teacher: User, *, max_students=1) -> Class:
    today = date.today()
    class_ = Class(
        course_id=course.id,
        teacher_id=teacher.id,
        name="Turma de teste",
        academic_term=str(today.year),
        max_students=max_students,
        start_date=today,
        end_date=today + timedelta(days=90),
        status="OPEN",
    )
    db_session.add(class_)
    db_session.flush()
    return class_


def add_student(db_session, full_name: str, cpf: str) -> Student:
    student = Student(
        full_name=full_name,
        cpf=cpf,
        birth_date=date(2000, 1, 1),
        is_active=True,
    )
    db_session.add(student)
    db_session.flush()
    return student


def test_enrollment_capacity_and_duplicate_are_enforced(client, db_session):
    admin = add_user(db_session, "admin@example.com")
    teacher = add_user(db_session, "teacher@example.com", "TEACHER")
    course = add_course(db_session)
    class_ = add_class(db_session, course, teacher)
    first = add_student(db_session, "First", "11111111111")
    second = add_student(db_session, "Second", "22222222222")
    third = add_student(db_session, "Third", "66666666666")
    admin_headers = headers(admin)

    locked_enrollment = client.post(
        "/api/v1/enrollments",
        headers=admin_headers,
        json={
            "student_id": second.id,
            "class_id": class_.id,
            "monthly_fee": 200,
            "status": "LOCKED",
        },
    )
    first_enrollment = client.post(
        "/api/v1/enrollments",
        headers=admin_headers,
        json={"student_id": first.id, "class_id": class_.id, "monthly_fee": 200},
    )
    duplicate = client.post(
        "/api/v1/enrollments",
        headers=admin_headers,
        json={"student_id": first.id, "class_id": class_.id, "monthly_fee": 200},
    )
    full_class = client.post(
        "/api/v1/enrollments",
        headers=admin_headers,
        json={"student_id": third.id, "class_id": class_.id, "monthly_fee": 200},
    )
    reactivated = client.patch(
        f"/api/v1/enrollments/{locked_enrollment.json()['id']}/status",
        headers=admin_headers,
        json={"status": "ACTIVE"},
    )

    assert locked_enrollment.status_code == 201
    assert first_enrollment.status_code == 201
    assert duplicate.status_code == 409
    assert full_class.status_code == 409
    assert reactivated.status_code == 409


def test_pre_enrollment_conversion_is_atomic_and_sets_converted_status(
    client, db_session
):
    admin = add_user(db_session, "admin@example.com")
    teacher = add_user(db_session, "teacher@example.com", "TEACHER")
    course = add_course(db_session)
    class_ = add_class(db_session, course, teacher)
    admin_headers = headers(admin)
    pre_enrollment_response = client.post(
        "/api/v1/pre-enrollments",
        headers=admin_headers,
        json={
            "course_id": course.id,
            "class_id": class_.id,
            "student_name": "New Student",
            "student_phone": "11999999999",
            "student_email": "student@example.com",
        },
    )
    pre_enrollment_id = pre_enrollment_response.json()["id"]
    conversion_data = {
        "class_id": class_.id,
        "student_birth_date": "2000-01-01",
        "student_cpf": "33333333333",
    }

    converted = client.post(
        f"/api/v1/pre-enrollments/{pre_enrollment_id}/convert",
        headers=admin_headers,
        json=conversion_data,
    )
    second_conversion = client.post(
        f"/api/v1/pre-enrollments/{pre_enrollment_id}/convert",
        headers=admin_headers,
        json=conversion_data,
    )
    pre_enrollment = db_session.get(PreEnrollment, pre_enrollment_id)

    assert pre_enrollment_response.status_code == 201
    assert converted.status_code == 201
    assert converted.json()["pre_enrollment_id"] == pre_enrollment_id
    assert second_conversion.status_code == 409
    assert pre_enrollment.status == "CONVERTED"
    assert (
        db_session.query(Enrollment)
        .filter_by(pre_enrollment_id=pre_enrollment_id)
        .count()
        == 1
    )


def test_failed_conversion_rolls_back_student_and_pre_enrollment_changes(
    client, db_session
):
    admin = add_user(db_session, "admin@example.com")
    teacher = add_user(db_session, "teacher@example.com", "TEACHER")
    course = add_course(db_session)
    class_ = add_class(db_session, course, teacher)
    existing_student = add_student(db_session, "Existing", "44444444444")
    db_session.add(
        Enrollment(
            student_id=existing_student.id,
            class_id=class_.id,
            monthly_fee=200,
            due_day=10,
            status="ACTIVE",
        )
    )
    pre_enrollment = PreEnrollment(
        course_id=course.id,
        class_id=class_.id,
        student_name="Must Roll Back",
        student_phone="11988888888",
        status="PENDING",
    )
    db_session.add(pre_enrollment)
    db_session.flush()
    pre_enrollment_id = pre_enrollment.id
    db_session.commit()
    admin_headers = headers(admin)

    response = client.post(
        f"/api/v1/pre-enrollments/{pre_enrollment_id}/convert",
        headers=admin_headers,
        json={
            "class_id": class_.id,
            "student_birth_date": "2001-01-01",
            "student_cpf": "55555555555",
        },
    )

    assert response.status_code == 409
    assert db_session.get(PreEnrollment, pre_enrollment_id).status == "PENDING"
    assert db_session.query(Student).filter_by(cpf="55555555555").count() == 0
