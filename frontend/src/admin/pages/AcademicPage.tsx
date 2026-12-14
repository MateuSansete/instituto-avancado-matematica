import { FormEvent, useEffect, useMemo, useState } from 'react'
import { BookOpen, CalendarClock, ChevronDown, Plus, RefreshCw, Users } from 'lucide-react'
import { apiRequest } from '../../services/api'
import { useAuth } from '../AuthContext'
import { apiError, dateLabel, currency } from '../types'
import type { ClassRecord, CourseRecord, ScheduleRecord } from '../types'

interface TeacherRecord {
  id: number
  full_name: string
  role: 'ADMIN' | 'TEACHER'
  is_active: boolean
}

const weekDays = ['Domingo', 'Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado']
const levelLabels: Record<string, string> = {
  FUNDAMENTAL: 'Fundamental', MEDIO: 'Médio', OLIMPICO: 'Olímpico', SUPERIOR: 'Superior',
}
const modalityLabels: Record<string, string> = {
  PRESENCIAL: 'Presencial', ONLINE: 'On-line', HIBRIDO: 'Híbrido',
}

export function AcademicPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'ADMIN'
  const [courses, setCourses] = useState<CourseRecord[]>([])
  const [classes, setClasses] = useState<ClassRecord[]>([])
  const [teachers, setTeachers] = useState<TeacherRecord[]>([])
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    setError('')
    try {
      const [courseItems, classItems] = await Promise.all([
        apiRequest<CourseRecord[]>('/courses'),
        apiRequest<ClassRecord[]>('/classes'),
      ])
      setCourses(courseItems)
      setClasses(classItems)
      if (isAdmin) {
        const users = await apiRequest<TeacherRecord[]>('/users?role=TEACHER&is_active=true')
        setTeachers(users.filter(teacher => teacher.is_active))
      }
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível carregar os dados acadêmicos.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [isAdmin])

  const courseMap = useMemo(() => new Map(courses.map(course => [course.id, course])), [courses])
  const teacherMap = useMemo(() => new Map(teachers.map(teacher => [teacher.id, teacher.full_name])), [teachers])

  async function createCourse(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    setError('')
    setNotice('')
    try {
      await apiRequest('/courses', {
        method: 'POST',
        body: JSON.stringify({
          name: String(form.get('name')).trim(),
          slug: String(form.get('slug')).trim(),
          description: String(form.get('description')).trim() || null,
          level: form.get('level'),
          modality: form.get('modality'),
          syllabus: String(form.get('syllabus')).split('\n').map(line => line.trim()).filter(Boolean),
          default_monthly_fee: Number(form.get('default_monthly_fee')),
          duration_months: Number(form.get('duration_months')),
          is_active: true,
        }),
      })
      setNotice('Curso cadastrado.')
      formElement.reset()
      await load()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível cadastrar o curso.'))
    }
  }

  async function createClass(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    setError('')
    setNotice('')
    try {
      await apiRequest('/classes', {
        method: 'POST',
        body: JSON.stringify({
          course_id: Number(form.get('course_id')),
          teacher_id: Number(form.get('teacher_id')),
          name: String(form.get('name')).trim(),
          academic_term: String(form.get('academic_term')).trim(),
          max_students: Number(form.get('max_students')),
          start_date: form.get('start_date'),
          end_date: form.get('end_date'),
          status: 'OPEN',
        }),
      })
      setNotice('Turma cadastrada.')
      formElement.reset()
      await load()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível cadastrar a turma.'))
    }
  }

  async function addSchedule(event: FormEvent<HTMLFormElement>, classId: number) {
    event.preventDefault()
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    setError('')
    setNotice('')
    try {
      await apiRequest(`/classes/${classId}/schedules`, {
        method: 'POST',
        body: JSON.stringify({
          day_of_week: Number(form.get('day_of_week')),
          start_time: form.get('start_time'),
          end_time: form.get('end_time'),
          room: String(form.get('room')).trim() || null,
        }),
      })
      setNotice('Horário adicionado.')
      formElement.reset()
      await load()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível adicionar o horário.'))
    }
  }

  return <section className="admin-page">
    <div className="admin-page-heading">
      <div><p className="admin-eyebrow">Organização pedagógica</p><h1>Cursos e turmas</h1><p>{isAdmin ? 'Cadastre ofertas e acompanhe os horários.' : 'Consulte suas turmas e respectivos horários.'}</p></div>
      <button className="admin-button secondary" onClick={() => void load()} disabled={loading}><RefreshCw size={17}/>Atualizar</button>
    </div>
    {error && <p className="admin-alert error" role="alert">{error}</p>}
    {notice && <p className="admin-alert success" role="status">{notice}</p>}
    {isAdmin && <div className="admin-form-panels">
      <details className="admin-panel admin-disclosure"><summary><Plus size={18}/>Cadastrar curso</summary>
        <form className="admin-form" onSubmit={createCourse}>
          <label>Nome<input required name="name" maxLength={120}/></label>
          <label>Slug<input required name="slug" maxLength={140} pattern="[a-z0-9]+(?:-[a-z0-9]+)*" placeholder="exemplo-de-curso"/></label>
          <label>Nível<select name="level"><option value="FUNDAMENTAL">Fundamental</option><option value="MEDIO">Médio</option><option value="OLIMPICO">Olímpico</option><option value="SUPERIOR">Superior</option></select></label>
          <label>Modalidade<select name="modality"><option value="PRESENCIAL">Presencial</option><option value="ONLINE">On-line</option><option value="HIBRIDO">Híbrido</option></select></label>
          <label>Mensalidade padrão<input required name="default_monthly_fee" type="number" min="0" step="0.01"/></label>
          <label>Duração (meses)<input required name="duration_months" type="number" min="1" defaultValue="6"/></label>
          <label className="full">Descrição<textarea name="description" rows={2}/></label>
          <label className="full">Ementa (um tópico por linha)<textarea name="syllabus" rows={3}/></label>
          <div className="admin-form-actions full"><button className="admin-button primary">Salvar curso</button></div>
        </form>
      </details>
      <details className="admin-panel admin-disclosure"><summary><Plus size={18}/>Cadastrar turma</summary>
        <form className="admin-form" onSubmit={createClass}>
          <label>Curso<select required name="course_id" defaultValue=""><option value="" disabled>Selecione</option>{courses.map(course => <option key={course.id} value={course.id}>{course.name}</option>)}</select></label>
          <label>Professor<select required name="teacher_id" defaultValue=""><option value="" disabled>Selecione</option>{teachers.map(teacher => <option key={teacher.id} value={teacher.id}>{teacher.full_name}</option>)}</select></label>
          {!teachers.length && <p className="admin-muted full">Nenhum professor ativo disponível.</p>}
          <label>Nome da turma<input required name="name" maxLength={100} placeholder="Ex.: Turma da manhã"/></label>
          <label>Período letivo<input required name="academic_term" maxLength={20} placeholder="2026.1"/></label>
          <label>Vagas<input required name="max_students" type="number" min="1"/></label>
          <label>Data de início<input required name="start_date" type="date"/></label>
          <label>Data de término<input required name="end_date" type="date"/></label>
          <div className="admin-form-actions full"><button className="admin-button primary" disabled={!teachers.length || !courses.length}>Salvar turma</button></div>
        </form>
      </details>
    </div>}
    <section className="admin-panel admin-table-panel">
      <div className="admin-panel-heading"><div><h2>Cursos disponíveis</h2><p>{courses.filter(course => course.is_active).length} ativos</p></div></div>
      {loading ? <p className="admin-inline-status" role="status">Carregando cursos…</p> :
        courses.length ? <div className="admin-course-grid">{courses.map(course => <article className="admin-course-card" key={course.id}>
          <div className="admin-course-mark"><BookOpen size={19}/></div><div><h3>{course.name}</h3><span>{levelLabels[course.level]} · {modalityLabels[course.modality]}</span>
            <p>{course.duration_months} meses · {currency(course.default_monthly_fee)}/mês</p></div>
        </article>)}</div> : <p className="admin-empty">Nenhum curso cadastrado.</p>}
    </section>
    <section className="admin-panel admin-table-panel">
      <div className="admin-panel-heading"><div><h2>Turmas</h2><p>{classes.length} turmas visíveis para seu perfil</p></div></div>
      {loading ? <p className="admin-inline-status" role="status">Carregando turmas…</p> :
        classes.length ? <div className="admin-class-grid">{classes.map(classItem => <article className="admin-class-card" key={classItem.id}>
          <div className="admin-class-card-heading"><div><span className="admin-eyebrow">{courseMap.get(classItem.course_id)?.name || 'Curso'}</span><h3>{classItem.name}</h3></div>
            <span className={`admin-badge status-${classItem.status.toLowerCase()}`}>{classItem.status === 'IN_PROGRESS' ? 'Em andamento' : classItem.status === 'OPEN' ? 'Aberta' : classItem.status}</span></div>
          <div className="admin-class-facts"><span><Users size={16}/>{classItem.max_students} vagas</span><span>{dateLabel(classItem.start_date)} – {dateLabel(classItem.end_date)}</span></div>
          {isAdmin && <p className="admin-muted">Professor: {teacherMap.get(classItem.teacher_id) || `#${classItem.teacher_id}`}</p>}
          <div className="admin-schedule-list"><strong><CalendarClock size={17}/>Horários</strong>
            {classItem.schedules.length ? classItem.schedules.map((schedule: ScheduleRecord) => <span key={schedule.id}>{weekDays[schedule.day_of_week]}, {schedule.start_time.slice(0, 5)}–{schedule.end_time.slice(0, 5)}{schedule.room ? ` · ${schedule.room}` : ''}</span>) : <span>Horários não definidos.</span>}
          </div>
          {isAdmin && <details className="admin-schedule-add"><summary>Adicionar horário <ChevronDown size={16}/></summary>
            <form className="admin-form compact" onSubmit={event => void addSchedule(event, classItem.id)}>
              <label>Dia<select name="day_of_week">{weekDays.map((day, index) => <option value={index} key={day}>{day}</option>)}</select></label>
              <label>Início<input required type="time" name="start_time"/></label>
              <label>Término<input required type="time" name="end_time"/></label>
              <label>Sala ou link<input name="room" maxLength={50}/></label>
              <button className="admin-button secondary small">Salvar horário</button>
            </form>
          </details>}
        </article>)}</div> : <p className="admin-empty">Nenhuma turma cadastrada.</p>}
    </section>
  </section>
}
