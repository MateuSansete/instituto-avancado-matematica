import { FormEvent, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, BookOpen, GraduationCap, MessageCircle } from 'lucide-react'
import { usePublicCourses } from '../services/education'
import { Contact } from '../components/Contact'
import { Surface } from '../components/Surface'
import { AdminNote } from '../components/Layout'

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
      <div className="hero-copy"><div className="since">Desde 2018</div>
        <h1>Instituto Avançado<br/>de Matemática</h1><p>Prof. Dr. Victor Cardoso</p>
        <div className="actions"><Link className="btn light" to="/cursos">Conhecer os cursos</Link>
          <Link className="btn outline-light" to="/#contato"><MessageCircle size={23}/>WhatsApp</Link></div>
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
          <h3>{c.name}</h3></Link>)}</div>
      </section>
      <section className="panel finder"><h2><GraduationCap aria-hidden="true"/>Encontre sua turma</h2>
        <p>Escolha seu objetivo e consulte as turmas disponíveis.</p>
        <form onSubmit={consult}><label className="sr-only" htmlFor="objetivo">Selecione seu objetivo</label>
          <select id="objetivo" value={goal} onChange={e => setGoal(e.target.value)}><option value="">Selecione seu objetivo</option>
            {courses.map(c => <option key={c.id} value={c.id}>{c.goal}</option>)}</select>
          <button className="btn primary">Consultar turmas</button></form>
      </section></div>
      <div className="preview-foot"><span>Projeto de portfólio · Turmas de demonstração</span><AdminNote/></div>
    </div>
    <section id="instituto" tabIndex={-1} className="about-section"><div className="container-shell info-grid">
      <div><h2>O Instituto</h2><p className="lead">O Instituto Avançado de Matemática reúne cursos de fundamentos, preparação para vestibulares e cálculo com o Prof. Dr. Victor Cardoso.</p>
        <Link className="text-link" to="/cursos">Consultar cursos <ArrowRight size={18}/></Link></div>
      <div className="method"><h3><BookOpen/>Metodologia ilustrativa</h3>
        <p>Cada tema parte de uma pergunta matemática. A explicação dos conceitos orienta a resolução de exemplos, seguida de exercícios para praticar e revisar o raciocínio.</p></div>
    </div></section>
    <Contact/>
  </>
}
