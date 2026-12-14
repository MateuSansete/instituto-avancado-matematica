import { FormEvent, useEffect, useMemo, useState } from 'react'
import { BookOpenCheck, ClipboardCheck, RefreshCw, UserCheck, UserX } from 'lucide-react'
import { apiRequest } from '../../services/api'
import { useAuth } from '../AuthContext'
import { apiError, dateLabel } from '../types'
import type { AttendanceSummary, ClassRecord, EnrollmentRecord, LessonRecord, StudentRecord } from '../types'

interface AttendanceRow {
  enrollment_id: number
  student_id: number
  student_name: string
}

interface AttendanceEntry {
  enrollment_id: number
  present: boolean
  justification: string
}

function localToday(): string {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
}

export function AttendancePage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'ADMIN'
  const [classes, setClasses] = useState<ClassRecord[]>([])
  const [classId, setClassId] = useState('')
  const [summary, setSummary] = useState<AttendanceSummary | null>(null)
  const [lessons, setLessons] = useState<LessonRecord[]>([])
  const [students, setStudents] = useState<AttendanceRow[]>([])
  const [attendance, setAttendance] = useState<AttendanceEntry[]>([])
  const [lessonDate, setLessonDate] = useState(localToday())
  const [topic, setTopic] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loadingClasses, setLoadingClasses] = useState(true)
  const [loadingClassData, setLoadingClassData] = useState(false)
  const [saving, setSaving] = useState(false)

  async function loadClasses() {
    setLoadingClasses(true)
    setError('')
    try {
      const items = await apiRequest<ClassRecord[]>('/classes')
      setClasses(items.filter(item => item.status === 'OPEN' || item.status === 'IN_PROGRESS'))
      setClassId(current => current || String(items.find(item => item.status === 'OPEN' || item.status === 'IN_PROGRESS')?.id || ''))
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível carregar as turmas.'))
    } finally {
      setLoadingClasses(false)
    }
  }

  useEffect(() => { void loadClasses() }, [])

  async function loadClassData(id: string) {
    if (!id) {
      setSummary(null)
      setLessons([])
      setStudents([])
      setAttendance([])
      return
    }
    setLoadingClassData(true)
    setError('')
    try {
      const [summaryData, lessonItems] = await Promise.all([
        apiRequest<AttendanceSummary>(`/classes/${id}/attendance-summary`),
        apiRequest<LessonRecord[]>(`/classes/${id}/lessons`),
      ])
      setSummary(summaryData)
      setLessons(lessonItems)
      let rows: AttendanceRow[]
      if (isAdmin) {
        const [enrollments, studentItems] = await Promise.all([
          apiRequest<EnrollmentRecord[]>(`/enrollments?class_id=${id}&status=ACTIVE`),
          apiRequest<StudentRecord[]>('/students?is_active=true'),
        ])
        const studentMap = new Map(studentItems.map(student => [student.id, student.full_name]))
        rows = enrollments.map(enrollment => ({
          enrollment_id: enrollment.id,
          student_id: enrollment.student_id,
          student_name: studentMap.get(enrollment.student_id) || `Aluno #${enrollment.student_id}`,
        }))
      } else {
        rows = summaryData.students.map(student => ({
          enrollment_id: student.enrollment_id,
          student_id: student.student_id,
          student_name: student.student_name,
        }))
      }
      setStudents(rows)
      setAttendance(rows.map(student => ({enrollment_id: student.enrollment_id, present: true, justification: ''})))
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível carregar a chamada da turma.'))
    } finally {
      setLoadingClassData(false)
    }
  }

  useEffect(() => { void loadClassData(classId) }, [classId, isAdmin])

  const classMap = useMemo(() => new Map(classes.map(item => [String(item.id), item])), [classes])
  function updateAttendance(enrollmentId: number, patch: Partial<AttendanceEntry>) {
    setAttendance(current => current.map(item => item.enrollment_id === enrollmentId ? {...item, ...patch} : item))
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!classId || !topic.trim() || saving) return
    setSaving(true)
    setError('')
    setNotice('')
    try {
      await apiRequest(`/classes/${classId}/lessons`, {
        method: 'POST',
        body: JSON.stringify({
          lesson_date: lessonDate,
          topic: topic.trim(),
          attendances: attendance.map(item => ({
            enrollment_id: item.enrollment_id,
            present: item.present,
            justification: item.justification.trim() || null,
          })),
        }),
      })
      setNotice('Aula e chamada registradas.')
      setTopic('')
      await loadClassData(classId)
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível registrar a aula.'))
    } finally {
      setSaving(false)
    }
  }

  const selectedClass = classMap.get(classId)

  return <section className="admin-page">
    <div className="admin-page-heading">
      <div><p className="admin-eyebrow">Acompanhamento pedagógico</p><h1>Frequência</h1><p>Registre aulas e acompanhe a presença dos alunos.</p></div>
      <button className="admin-button secondary" onClick={() => void loadClasses()} disabled={loadingClasses}><RefreshCw size={17}/>Atualizar turmas</button>
    </div>
    {error && <p className="admin-alert error" role="alert">{error}</p>}
    {notice && <p className="admin-alert success" role="status">{notice}</p>}
    <div className="admin-toolbar"><label>Turma<select value={classId} onChange={event => setClassId(event.target.value)} disabled={loadingClasses}>
      <option value="">Selecione uma turma</option>{classes.map(item => <option value={item.id} key={item.id}>{item.name} · #{item.id}</option>)}
    </select></label>{selectedClass && <span className="admin-result-count">{selectedClass.status === 'IN_PROGRESS' ? 'Em andamento' : 'Aberta'}</span>}</div>
    {loadingClassData && <p role="status" className="admin-inline-status">Carregando diário da turma…</p>}
    {classId && !loadingClassData && <>
      {summary && <div className="admin-attendance-summary"><article><span>Aulas registradas</span><strong>{summary.total_lessons}</strong></article>
        <article><span>Alunos ativos</span><strong>{students.length}</strong></article>
        <article><span>Frequência média</span><strong>{summary.students.length ? `${(summary.students.reduce((sum, item) => sum + item.attendance_rate, 0) / summary.students.length).toFixed(1)}%` : '—'}</strong></article>
      </div>}
      <section className="admin-panel">
        <div className="admin-panel-heading"><div><h2>Registrar aula e chamada</h2><p>Informe o conteúdo e marque a presença dos alunos ativos.</p></div></div>
        <form className="admin-form attendance-form" onSubmit={submit}>
          <label>Data da aula<input required type="date" value={lessonDate} onChange={event => setLessonDate(event.target.value)}/></label>
          <label className="attendance-topic">Conteúdo ministrado<input required maxLength={200} value={topic} onChange={event => setTopic(event.target.value)} placeholder="Tema ou assunto da aula"/></label>
          <div className="admin-attendance-list full">
            {students.length ? students.map(student => {
              const entry = attendance.find(item => item.enrollment_id === student.enrollment_id)
              if (!entry) return null
              return <article className="admin-attendance-row" key={student.enrollment_id}>
                <div className="admin-attendance-person"><span className="admin-avatar small">{student.student_name.charAt(0).toUpperCase()}</span>
                  <div><strong>{student.student_name}</strong><span>Matrícula #{student.enrollment_id}</span></div></div>
                <label className="admin-presence-toggle"><input type="checkbox" checked={entry.present} onChange={event => updateAttendance(student.enrollment_id, {present: event.target.checked})}/>
                  {entry.present ? <><UserCheck size={17}/>Presente</> : <><UserX size={17}/>Falta</>}</label>
                {!entry.present && <input className="admin-justification" maxLength={255} aria-label={`Justificativa de ${student.student_name}`} placeholder="Justificativa (opcional)" value={entry.justification}
                  onChange={event => updateAttendance(student.enrollment_id, {justification: event.target.value})}/>}
              </article>
            }) : <p className="admin-empty">Não há matrículas ativas para esta turma.</p>}
          </div>
          <div className="admin-form-actions full"><button className="admin-button primary" disabled={saving || !students.length || !topic.trim()}><ClipboardCheck size={17}/>{saving ? 'Registrando…' : 'Salvar aula e chamada'}</button></div>
        </form>
      </section>
      <section className="admin-panel admin-table-panel">
        <div className="admin-panel-heading"><div><h2>Resumo de frequência</h2><p>Presenças registradas por aluno.</p></div></div>
        {summary?.students.length ? <div className="admin-table-scroll"><table className="admin-table"><thead><tr><th>Aluno</th><th>Presenças</th><th>Frequência</th></tr></thead>
          <tbody>{summary.students.map(student => <tr key={student.enrollment_id}><td>{student.student_name}</td><td>{student.present_count} / {summary.total_lessons}</td>
            <td><span className={`admin-badge ${student.attendance_rate < 75 ? 'status-overdue' : 'status-active'}`}>{student.attendance_rate.toFixed(1)}%</span></td></tr>)}</tbody>
        </table></div> : <p className="admin-empty">Ainda não há dados de frequência para exibir.</p>}
      </section>
      <section className="admin-panel admin-table-panel">
        <div className="admin-panel-heading"><div><h2>Histórico de aulas</h2><p>{lessons.length} registros nesta turma.</p></div></div>
        {lessons.length ? <div className="admin-lesson-list">{[...lessons].sort((a, b) => b.lesson_date.localeCompare(a.lesson_date)).map(lesson => {
          const presentCount = lesson.attendances.filter(item => item.present).length
          return <article key={lesson.id}><span className="admin-lesson-date">{dateLabel(lesson.lesson_date)}</span><div><strong>{lesson.topic}</strong><span>{presentCount} de {lesson.attendances.length} presentes</span></div><BookOpenCheck size={18}/></article>
        })}</div> : <p className="admin-empty">Nenhuma aula registrada.</p>}
      </section>
    </>}
    {!loadingClasses && !classes.length && <div className="admin-panel admin-empty">Nenhuma turma disponível para seu perfil.</div>}
  </section>
}
