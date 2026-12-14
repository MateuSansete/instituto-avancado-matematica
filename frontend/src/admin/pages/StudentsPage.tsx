import { FormEvent, useEffect, useMemo, useState } from 'react'
import { Plus, Search, UserRound, Users } from 'lucide-react'
import { apiRequest } from '../../services/api'
import { apiError, dateLabel, isMinor } from '../types'
import type { ClassRecord, CourseRecord, EnrollmentRecord, GuardianRecord, StudentRecord } from '../types'

export function StudentsPage() {
  const [students, setStudents] = useState<StudentRecord[]>([])
  const [guardians, setGuardians] = useState<GuardianRecord[]>([])
  const [classes, setClasses] = useState<ClassRecord[]>([])
  const [courses, setCourses] = useState<CourseRecord[]>([])
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    setError('')
    try {
      const query = search.trim() ? `?search=${encodeURIComponent(search.trim())}` : ''
      const [studentItems, guardianItems, classItems, courseItems] = await Promise.all([
        apiRequest<StudentRecord[]>(`/students${query}`),
        apiRequest<GuardianRecord[]>('/guardians'),
        apiRequest<ClassRecord[]>('/classes'),
        apiRequest<CourseRecord[]>('/courses'),
      ])
      setStudents(studentItems)
      setGuardians(guardianItems)
      setClasses(classItems.filter(item => item.status === 'OPEN' || item.status === 'IN_PROGRESS'))
      setCourses(courseItems)
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível carregar os cadastros.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    const timer = window.setTimeout(() => { void load() }, 250)
    return () => window.clearTimeout(timer)
  }, [search])

  async function createGuardian(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    setError('')
    setNotice('')
    try {
      await apiRequest('/guardians', {
        method: 'POST',
        body: JSON.stringify({
          full_name: String(form.get('full_name')).trim(),
          cpf: String(form.get('cpf')).replace(/\D/g, ''),
          email: String(form.get('email')).trim() || null,
          phone: String(form.get('phone')).trim(),
        }),
      })
      setNotice('Responsável cadastrado.')
      formElement.reset()
      await load()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível cadastrar o responsável.'))
    }
  }

  async function createStudent(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    const birthDate = String(form.get('birth_date'))
    setError('')
    setNotice('')
    try {
      await apiRequest('/students', {
        method: 'POST',
        body: JSON.stringify({
          full_name: String(form.get('full_name')).trim(),
          cpf: String(form.get('cpf')).replace(/\D/g, '') || null,
          birth_date: birthDate,
          email: String(form.get('email')).trim() || null,
          phone: String(form.get('phone')).trim() || null,
          guardian_id: form.get('guardian_id') ? Number(form.get('guardian_id')) : null,
        }),
      })
      setNotice('Aluno cadastrado.')
      formElement.reset()
      await load()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível cadastrar o aluno.'))
    }
  }

  async function createEnrollment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    setError('')
    setNotice('')
    try {
      const enrollment = await apiRequest<EnrollmentRecord>('/enrollments', {
        method: 'POST',
        body: JSON.stringify({
          student_id: Number(form.get('student_id')),
          class_id: Number(form.get('class_id')),
          monthly_fee: Number(form.get('monthly_fee')),
          due_day: Number(form.get('due_day')),
          status: 'ACTIVE',
        }),
      })
      setNotice(`Matrícula #${enrollment.id} criada.`)
      formElement.reset()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível criar a matrícula.'))
    }
  }

  const courseMap = useMemo(() => new Map(courses.map(course => [course.id, course])), [courses])
  const guardianMap = useMemo(() => new Map(guardians.map(guardian => [guardian.id, guardian.full_name])), [guardians])

  return <section className="admin-page">
    <div className="admin-page-heading">
      <div><p className="admin-eyebrow">Cadastros</p><h1>Alunos e matrículas</h1><p>Gerencie alunos, responsáveis e inscrições nas turmas.</p></div>
      <span className="admin-count-pill"><Users size={17}/>{students.length} alunos</span>
    </div>
    {error && <p className="admin-alert error" role="alert">{error}</p>}
    {notice && <p className="admin-alert success" role="status">{notice}</p>}
    <div className="admin-form-panels">
      <details className="admin-panel admin-disclosure"><summary><Plus size={18}/>Cadastrar responsável</summary>
        <form className="admin-form" onSubmit={createGuardian}>
          <label>Nome completo<input required name="full_name" maxLength={150}/></label>
          <label>CPF (11 dígitos)<input required name="cpf" inputMode="numeric" minLength={11} maxLength={14}/></label>
          <label>E-mail (opcional)<input name="email" type="email" maxLength={150}/></label>
          <label>Telefone<input required name="phone" maxLength={20}/></label>
          <div className="admin-form-actions full"><button className="admin-button primary">Salvar responsável</button></div>
        </form>
      </details>
      <details className="admin-panel admin-disclosure"><summary><Plus size={18}/>Cadastrar aluno</summary>
        <StudentCreateForm guardians={guardians} onSubmit={createStudent}/>
      </details>
      <details className="admin-panel admin-disclosure"><summary><Plus size={18}/>Matricular aluno</summary>
        <form className="admin-form" onSubmit={createEnrollment}>
          <label>Aluno<select required name="student_id" defaultValue=""><option value="" disabled>Selecione</option>
            {students.filter(student => student.is_active).map(student => <option value={student.id} key={student.id}>{student.full_name}</option>)}</select></label>
          <label>Turma<select required name="class_id" defaultValue=""><option value="" disabled>Selecione</option>
            {classes.map(classItem => <option value={classItem.id} key={classItem.id}>{classItem.name} · {courseMap.get(classItem.course_id)?.name || 'Curso'} · #{classItem.id}</option>)}</select></label>
          <label>Mensalidade<input required name="monthly_fee" type="number" min="0" step="0.01" placeholder="Informe o valor"/></label>
          <label>Dia de vencimento<input required name="due_day" type="number" min="1" max="28" defaultValue="10"/></label>
          <p className="admin-muted full">A matrícula só pode ser criada se a turma tiver vagas disponíveis.</p>
          <div className="admin-form-actions full"><button className="admin-button primary" disabled={!students.length || !classes.length}>Criar matrícula</button></div>
        </form>
      </details>
    </div>
    <section className="admin-panel admin-table-panel">
      <div className="admin-panel-heading"><div><h2>Alunos</h2><p>Consulte os cadastros e seus responsáveis.</p></div></div>
      <label className="admin-search"><Search size={17}/><input aria-label="Buscar alunos" value={search} onChange={event => setSearch(event.target.value)} placeholder="Buscar por nome ou CPF"/></label>
      {loading ? <p role="status" className="admin-inline-status">Carregando alunos…</p> :
        students.length ? <div className="admin-table-scroll"><table className="admin-table"><thead><tr><th>Aluno</th><th>CPF</th><th>Nascimento</th><th>Responsável</th><th>Status</th></tr></thead>
          <tbody>{students.map(student => <tr key={student.id}><td><strong>{student.full_name}</strong><small>#{student.id} · {student.email || student.phone || 'Sem contato'}</small></td>
            <td>{student.cpf || '—'}</td><td>{dateLabel(student.birth_date)}</td><td>{student.guardian_id ? guardianMap.get(student.guardian_id) || `#${student.guardian_id}` : '—'}</td>
            <td><span className={`admin-badge status-${student.is_active ? 'active' : 'cancelled'}`}>{student.is_active ? 'Ativo' : 'Inativo'}</span></td></tr>)}</tbody>
        </table></div> : <p className="admin-empty">Nenhum aluno encontrado.</p>}
    </section>
  </section>
}

function StudentCreateForm({guardians, onSubmit}: {guardians: GuardianRecord[]; onSubmit: (event: FormEvent<HTMLFormElement>) => Promise<void>}) {
  const [birthDate, setBirthDate] = useState('')
  const minor = isMinor(birthDate)
  return <form className="admin-form" onSubmit={event => {void onSubmit(event)}}>
    <label>Nome completo<input required name="full_name" maxLength={150}/></label>
    <label>CPF (opcional)<input name="cpf" inputMode="numeric" minLength={11} maxLength={14}/></label>
    <label>Data de nascimento<input required name="birth_date" type="date" value={birthDate} onChange={event => setBirthDate(event.target.value)}/></label>
    <label>E-mail (opcional)<input name="email" type="email" maxLength={150}/></label>
    <label>Telefone (opcional)<input name="phone" maxLength={20}/></label>
    {minor && <label>Responsável obrigatório<select required name="guardian_id" defaultValue=""><option value="" disabled>Selecione</option>
      {guardians.map(guardian => <option value={guardian.id} key={guardian.id}>{guardian.full_name} · CPF {guardian.cpf}</option>)}</select></label>}
    {minor && !guardians.length && <p className="admin-form-error full">Cadastre um responsável antes de incluir um aluno menor de idade.</p>}
    <div className="admin-form-actions full"><button className="admin-button primary" disabled={minor && !guardians.length}><UserRound size={17}/>Salvar aluno</button></div>
  </form>
}
