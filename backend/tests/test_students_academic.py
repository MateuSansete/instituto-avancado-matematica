from datetime import date, time, timedelta

from app.core.security import create_access_token
from app.modules.academic.models import Class, ClassSchedule, Course
from app.modules.auth.models import User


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


def headers(user: User) -> dict[str, str]:
    token = create_access_token(user.id, user.role)
    return {"Authorization": f"Bearer {token}"}


def add_course(db_session) -> Course:
    course = Course(
        name="Matemática básica",
        slug="matematica-basica",
        description="Fundamentos de matemática.",
        level="FUNDAMENTAL",
        modality="ONLINE",
        syllabus=["Aritmética"],
        default_monthly_fee=180,
        duration_months=6,
        is_active=True,
    )
    db_session.add(course)
    db_session.flush()
    return course


def add_class(db_session, course: Course, teacher: User, name: str) -> Class:
    today = date.today()
    class_ = Class(
        course_id=course.id,
        teacher_id=teacher.id,
        name=name,
        academic_term=str(today.year),
        max_students=10,
        start_date=today,
        end_date=today + timedelta(days=180),
        status="OPEN",
    )
    db_session.add(class_)
    db_session.flush()
    return class_


def test_minor_student_requires_guardian(client, db_session):
    admin = add_user(db_session, "admin@example.com", "ADMIN")

    response = client.post(
        "/api/v1/students",
        headers=headers(admin),
        json={
            "full_name": "Estudante menor",
            "cpf": "12345678901",
            "birth_date": (date.today() - timedelta(days=17 * 365)).isoformat(),
        },
    )

    assert response.status_code == 422
    assert "responsável" in response.text.lower()


def test_class_rejects_non_teacher_and_teacher_sees_only_own_classes(
    client, db_session
):
    admin = add_user(db_session, "admin@example.com", "ADMIN")
    teacher = add_user(db_session, "teacher@example.com", "TEACHER")
    other_teacher = add_user(db_session, "other@example.com", "TEACHER")
    course = add_course(db_session)
    own_class = add_class(db_session, course, teacher, "Turma própria")
    add_class(db_session, course, other_teacher, "Turma alheia")
    today = date.today()

    invalid_teacher = client.post(
        "/api/v1/classes",
        headers=headers(admin),
        json={
            "course_id": course.id,
            "teacher_id": admin.id,
            "name": "Turma inválida",
            "academic_term": str(today.year),
            "max_students": 5,
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=30)).isoformat(),
        },
    )
    teacher_classes = client.get("/api/v1/classes", headers=headers(teacher))

    assert invalid_teacher.status_code == 422
    assert teacher_classes.status_code == 200
    assert [item["id"] for item in teacher_classes.json()] == [own_class.id]


def test_public_courses_match_catalog_and_include_capacity_and_schedules(
    client, db_session
):
    teacher = add_user(db_session, "teacher@example.com", "TEACHER")
    course = add_course(db_session)
    class_ = add_class(db_session, course, teacher, "Turma da manhã")
    db_session.add(
        ClassSchedule(
            class_id=class_.id,
            day_of_week=1,
            start_time=time(9),
            end_time=time(10, 30),
        )
    )
    db_session.flush()

    response = client.get("/api/v1/public/courses")

    assert response.status_code == 200
    public_course = response.json()[0]
    assert public_course["id"] == course.slug
    assert {
        "category",
        "goal",
        "description",
        "syllabus",
        "modality",
        "imageAlt",
        "groups",
    } <= public_course.keys()
    assert public_course["groups"][0]["id"] == str(class_.id)
    assert public_course["groups"][0]["available_spots"] == class_.max_students
    assert public_course["groups"][0]["schedules"][0]["day_of_week"] == 1
    assert public_course["modality"] == "On-line ao vivo"


def test_public_pre_enrollment_accepts_frontend_camel_case_payload(client, db_session):
    teacher = add_user(db_session, "teacher@example.com", "TEACHER")
    course = add_course(db_session)
    class_ = add_class(db_session, course, teacher, "Turma da manhã")

    response = client.post(
        "/api/v1/public/pre-enrollments",
        json={
            "fullName": "New Student",
            "email": "new@example.com",
            "phone": "11999999999",
            "courseId": course.slug,
            "groupId": str(class_.id),
            "notes": "Contato pela interface.",
        },
    )

    assert response.status_code == 201
    assert response.json()["student_name"] == "New Student"
    assert response.json()["course_id"] == course.id
    assert response.json()["class_id"] == class_.id
