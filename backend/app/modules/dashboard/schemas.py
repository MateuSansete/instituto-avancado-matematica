from decimal import Decimal

from pydantic import BaseModel


class ClassOccupancy(BaseModel):
    class_id: int
    class_name: str
    course_name: str
    enrolled_count: int
    max_students: int
    occupancy_rate: float


class LowAttendanceStudent(BaseModel):
    class_id: int
    class_name: str
    enrollment_id: int
    student_id: int
    student_name: str
    present_count: int
    total_lessons: int
    attendance_rate: float


class DashboardSummary(BaseModel):
    active_students_count: int
    active_enrollments_count: int
    classes_occupancy: list[ClassOccupancy]
    pending_pre_enrollments: int
    monthly_conversions: int
    expected_monthly_revenue: Decimal
    collected_monthly_revenue: Decimal
    overdue_invoices_count: int
    overdue_total_amount: Decimal
    low_attendance_students: list[LowAttendanceStudent]
