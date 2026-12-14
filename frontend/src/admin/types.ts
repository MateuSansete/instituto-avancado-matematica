export interface CourseRecord {
  id: number
  name: string
  slug: string
  description: string | null
  level: 'FUNDAMENTAL' | 'MEDIO' | 'OLIMPICO' | 'SUPERIOR'
  modality: 'PRESENCIAL' | 'ONLINE' | 'HIBRIDO'
  syllabus: string[]
  default_monthly_fee: string | number
  duration_months: number
  is_active: boolean
  created_at: string
}

export interface ClassRecord {
  id: number
  course_id: number
  teacher_id: number
  name: string
  academic_term: string
  max_students: number
  start_date: string
  end_date: string
  status: 'OPEN' | 'IN_PROGRESS' | 'FINISHED' | 'CANCELLED'
  created_at: string
  schedules: ScheduleRecord[]
}

export interface ScheduleRecord {
  id: number
  class_id: number
  day_of_week: number
  start_time: string
  end_time: string
  room: string | null
}

export interface GuardianRecord {
  id: number
  full_name: string
  cpf: string
  email: string | null
  phone: string
  created_at: string
}

export interface StudentRecord {
  id: number
  guardian_id: number | null
  full_name: string
  cpf: string | null
  birth_date: string
  email: string | null
  phone: string | null
  is_active: boolean
  created_at: string
}

export interface EnrollmentRecord {
  id: number
  student_id: number
  class_id: number
  pre_enrollment_id: number | null
  enrollment_date: string
  monthly_fee: string | number
  due_day: number
  status: 'ACTIVE' | 'LOCKED' | 'CANCELLED' | 'COMPLETED'
  created_at: string
}

export interface PreEnrollmentRecord {
  id: number
  course_id: number
  class_id: number | null
  student_name: string
  student_birth_date: string | null
  student_email: string | null
  student_phone: string
  guardian_name: string | null
  guardian_phone: string | null
  preferred_shift: string | null
  status: 'PENDING' | 'CONTACTED' | 'CONVERTED' | 'REJECTED'
  notes: string | null
  created_at: string
}

export interface InvoiceRecord {
  id: number
  enrollment_id: number
  reference_month: string
  due_date: string
  amount: string | number
  discount: string | number
  status: 'PENDING' | 'PAID' | 'CANCELLED'
  effective_status: 'PENDING' | 'PAID' | 'CANCELLED' | 'OVERDUE'
  created_at: string
}

export interface PaymentRecord {
  id: number
  invoice_id: number
  paid_amount: string | number
  payment_date: string
  payment_method: 'PIX' | 'CREDIT_CARD' | 'DEBIT_CARD' | 'CASH' | 'TRANSFER'
  notes: string | null
  created_at: string
}

export interface AttendanceStudent {
  enrollment_id: number
  student_id: number
  student_name: string
  present_count: number
  attendance_rate: number
}

export interface AttendanceSummary {
  class_id: number
  total_lessons: number
  students: AttendanceStudent[]
}

export interface LessonRecord {
  id: number
  class_id: number
  lesson_date: string
  topic: string
  created_at: string
  attendances: { id: number; lesson_id: number; enrollment_id: number; present: boolean; justification: string | null }[]
}

export function currency(value: number | string): string {
  return new Intl.NumberFormat('pt-BR', {style: 'currency', currency: 'BRL'}).format(Number(value))
}

export function dateLabel(value: string): string {
  return new Intl.DateTimeFormat('pt-BR', {dateStyle: 'medium', timeZone: 'UTC'}).format(new Date(`${value.slice(0, 10)}T00:00:00Z`))
}

export function apiError(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback
}

export function isMinor(birthDate: string): boolean {
  if (!birthDate) return false
  const birth = new Date(`${birthDate}T00:00:00`)
  const today = new Date()
  let age = today.getFullYear() - birth.getFullYear()
  if (today.getMonth() < birth.getMonth() || (today.getMonth() === birth.getMonth() && today.getDate() < birth.getDate())) age--
  return age < 18
}

export function currentMonth(): string {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
}
