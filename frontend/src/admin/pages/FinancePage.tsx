import { FormEvent, useEffect, useState } from 'react'
import { Banknote, CalendarPlus, Check, CircleX, RefreshCw, X } from 'lucide-react'
import { apiRequest } from '../../services/api'
import { apiError, currency, currentMonth, dateLabel } from '../types'
import type { InvoiceRecord, PaymentRecord } from '../types'

const paymentMethods = [
  {value: 'PIX', label: 'PIX'}, {value: 'CREDIT_CARD', label: 'Cartão de crédito'},
  {value: 'DEBIT_CARD', label: 'Cartão de débito'}, {value: 'CASH', label: 'Dinheiro'},
  {value: 'TRANSFER', label: 'Transferência'},
]

const invoiceStatusLabels: Record<string, string> = {
  PAID: 'Paga', PENDING: 'Pendente', OVERDUE: 'Vencida', CANCELLED: 'Cancelada',
}

function localToday(): string {
  const today = new Date()
  return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
}

export function FinancePage() {
  const [month, setMonth] = useState(currentMonth())
  const [status, setStatus] = useState('')
  const [overdueOnly, setOverdueOnly] = useState(false)
  const [invoices, setInvoices] = useState<InvoiceRecord[]>([])
  const [payments, setPayments] = useState<PaymentRecord[]>([])
  const [selected, setSelected] = useState<InvoiceRecord | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)

  async function load() {
    setLoading(true)
    setError('')
    const query = new URLSearchParams({reference_month: month})
    if (status) query.set('status', status)
    if (overdueOnly) query.set('overdue_only', 'true')
    try {
      const [invoiceItems, paymentItems] = await Promise.all([
        apiRequest<InvoiceRecord[]>(`/invoices?${query}`),
        apiRequest<PaymentRecord[]>('/payments'),
      ])
      setInvoices(invoiceItems)
      setPayments(paymentItems)
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível carregar os dados financeiros.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [month, status, overdueOnly])

  async function generate() {
    setGenerating(true)
    setError('')
    setNotice('')
    try {
      const result = await apiRequest<{created_count: number; skipped_count: number}>('/invoices/generate', {
        method: 'POST', body: JSON.stringify({reference_month: month}),
      })
      setNotice(`${result.created_count} mensalidades geradas; ${result.skipped_count} já existiam.`)
      await load()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível gerar as mensalidades.'))
    } finally {
      setGenerating(false)
    }
  }

  async function cancel(invoice: InvoiceRecord) {
    if (!window.confirm(`Cancelar a mensalidade #${invoice.id}?`)) return
    setError('')
    try {
      await apiRequest(`/invoices/${invoice.id}/cancel`, {method: 'PATCH'})
      await load()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível cancelar a mensalidade.'))
    }
  }

  return <section className="admin-page">
    <div className="admin-page-heading">
      <div><p className="admin-eyebrow">Gestão financeira</p><h1>Mensalidades</h1><p>Gere cobranças e registre pagamentos recebidos.</p></div>
      <button className="admin-button primary" onClick={() => void generate()} disabled={generating}><CalendarPlus size={17}/>{generating ? 'Gerando…' : 'Gerar mensalidades'}</button>
    </div>
    {notice && <p className="admin-alert success" role="status">{notice}</p>}
    {error && <p className="admin-alert error" role="alert">{error}</p>}
    <div className="admin-toolbar finance-toolbar">
      <label>Mês de referência<input type="month" value={month} onChange={event => setMonth(event.target.value)}/></label>
      <label>Status<select value={status} onChange={event => setStatus(event.target.value)}><option value="">Todos</option>
        <option value="PENDING">Pendente</option><option value="PAID">Paga</option><option value="CANCELLED">Cancelada</option></select></label>
      <label className="admin-check"><input type="checkbox" checked={overdueOnly} onChange={event => setOverdueOnly(event.target.checked)}/>Somente vencidas</label>
      <button className="admin-button secondary" onClick={() => void load()} disabled={loading}><RefreshCw size={16}/>Atualizar</button>
    </div>
    <section className="admin-panel admin-table-panel">
      <div className="admin-panel-heading"><div><h2>Mensalidades</h2><p>{invoices.length} registros no período</p></div></div>
      {loading ? <p role="status" className="admin-inline-status">Carregando mensalidades…</p> :
        <div className="admin-table-scroll"><table className="admin-table"><thead><tr><th>Mensalidade</th><th>Matrícula</th><th>Referência</th><th>Vencimento</th><th>Valor líquido</th><th>Status</th><th>Ações</th></tr></thead>
          <tbody>{invoices.map(invoice => <tr key={invoice.id}>
            <td>#{invoice.id}</td><td>#{invoice.enrollment_id}</td><td>{invoice.reference_month}</td><td>{dateLabel(invoice.due_date)}</td>
            <td>{currency(Number(invoice.amount) - Number(invoice.discount))}</td>
            <td><span className={`admin-badge status-${invoice.effective_status.toLowerCase()}`}>{invoiceStatusLabels[invoice.effective_status]}</span></td>
            <td><div className="admin-table-actions">
              {invoice.status === 'PENDING' && <><button className="admin-icon-button" aria-label={`Registrar pagamento da mensalidade ${invoice.id}`} title="Registrar pagamento" onClick={() => setSelected(invoice)}><Banknote size={18}/></button>
                <button className="admin-icon-button danger" aria-label={`Cancelar mensalidade ${invoice.id}`} title="Cancelar mensalidade" onClick={() => void cancel(invoice)}><CircleX size={18}/></button></>}
              {invoice.status === 'PAID' && <Check size={18} className="admin-paid-icon"/>}
            </div></td>
          </tr>)}</tbody>
        </table>{!invoices.length && <p className="admin-empty">Nenhuma mensalidade neste período.</p>}</div>}
    </section>
    <section className="admin-panel admin-table-panel">
      <div className="admin-panel-heading"><div><h2>Pagamentos recentes</h2><p>Registros de baixa financeira.</p></div></div>
      <div className="admin-table-scroll"><table className="admin-table"><thead><tr><th>Pagamento</th><th>Mensalidade</th><th>Data</th><th>Forma</th><th>Valor</th></tr></thead>
        <tbody>{payments.slice(0, 8).map(payment => <tr key={payment.id}><td>#{payment.id}</td><td>#{payment.invoice_id}</td><td>{dateLabel(payment.payment_date)}</td>
          <td>{paymentMethods.find(method => method.value === payment.payment_method)?.label || payment.payment_method}</td><td>{currency(payment.paid_amount)}</td></tr>)}</tbody>
      </table>{!payments.length && <p className="admin-empty">Nenhum pagamento registrado.</p>}</div>
    </section>
    {selected && <PaymentPanel invoice={selected} onClose={() => setSelected(null)} onSaved={() => {setSelected(null); void load()}}/>}
  </section>
}

function PaymentPanel({invoice, onClose, onSaved}: {invoice: InvoiceRecord; onClose: () => void; onSaved: () => void}) {
  const [amount, setAmount] = useState((Number(invoice.amount) - Number(invoice.discount)).toFixed(2))
  const [paymentDate, setPaymentDate] = useState(localToday())
  const [method, setMethod] = useState('PIX')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await apiRequest(`/invoices/${invoice.id}/payments`, {
        method: 'POST',
        body: JSON.stringify({paid_amount: Number(amount), payment_date: paymentDate, payment_method: method}),
      })
      onSaved()
    } catch (reason) {
      setError(apiError(reason, 'Não foi possível registrar o pagamento.'))
    } finally {
      setBusy(false)
    }
  }

  return <div className="admin-modal-backdrop" onMouseDown={event => {if (event.target === event.currentTarget) onClose()}}>
    <section className="admin-modal" role="dialog" aria-modal="true" aria-labelledby="payment-heading">
      <div className="admin-modal-heading"><div><p className="admin-eyebrow">Mensalidade #{invoice.id}</p><h2 id="payment-heading">Registrar pagamento</h2></div>
        <button className="admin-icon-button" aria-label="Fechar" onClick={onClose}><X size={20}/></button></div>
      <p className="admin-muted">Valor líquido: <strong>{currency(Number(invoice.amount) - Number(invoice.discount))}</strong></p>
      <form className="admin-form" onSubmit={submit}>
        <label>Valor recebido<input required type="number" min="0.01" step="0.01" value={amount} onChange={event => setAmount(event.target.value)}/></label>
        <label>Data do pagamento<input required type="date" value={paymentDate} onChange={event => setPaymentDate(event.target.value)}/></label>
        <label className="full">Forma de pagamento<select value={method} onChange={event => setMethod(event.target.value)}>{paymentMethods.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}</select></label>
        {error && <p className="admin-form-error full" role="alert">{error}</p>}
        <div className="admin-form-actions full"><button type="button" className="admin-button secondary" onClick={onClose}>Cancelar</button>
          <button className="admin-button primary" disabled={busy}>{busy ? 'Registrando…' : 'Confirmar pagamento'}</button></div>
      </form>
    </section>
  </div>
}
