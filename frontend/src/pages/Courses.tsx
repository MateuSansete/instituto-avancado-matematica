import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowRight, BookOpen, Clock3, Monitor, Search } from 'lucide-react'
import { education, usePublicCourses } from '../services/education'
import { Missing, PageFrame } from '../components/PageFrame'
import { courseAudiences, type Course } from '../data/catalog'
import { contactConfig, whatsappHref } from '../data/config'

const normalize = (value: string) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()

export function Catalog() {
  const [params, setParams] = useSearchParams()
  const { courses, loading, error } = usePublicCourses()
  const query = params.get('busca') || ''
  const category = params.get('categoria') || ''
  const filtered = courses.filter(c => (!category || category === c.category) &&
    normalize([c.name, courseAudiences[c.id] ?? '', c.description, ...c.syllabus].join(' ')).includes(normalize(query.trim())))
  function setFilter(key: string, value: string) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next, { replace: true })
  }
  return <PageFrame title="Cursos" description="Reforço escolar do Fundamental I e II ao Ensino Médio e preparação estratégica para PAS, ENEM e vestibulares.">
    {loading && <p role="status">Carregando cursos…</p>}
    {error && <p role="alert">{error}</p>}
    <div className="filters panel"><label>Pesquisar curso<span className="search-input"><Search size={19}/><input type="search" placeholder="Nome ou assunto" value={query} onChange={e => setFilter('busca', e.target.value)}/></span></label>
      <label>Categoria<select value={category} onChange={e => setFilter('categoria', e.target.value)}><option value="">Todas as categorias</option>
        {[...new Set(courses.map(c => c.category))].map(cat => <option key={cat}>{cat}</option>)}</select></label></div>
    <p className="result-count" role="status">{filtered.length} {filtered.length === 1 ? 'curso encontrado' : 'cursos encontrados'}</p>
    <div className="catalog-grid">{filtered.map(c => <article key={c.id} className="panel catalog-card">
      <img src={'/imagens/' + c.id + '.webp'} alt={c.imageAlt} width="200" height="132"/>
      <div className="catalog-copy"><span className="category">{courseAudiences[c.id] ?? c.category}</span><h2><Link to={'/cursos/' + c.id}>{c.name}</Link></h2>
        <p>{c.description}</p><span className="meta"><Monitor size={17}/>{c.modality}</span>
        <div className="card-actions">
          <Link className="btn primary compact" to={'/pre-matricula?curso=' + encodeURIComponent(c.id)}>Agende já</Link>
          <a className="btn secondary compact" target="_blank" rel="noreferrer" href={whatsappHref(`Olá! Tenho interesse em ${c.name}. Gostaria de agendar um atendimento e conhecer as turmas.`)}>Falar no WhatsApp</a>
          <Link className="text-link" to={'/cursos/' + c.id}>Ver detalhes <ArrowRight size={16}/></Link>
        </div>
      </div>
    </article>)}</div>
    {!filtered.length && <div className="panel empty"><h2>Nenhum curso encontrado</h2><p>Experimente outra palavra ou categoria.</p><button className="btn secondary" onClick={() => setParams({})}>Limpar filtros</button></div>}
  </PageFrame>
}

function GroupRows({ course }: { course: Course }) {
  return <ul className="group-list">{course.groups.map(g => <li key={g.id}><div><strong>{g.name}</strong><span className="meta"><Clock3 size={16}/>{g.schedule}</span></div>
    <span className="meta">{g.availableSpots} {g.availableSpots === 1 ? 'vaga disponível' : 'vagas disponíveis'}</span>
    <Link className="btn primary compact" to={'/pre-matricula?curso=' + course.id + '&turma=' + g.id}>Agendar atendimento</Link>
  </li>)}{!course.groups.length && <li>Não há turmas abertas neste momento.</li>}</ul>
}

export function CourseDetail() {
  const { courses, loading, error } = usePublicCourses()
  const c = education.findCourse(useParams().id, courses)
  if (loading) return <PageFrame title="Cursos" description="Carregando as informações do curso."><p role="status">Carregando curso…</p></PageFrame>
  if (error) return <PageFrame title="Cursos" description="Não foi possível carregar as informações do curso."><p role="alert">{error}</p></PageFrame>
  if (!c) return <Missing/>
  return <PageFrame title={c.name} description={c.description + ' Atendimento presencial na ' + contactConfig.location + ', remoto ou online ao vivo.'} parent={{ label: 'Cursos', to: '/cursos' }}>
    <div className="detail-grid">
      <section className="panel detail-panel"><h2><BookOpen/>Conteúdo programático</h2><ol className="syllabus">{c.syllabus.map(item => <li key={item}>{item}</li>)}</ol></section>
      <aside className="panel detail-panel"><span className="category">{courseAudiences[c.id] ?? c.category}</span><h2>Modalidade</h2><p className="meta"><Monitor size={18}/>{c.modality}</p>
        <Link className="btn primary" to={'/pre-matricula?curso=' + encodeURIComponent(c.id)}>Agende já</Link>
        <a className="text-link" href="#horarios">Consultar horários <ArrowRight size={17}/></a></aside>
    </div>
    <section id="horarios" className="panel schedule-block" tabIndex={-1}><h2>Turmas e horários</h2><p>Consulte as vagas disponíveis e solicite sua pré-matrícula.</p><GroupRows course={c}/></section>
  </PageFrame>
}

export function Groups() {
  const [params, setParams] = useSearchParams()
  const { courses, loading, error } = usePublicCourses()
  const selected = params.get('curso') || ''
  const filtered = courses.filter(c => !selected || c.id === selected)
  return <PageFrame title="Encontre sua turma" description={`Turmas presenciais na ${contactConfig.location} e aulas online ao vivo. Consulte horários e vagas disponíveis.`}>
    {loading && <p role="status">Carregando turmas…</p>}
    {error && <p role="alert">{error}</p>}
    <div className="panel filters group-filter"><label>Objetivo<select value={selected} onChange={e => setParams(e.target.value ? {curso: e.target.value} : {})}>
      <option value="">Todos os objetivos</option>{courses.map(c => <option key={c.id} value={c.id}>{c.goal}</option>)}
      {selected && !filtered.length && <option value={selected}>Objetivo indisponível</option>}
    </select></label></div>
    {filtered.map(c => <section className="panel schedule-block" key={c.id}><div className="section-line"><h2><Link to={'/cursos/' + c.id}>{c.name}</Link></h2><span className="meta"><Monitor size={16}/>{c.modality}</span></div><GroupRows course={c}/></section>)}
    {!filtered.length && <div className="panel empty"><p>Nenhuma turma encontrada para este objetivo.</p><button className="text-link" onClick={() => setParams({})}>Ver todas as turmas</button></div>}
  </PageFrame>
}
