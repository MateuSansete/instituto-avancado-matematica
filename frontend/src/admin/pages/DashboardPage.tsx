import { useEffect, useState } from 'react'
import { Activity, ArrowDownToLine, BookOpenCheck, CircleDollarSign, GraduationCap, Users } from 'lucide-react'
import { apiRequest } from '../../services/api'
import { apiError, currency } from '../types'

interface DashboardSummary {
  active_students_count: number
  active_enrollments_count: number
  classes_occupancy: {
    class_id: number
    class_name: string
    course_name: string
    enrolled_count: number
    max_students: number
    occupancy_rate: number
  }[]
  pending_pre_enrollments: number
  monthly_conversions: number
  expected_monthly_revenue: number | string
  collected_monthly_revenue: number | string
  overdue_invoices_count: number
  overdue_total_amount: number | string
  low_attendance_students: {
    class_id: number
    class_name: string
    enrollment_id: number
    student_id: number
    student_name: string
    present_count: number
    total_lessons: number
    attendance_rate: number
  }[]
}

const emptySummary: DashboardSummary = {
  active_students_count: 0,
  active_enrollments_count: 0,
  classes_occupancy: [],
  pending_pre_enrollments: 0,
  monthly_conversions: 0,
  expected_monthly_revenue: 0,
  collected_monthly_revenue: 0,
  overdue_invoices_count: 0,
  overdue_total_amount: 0,
  low_attendance_students: [],
}

export function DashboardPage() {
  const [summary, setSummary] = useState(emptySummary)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    setError('')
    try {
      setSummary(await apiRequest<DashboardSummary>('/dashboard/summary'))
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível carregar o painel.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [])

  const metrics = [
    {label: 'Alunos ativos', value: summary.active_students_count, icon: Users},
    {label: 'Matrículas ativas', value: summary.active_enrollments_count, icon: BookOpenCheck},
    {label: 'Pré-matrículas pendentes', value: summary.pending_pre_enrollments, icon: GraduationCap},
    {label: 'Conversões no mês', value: summary.monthly_conversions, icon: Activity},
  ]

  return <section className="admin-page">
    <div className="admin-page-heading">
      <div><p className="admin-eyebrow">Administração</p><h1>Visão geral</h1><p>Acompanhamento acadêmico e financeiro do mês.</p></div>
      <button className="admin-button secondary" onClick={() => void load()} disabled={loading}><ArrowDownToLine size={17}/>Atualizar</button>
    </div>
    {error && <p className="admin-alert error" role="alert">{error}</p>}
    {loading && <p className="admin-inline-status" role="status">Atualizando indicadores…</p>}
    <div className="admin-metric-grid">
      {metrics.map(({label, value, icon: Icon}) => <article className="admin-metric-card" key={label}>
        <span className="admin-metric-icon"><Icon size={20}/></span><span className="admin-metric-label">{label}</span><strong>{value}</strong>
      </article>)}
      <article className="admin-metric-card revenue"><span className="admin-metric-icon"><CircleDollarSign size={20}/></span>
        <span className="admin-metric-label">Receita do mês</span><strong>{currency(summary.expected_monthly_revenue)}</strong>
        <small>Prevista · recebida {currency(summary.collected_monthly_revenue)}</small>
      </article>
      <article className="admin-metric-card overdue"><span className="admin-metric-icon"><CircleDollarSign size={20}/></span>
        <span className="admin-metric-label">Inadimplência</span><strong>{summary.overdue_invoices_count} cobranças</strong>
        <small>{currency(summary.overdue_total_amount)} em aberto</small>
      </article>
    </div>
    <div className="admin-dashboard-grid">
      <section className="admin-panel">
        <div className="admin-panel-heading"><div><h2>Ocupação das turmas</h2><p>Alunos matriculados em relação à capacidade.</p></div></div>
        {summary.classes_occupancy.length ? <div className="admin-occupancy-list">
          {summary.classes_occupancy.map(item => <div className="admin-occupancy-row" key={item.class_id}>
            <div className="admin-occupancy-title"><div><strong>{item.class_name}</strong><span>{item.course_name}</span></div>
              <span>{item.enrolled_count} / {item.max_students}</span></div>
            <div className="admin-progress"><span style={{width: `${Math.min(100, Math.max(0, item.occupancy_rate))}%`}}/></div>
          </div>)}
        </div> : <p className="admin-empty">Nenhuma turma cadastrada.</p>}
      </section>
      <section className="admin-panel">
        <div className="admin-panel-heading"><div><h2>Atenção pedagógica</h2><p>Frequência abaixo de 75%, em turmas com ao menos três aulas.</p></div></div>
        {summary.low_attendance_students.length ? <ul className="admin-alert-list">
          {summary.low_attendance_students.map(student => <li key={student.enrollment_id}>
            <span className="admin-alert-dot"/><div><strong>{student.student_name}</strong><span>{student.class_name} · {student.present_count}/{student.total_lessons} presenças</span></div>
            <b>{student.attendance_rate.toFixed(1)}%</b>
          </li>)}
        </ul> : <p className="admin-empty">Nenhum alerta de frequência no momento.</p>}
      </section>
    </div>
  </section>
}
