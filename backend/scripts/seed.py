import calendar
from datetime import date, time, timedelta
from decimal import Decimal

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.modules.academic.models import Class, ClassSchedule, Course
from app.modules.attendance.models import Attendance, Lesson
from app.modules.auth.models import User
from app.modules.enrollments.models import Enrollment
from app.modules.finance.models import Invoice, Payment
from app.modules.students.models import Student
from sqlalchemy import select

SEED_USERS = (
    {
        "full_name": "Administrador IAM",
        "email": "admin@iam.edu.br",
        "password": "admin123",
        "role": "ADMIN",
        "specialty": None,
    },
    {
        "full_name": "Prof. Dr. Victor Cardoso",
        "email": "victor@iam.edu.br",
        "password": "professor123",
        "role": "TEACHER",
        "specialty": None,
    },
)

SEED_COURSES = (
    {
        "name": "Matemática básica",
        "slug": "matematica-basica",
        "description": (
            "Retome os fundamentos da aritmética e da álgebra para resolver "
            "problemas com mais autonomia."
        ),
        "level": "FUNDAMENTAL",
        "modality": "ONLINE",
        "syllabus": [
            "Operações, frações e números decimais",
            "Razão, proporção e porcentagem",
            "Expressões algébricas e equações",
            "Geometria plana e situações-problema",
        ],
        "default_monthly_fee": 180,
        "duration_months": 6,
        "classes": (
            ("Turma da manhã", 1, time(9), time(10, 30)),
            ("Turma da noite", 2, time(19), time(21)),
        ),
    },
    {
        "name": "ENEM e vestibulares",
        "slug": "enem-e-vestibulares",
        "description": (
            "Pratique a interpretação de enunciados e a resolução de questões "
            "de matemática em provas de ingresso."
        ),
        "level": "MEDIO",
        "modality": "ONLINE",
        "syllabus": [
            "Leitura de gráficos e tabelas",
            "Funções e progressões",
            "Geometria e medidas",
            "Probabilidade, estatística e questões de prova",
        ],
        "default_monthly_fee": 220,
        "duration_months": 8,
        "classes": (("Turma da tarde", 5, time(14), time(16)),),
    },
    {
        "name": "Cálculo",
        "slug": "calculo",
        "description": (
            "Explore limites, derivadas e integrais a partir de suas "
            "interpretações gráficas e aplicações."
        ),
        "level": "SUPERIOR",
        "modality": "ONLINE",
        "syllabus": [
            "Funções e continuidade",
            "Limites e comportamento local",
            "Derivadas e taxas de variação",
            "Integrais e cálculo de áreas",
        ],
        "default_monthly_fee": 260,
        "duration_months": 10,
        "classes": (("Turma da noite", 0, time(19), time(20, 30)),),
    },
)


def seed_users() -> None:
    with SessionLocal.begin() as db:
        for user_data in SEED_USERS:
            exists = db.scalar(select(User.id).where(User.email == user_data["email"]))
            if exists is None:
                db.add(
                    User(
                        full_name=user_data["full_name"],
                        email=user_data["email"],
                        password_hash=hash_password(user_data["password"]),
                        role=user_data["role"],
                        specialty=user_data["specialty"],
                    )
                )
        db.flush()
        teacher = db.scalar(select(User).where(User.email == "victor@iam.edu.br"))
        today = date.today()
        for course_data in SEED_COURSES:
            class_specs = course_data["classes"]
            values = {
                key: value for key, value in course_data.items() if key != "classes"
            }
            course = db.scalar(select(Course).where(Course.slug == values["slug"]))
            if course is None:
                course = Course(**values)
                db.add(course)
                db.flush()
            for class_name, weekday, start_time, end_time in class_specs:
                class_ = db.scalar(
                    select(Class).where(
                        Class.course_id == course.id,
                        Class.name == class_name,
                        Class.academic_term == str(today.year),
                    )
                )
                if class_ is None:
                    class_ = Class(
                        course_id=course.id,
                        teacher_id=teacher.id,
                        name=class_name,
                        academic_term=str(today.year),
                        max_students=20,
                        start_date=today,
                        end_date=today + timedelta(days=180),
                        status="OPEN",
                    )
                    db.add(class_)
                    db.flush()
                schedule_exists = db.scalar(
                    select(ClassSchedule.id).where(
                        ClassSchedule.class_id == class_.id,
                        ClassSchedule.day_of_week == weekday,
                        ClassSchedule.start_time == start_time,
                    )
                )
                if schedule_exists is None:
                    db.add(
                        ClassSchedule(
                            class_id=class_.id,
                            day_of_week=weekday,
                            start_time=start_time,
                            end_time=end_time,
                            room="Online",
                        )
                    )
        db.flush()
        _seed_demo_finance_and_attendance(db, today)


def _seed_demo_finance_and_attendance(db, today: date) -> None:
    course = db.scalar(select(Course).where(Course.slug == "matematica-basica"))
    class_ = db.scalar(
        select(Class).where(
            Class.course_id == course.id,
            Class.name == "Turma da manhã",
            Class.academic_term == str(today.year),
        )
    )
    students = []
    for student_data in (
        ("Ana Demonstração", "99900000001", date(2004, 5, 12)),
        ("Bruno Demonstração", "99900000002", date(2005, 8, 24)),
    ):
        student = db.scalar(select(Student).where(Student.cpf == student_data[1]))
        if student is None:
            student = Student(
                full_name=student_data[0],
                cpf=student_data[1],
                birth_date=student_data[2],
                email=None,
                phone="11999990000",
                is_active=True,
            )
            db.add(student)
            db.flush()
        students.append(student)

    enrollments = []
    for index, student in enumerate(students):
        enrollment = db.scalar(
            select(Enrollment).where(
                Enrollment.student_id == student.id,
                Enrollment.class_id == class_.id,
            )
        )
        if enrollment is None:
            enrollment = Enrollment(
                student_id=student.id,
                class_id=class_.id,
                monthly_fee=course.default_monthly_fee,
                due_day=10 if index == 0 else 28,
                status="ACTIVE",
            )
            db.add(enrollment)
            db.flush()
        enrollments.append(enrollment)

    current_month = today.replace(day=1)
    if current_month.month == 1:
        previous_month = date(current_month.year - 1, 12, 1)
    else:
        previous_month = date(current_month.year, current_month.month - 1, 1)
    invoice_specs = (
        (enrollments[0], current_month, "PAID"),
        (enrollments[1], current_month, "PENDING"),
        (enrollments[0], previous_month, "PENDING"),
    )
    for enrollment, reference_month, desired_status in invoice_specs:
        month_key = reference_month.strftime("%Y-%m")
        invoice = db.scalar(
            select(Invoice).where(
                Invoice.enrollment_id == enrollment.id,
                Invoice.reference_month == month_key,
            )
        )
        if invoice is None:
            due_day = min(
                enrollment.due_day,
                calendar.monthrange(reference_month.year, reference_month.month)[1],
            )
            invoice = Invoice(
                enrollment_id=enrollment.id,
                reference_month=month_key,
                due_date=reference_month.replace(day=due_day),
                amount=enrollment.monthly_fee,
                discount=Decimal("0.00"),
                status=desired_status,
            )
            db.add(invoice)
            db.flush()
        elif desired_status == "PAID":
            invoice.status = "PAID"
        if desired_status == "PAID":
            payment = db.scalar(select(Payment).where(Payment.invoice_id == invoice.id))
            if payment is None:
                db.add(
                    Payment(
                        invoice_id=invoice.id,
                        paid_amount=invoice.amount - invoice.discount,
                        payment_date=today,
                        payment_method="PIX",
                        notes="Pagamento demonstrativo.",
                    )
                )

    for offset in (3, 2, 1):
        lesson_date = today - timedelta(days=offset)
        lesson = db.scalar(
            select(Lesson).where(
                Lesson.class_id == class_.id,
                Lesson.lesson_date == lesson_date,
            )
        )
        if lesson is None:
            lesson = Lesson(
                class_id=class_.id,
                lesson_date=lesson_date,
                topic="Revisão de fundamentos matemáticos",
            )
            db.add(lesson)
            db.flush()
        for index, enrollment in enumerate(enrollments):
            attendance = db.scalar(
                select(Attendance.id).where(
                    Attendance.lesson_id == lesson.id,
                    Attendance.enrollment_id == enrollment.id,
                )
            )
            if attendance is None:
                db.add(
                    Attendance(
                        lesson_id=lesson.id,
                        enrollment_id=enrollment.id,
                        present=index == 0 or offset == 3,
                        justification=(
                            None
                            if index == 0 or offset == 3
                            else "Ausência demonstrativa."
                        ),
                    )
                )


if __name__ == "__main__":
    seed_users()
