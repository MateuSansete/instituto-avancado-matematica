import { FormEvent, useEffect, useMemo, useState } from 'react'
import { Check, CircleX, RefreshCw, UserRoundPlus, X } from 'lucide-react'
import { apiRequest } from '../../services/api'
import { apiError, dateLabel, isMinor } from '../types'
import type { ClassRecord, CourseRecord, PreEnrollmentRecord } from '../types'

const statuses = [
  {value: '', label: 'Todos os status'},
  {value: 'PENDING', label: 'Pendente'},
  {value: 'CONTACTED', label: 'Em contato'},
  {value: 'CONVERTED', label: 'Convertida'},
  {value: 'REJECTED', label: 'Recusada'},
]

const statusNames: Record<string, string> = {
  PENDING: 'Pendente', CONTACTED: 'Em contato', CONVERTED: 'Convertida', REJECTED: 'Recusada',
}

export function PreEnrollmentsPage() {
  const [rows, setRows] = useState<PreEnrollmentRecord[]>([])
  const [courses, setCourses] = useState<CourseRecord[]>([])
  const [classes, setClasses] = useState<ClassRecord[]>([])
  const [filter, setFilter] = useState('')
  const [selected, setSelected] = useState<PreEnrollmentRecord | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    setError('')
    try {
      const query = filter ? `?status=${filter}` : ''
      const [items, courseItems, classItems] = await Promise.all([
        apiRequest<PreEnrollmentRecord[]>(`/pre-enrollments${query}`),
        apiRequest<CourseRecord[]>('/courses'),
        apiRequest<ClassRecord[]>('/classes'),
      ])
      setRows(items)
      setCourses(courseItems)
      setClasses(classItems.filter(item => item.status === 'OPEN' || item.status === 'IN_PROGRESS'))
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível carregar as pré-matrículas.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [filter])

  const courseNames = useMemo(() => new Map(courses.map(course => [course.id, course.name])), [courses])
  async function updateStatus(id: number, status: 'CONTACTED' | 'REJECTED') {
    setError('')
    try {
      await apiRequest(`/pre-enrollments/${id}`, {method: 'PATCH', body: JSON.stringify({status})})
      await load()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível atualizar a pré-matrícula.'))
    }
  }

  return <section className="admin-page">
    <div className="admin-page-heading">
      <div><p className="admin-eyebrow">Relacionamento</p><h1>Pré-matrículas</h1><p>Acompanhe os novos contatos e converta interessados em alunos.</p></div>
      <button className="admin-button secondary" onClick={() => void load()} disabled={loading}><RefreshCw size={17}/>Atualizar</button>
    </div>
    <div className="admin-toolbar"><label>Status<select value={filter} onChange={event => setFilter(event.target.value)}>{statuses.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}</select></label>
      <span className="admin-result-count">{rows.length} solicitações</span></div>
    {error && <p className="admin-alert error" role="alert">{error}</p>}
    {loading ? <p role="status" className="admin-inline-status">Carregando pré-matrículas…</p> :
      rows.length ? <div className="admin-card-list">{rows.map(item => <article className="admin-panel admin-lead-card" key={item.id}>
        <div className="admin-lead-main"><div className="admin-lead-title"><div><span className="admin-eyebrow">Solicitação #{item.id}</span>
          <h2>{item.student_name}</h2></div><span className={`admin-badge status-${item.status.toLowerCase()}`}>{statusNames[item.status]}</span></div>
          <div className="admin-lead-meta"><span>{courseNames.get(item.course_id) || `Curso ${item.course_id}`}</span><span>{item.student_email || 'Sem e-mail'}</span><span>{item.student_phone}</span><span>{dateLabel(item.created_at)}</span></div>
          {item.notes && <p className="admin-lead-notes">{item.notes}</p>}
        </div>
        <div className="admin-lead-actions">
          {(item.status === 'PENDING') && <button className="admin-button secondary small" onClick={() => void updateStatus(item.id, 'CONTACTED')}><Check size={16}/>Marcar contato</button>}
          {(item.status === 'PENDING' || item.status === 'CONTACTED') && <>
            <button className="admin-button primary small" onClick={() => setSelected(item)}><UserRoundPlus size={16}/>Converter</button>
            <button className="admin-button danger small" onClick={() => void updateStatus(item.id, 'REJECTED')}><CircleX size={16}/>Recusar</button>
          </>}
        </div>
      </article>)}</div> : <div className="admin-panel admin-empty">Nenhuma pré-matrícula encontrada para este filtro.</div>}
    {selected && <ConversionPanel item={selected} classes={classes} onClose={() => setSelected(null)} onConverted={() => {setSelected(null); void load()}}/>}
  </section>
}

function ConversionPanel({item, classes, onClose, onConverted}: {
  item: PreEnrollmentRecord
  classes: ClassRecord[]
  onClose: () => void
  onConverted: () => void
}) {
  const [classId, setClassId] = useState(item.class_id ? String(item.class_id) : '')
  const [birthDate, setBirthDate] = useState(item.student_birth_date || '')
  const [studentCpf, setStudentCpf] = useState('')
  const [guardianName, setGuardianName] = useState(item.guardian_name || '')
  const [guardianCpf, setGuardianCpf] = useState('')
  const [guardianPhone, setGuardianPhone] = useState(item.guardian_phone || '')
  const [dueDay, setDueDay] = useState('10')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const minor = isMinor(birthDate)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    const body = {
      class_id: Number(classId),
      student_birth_date: birthDate,
      student_cpf: studentCpf.replace(/\D/g, '') || null,
      due_day: Number(dueDay),
      ...(minor ? {
        guardian_name: guardianName.trim(),
        guardian_cpf: guardianCpf.replace(/\D/g, ''),
        guardian_phone: guardianPhone.trim(),
      } : {}),
    }
    try {
      await apiRequest(`/pre-enrollments/${item.id}/convert`, {method: 'POST', body: JSON.stringify(body)})
      onConverted()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível converter a pré-matrícula.'))
    } finally {
      setBusy(false)
    }
  }

  return <div className="admin-modal-backdrop" onMouseDown={event => {if (event.target === event.currentTarget) onClose()}}>
    <section className="admin-modal" role="dialog" aria-modal="true" aria-labelledby="convert-heading">
      <div className="admin-modal-heading"><div><p className="admin-eyebrow">Conversão #{item.id}</p><h2 id="convert-heading">Converter em matrícula</h2></div>
        <button className="admin-icon-button" aria-label="Fechar" onClick={onClose}><X size={20}/></button></div>
      <p className="admin-muted">{item.student_name} · informe os dados necessários para concluir a matrícula.</p>
      <form className="admin-form" onSubmit={submit}>
        <label className="full">Turma<select required value={classId} onChange={event => setClassId(event.target.value)}><option value="">Selecione uma turma</option>
          {classes.map(classItem => <option value={classItem.id} key={classItem.id}>{classItem.name} · turma {classItem.id}</option>)}</select></label>
        <label>Data de nascimento<input required type="date" value={birthDate} onChange={event => setBirthDate(event.target.value)}/></label>
        <label>CPF do aluno (opcional)<input inputMode="numeric" maxLength={14} value={studentCpf} onChange={event => setStudentCpf(event.target.value)} placeholder="Somente se disponível"/></label>
        <label>Dia de vencimento<input required type="number" min="1" max="28" value={dueDay} onChange={event => setDueDay(event.target.value)}/></label>
        {minor && <div className="admin-form-section full"><h3>Responsável obrigatório para menor de 18 anos</h3>
          <label>Nome completo<input required maxLength={150} value={guardianName} onChange={event => setGuardianName(event.target.value)}/></label>
          <label>CPF<input required inputMode="numeric" minLength={11} maxLength={11} value={guardianCpf} onChange={event => setGuardianCpf(event.target.value.replace(/\D/g, ''))}/></label>
          <label>Telefone<input required maxLength={20} value={guardianPhone} onChange={event => setGuardianPhone(event.target.value)}/></label>
        </div>}
        {error && <p className="admin-form-error full" role="alert">{error}</p>}
        <div className="admin-form-actions full"><button type="button" className="admin-button secondary" onClick={onClose}>Cancelar</button>
          <button className="admin-button primary" disabled={busy || !classes.length}>{busy ? 'Convertendo…' : 'Confirmar matrícula'}</button></div>
      </form>
    </section>
  </div>
}
