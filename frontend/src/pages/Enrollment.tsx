import { FormEvent, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { CircleCheck, LoaderCircle, MessageCircle } from 'lucide-react'
import { education, usePublicCourses, type Enrollment } from '../services/education'
import { PageFrame } from '../components/PageFrame'
import { contactConfig, whatsappHref } from '../data/config'

export default function EnrollmentPage() {
  const [params] = useSearchParams()
  const { courses, loading, error: coursesError } = usePublicCourses()
  const [data, setData] = useState<Enrollment>(() => ({
    fullName: '', email: '', phone: '', notes: '', courseId: '', groupId: '',
  }))
  const [initialized, setInitialized] = useState(false)
  const [confirmed, setConfirmed] = useState(false)
  const [errors, setErrors] = useState<Partial<Record<keyof Enrollment | 'confirmation', string>>>({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const [saved, setSaved] = useState(false)
  const [preEnrollmentId, setPreEnrollmentId] = useState<number | null>(null)
  const course = education.findCourse(data.courseId, courses)

  useEffect(() => {
    if (loading || coursesError || initialized) return
    const initialCourse = education.findCourse(params.get('curso'), courses)
    const initialGroup = initialCourse?.groups.find(group => group.id === params.get('turma'))
    setData(current => ({
      ...current,
      courseId: initialCourse?.id || '',
      groupId: initialGroup?.id || '',
    }))
    setInitialized(true)
  }, [courses, coursesError, initialized, loading, params])
  function update(key: keyof Enrollment, value: string) {
    setData(old => ({ ...old, [key]: value, ...(key === 'courseId' ? { groupId: '' } : {}) }))
    setErrors(old => ({ ...old, [key]: undefined }))
    setFailure('')
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || saved) return
    const next: typeof errors = {}
    if (data.fullName.trim().split(/\s+/).length < 2) next.fullName = 'Informe nome e sobrenome.'
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email.trim())) next.email = 'Informe um e-mail válido.'
    if (!/^[+\d ()-]+$/.test(data.phone) || !/^\d{10,15}$/.test(data.phone.replace(/\D/g, ''))) next.phone = 'Informe um telefone com DDD, de 10 a 15 dígitos.'
    if (!course) next.courseId = 'Selecione um curso.'
    if (data.groupId && !course?.groups.some(g => g.id === data.groupId)) next.groupId = 'Selecione uma turma válida para o curso.'
    if (!confirmed) next.confirmation = 'Confirme que os dados informados estão corretos.'
    setErrors(next)
    const first = Object.keys(next)[0]
    if (first) { document.getElementById(first)?.focus(); return }
    setBusy(true)
    setFailure('')
    try {
      const result = await education.register({
        ...data,
        fullName: data.fullName.trim(),
        email: data.email.trim(),
        phone: data.phone.trim(),
        notes: data.notes.trim(),
      }, courses)
      setPreEnrollmentId(result.id)
      setSaved(true)
    } catch (error) {
      setFailure(error instanceof Error ? error.message : 'Não foi possível enviar a pré-matrícula. Tente novamente.')
    } finally { setBusy(false) }
  }
  const inputProps = (key: keyof Enrollment) => ({
    id: key, value: data[key], 'aria-invalid': !!errors[key],
    'aria-describedby': errors[key] ? key + '-erro' : undefined,
    onChange: (event: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => update(key, event.target.value),
  })
  const error = (key: keyof typeof errors) => errors[key] && <small id={key + '-erro'} className="field-error">{errors[key]}</small>

  return <PageFrame title="Pré-matrícula" parent={{to: '/turmas', label: 'Turmas'}} description="Pais, mães e estudantes: agende sua avaliação ou garanta sua vaga em uma de nossas turmas presenciais ou online.">
    {loading && <p role="status">Carregando cursos e turmas…</p>}
    {coursesError && <p role="alert" className="field-error">{coursesError}</p>}
    <section className="panel enrollment-welcome">
      <div><h2>Vamos entender o que o estudante precisa?</h2>
        <p>Conte seu objetivo e nossa equipe poderá orientar sobre reforço escolar, preparação para provas e formatos de atendimento.</p></div>
      <div className="actions"><a className="btn primary" href="#formulario">Agendar avaliação</a>
        <a className="btn secondary" target="_blank" rel="noreferrer" href={whatsappHref()}><MessageCircle size={18}/>Falar no WhatsApp · {contactConfig.phone}</a></div>
    </section>
    {saved ? <div className="panel success" role="status"><CircleCheck size={36}/><h2>Pré-matrícula enviada com sucesso</h2>
      <p>{course?.name}{data.groupId ? ' · ' + course?.groups.find(g => g.id === data.groupId)?.name : ' · Turma a combinar'}</p>
      <p>Recebemos sua solicitação. A equipe do Instituto entrará em contato para conversar sobre os próximos passos.</p>
      {preEnrollmentId !== null && <p>Número da solicitação: {preEnrollmentId}</p>}
      <Link className="btn primary" to="/turmas">Voltar às turmas</Link></div> :
    <form id="formulario" className="panel enrollment" noValidate onSubmit={submit} aria-busy={busy}>
      <div className="form-grid">
        <label className="full">Nome completo<input required maxLength={150} autoComplete="name" {...inputProps('fullName')}/>{error('fullName')}</label>
        <label>E-mail<input type="email" required maxLength={150} autoComplete="email" {...inputProps('email')}/>{error('email')}</label>
        <label>Telefone com DDD<input type="tel" required maxLength={20} autoComplete="tel" {...inputProps('phone')}/>{error('phone')}</label>
        <label>Curso de interesse<select required disabled={loading || !!coursesError} {...inputProps('courseId')}><option value="">Selecione o curso</option>{courses.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>{error('courseId')}</label>
        <label>Turma<select disabled={!course || loading} {...inputProps('groupId')}><option value="">Sem preferência</option>{course?.groups.map(g => <option key={g.id} value={g.id}>{g.name} · {g.availableSpots} vagas</option>)}</select>{error('groupId')}</label>
        {data.groupId && <p className="full selected-time">{course?.groups.find(g => g.id === data.groupId)?.schedule}</p>}
        <label className="full">Observações (opcional)<textarea rows={3} maxLength={1000} {...inputProps('notes')}/></label>
      </div>
      <label className="check"><input required id="confirmation" type="checkbox" checked={confirmed} aria-invalid={!!errors.confirmation} aria-describedby={errors.confirmation ? 'confirmation-erro' : undefined} onChange={e => {setConfirmed(e.target.checked); setErrors(prev => ({...prev, confirmation: undefined}))}}/>Confirmo que os dados informados estão corretos.</label>{error('confirmation')}
      {failure && <p role="alert" className="field-error">{failure}</p>}
      <button className="btn primary" disabled={busy || loading || !!coursesError}>{busy && <LoaderCircle className="animate-spin" size={18}/>} {busy ? 'Enviando…' : 'Enviar solicitação'}</button>
    </form>}
  </PageFrame>
}
