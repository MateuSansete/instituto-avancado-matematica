import { FormEvent, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, GraduationCap, MapPin, MessageCircle, Phone } from 'lucide-react'
import { usePublicCourses } from '../services/education'
import { Contact } from '../components/Contact'
import { Surface } from '../components/Surface'
import { AdminNote } from '../components/Layout'
import { contactConfig, whatsappHref } from '../data/config'
import { courseAudiences, learningApproach } from '../data/catalog'

export function Home() {
  const { courses, loading, error } = usePublicCourses()
  const navigate = useNavigate()
  const [goal, setGoal] = useState('')
  function consult(event: FormEvent) {
    event.preventDefault()
    navigate('/turmas' + (goal ? '?curso=' + goal : ''))
  }
  return <>
    <section className="hero"><div className="container-shell hero-inner">
      <div className="hero-copy"><div className="since">{contactConfig.classification}</div>
        <h1>Matemática com acompanhamento para avançar com confiança</h1>
        <p className="hero-educator">{contactConfig.institution} · Prof. Dr. Victor Cardoso</p>
        <p className="hero-description">Para pais, mães e responsáveis: acompanhamento individualizado para superar lacunas na base, melhorar o desempenho nas provas escolares e construir segurança para o PAS, o ENEM e os vestibulares.</p>
        <p className="hero-location"><MapPin size={18}/>{contactConfig.attendanceFormats.join(' · ')}</p>
        <a className="hero-contact" href={'tel:' + contactConfig.phoneLink}><Phone size={16}/>{contactConfig.phone}</a>
        <div className="actions"><Link className="btn light" to="/pre-matricula">Agende já</Link>
          <Link className="btn outline-light" to="/cursos">Conhecer os cursos</Link>
          <a className="btn outline-light" target="_blank" rel="noreferrer" href={whatsappHref()}><MessageCircle size={20}/>Falar no WhatsApp</a></div>
      </div>
      <Surface/>
    </div></section>
    <div className="container-shell home-preview">
      <div className="preview-grid"><section className="panel preview-courses">
        <div className="section-line"><h2>Cursos</h2><Link className="text-link" to="/cursos">Ver todos</Link></div>
        {loading && <p role="status">Carregando cursos…</p>}
        {error && <p role="alert">{error}</p>}
        <div className="course-tiles">{courses.map(c => <Link to={'/cursos/' + c.id} key={c.id}>
          <img src={'/imagens/' + c.id + '.webp'} alt={c.imageAlt} width="200" height="132"/>
          <div><h3>{c.name}</h3><span>{courseAudiences[c.id] ?? c.category}</span></div></Link>)}</div>
      </section>
      <section className="panel finder"><h2><GraduationCap aria-hidden="true"/>Encontre sua turma</h2>
        <p>Escolha seu objetivo e consulte as turmas disponíveis.</p>
        <form onSubmit={consult}><label className="sr-only" htmlFor="objetivo">Selecione seu objetivo</label>
          <select id="objetivo" value={goal} onChange={e => setGoal(e.target.value)}><option value="">Selecione seu objetivo</option>
            {courses.map(c => <option key={c.id} value={c.id}>{c.goal}</option>)}</select>
          <button className="btn primary">Consultar turmas</button></form>
      </section></div>
      <div className="preview-foot"><span>Presencial na R. das Paineiras · Remoto · Online ao vivo</span><AdminNote/></div>
    </div>
    <section id="instituto" tabIndex={-1} className="about-section"><div className="container-shell info-grid">
      <div><h2>O Instituto</h2><p className="lead">O Instituto Avançado de Matemática é uma escola particular dedicada ao reforço escolar especializado do Fundamental I e II ao Ensino Médio, além da preparação para PAS, ENEM e vestibulares.</p>
        <p>O acompanhamento ajuda o estudante a recuperar conteúdos acumulados, compreender melhor a matemática e ganhar segurança para avaliações e provas de ingresso. O atendimento pode ser presencial na R. das Paineiras, remoto ou online ao vivo.</p>
        <Link className="text-link" to="/cursos">Consultar cursos <ArrowRight size={18}/></Link></div>
      <div><h2>Como funciona o acompanhamento</h2>
        <div className="method-grid">{learningApproach.map((item, index) => <article className="method-card" key={item.title}>
          <span className="method-index">0{index + 1}</span><h3>{item.title}</h3><p>{item.description}</p>
        </article>)}</div>
      </div>
    </div></section>
    <Contact/>
    <section className="closing-cta"><div className="container-shell closing-cta-inner">
      <div><span>Instituto Avançado de Matemática</span><h2>Vamos planejar o próximo passo do estudante?</h2>
        <p>Converse com a equipe, conheça as turmas presenciais e online e agende um atendimento.</p></div>
      <div className="actions"><Link className="btn light" to="/pre-matricula">Agendar atendimento</Link>
        <a className="btn outline-light" target="_blank" rel="noreferrer" href={whatsappHref()}><MessageCircle size={20}/>Falar no WhatsApp · {contactConfig.phone}</a></div>
    </div></section>
  </>
}
