import { useEffect, useRef, useState } from 'react'
import { Link, Outlet, useLocation } from 'react-router-dom'
import { Menu, X } from 'lucide-react'
import { education, usePublicCourses } from '../services/education'
import { contactConfig, whatsappHref } from '../data/config'

const navigation = [
  { to: '/', label: 'Início' }, { to: '/#instituto', label: 'O Instituto' },
  { to: '/cursos', label: 'Cursos' }, { to: '/#contato', label: 'Contato' },
]

function Brand() {
  return <Link className="brand" to="/" aria-label="Instituto Avançado de Matemática — início">
    <img src="/imagens/simbolo.png" width="64" height="64" alt=""/>
    <span className="brand-copy"><span>Instituto Avançado<br/>de Matemática</span>
      <small>{contactConfig.classification} · {contactConfig.location}</small></span>
  </Link>
}

export function AdminNote() {
  return <details className="admin-note">
    <summary>Equipe IAM</summary>
    <p>Área interna para administração acadêmica e acompanhamento das turmas.</p>
  </details>
}

export function Layout() {
  const { pathname, hash, key } = useLocation()
  const { courses } = usePublicCourses()
  const [open, setOpen] = useState(false)
  const trigger = useRef<HTMLButtonElement>(null)
  const main = useRef<HTMLElement>(null)
  const previous = useRef(key)
  useEffect(() => {
    setOpen(false)
    const target = hash ? document.getElementById(hash.slice(1)) : null
    if (target) {
      target.scrollIntoView()
      target.focus({ preventScroll: true })
    } else {
      window.scrollTo(0, 0)
      if (previous.current !== key) main.current?.focus({ preventScroll: true })
    }
    previous.current = key
    const title = pathname === '/cursos' ? 'Cursos' : pathname === '/turmas' ? 'Turmas' :
      pathname === '/pre-matricula' ? 'Pré-matrícula' : education.findCourse(pathname.split('/')[2], courses)?.name
    document.title = (title ? title + ' | ' : '') + contactConfig.institution
  }, [key, hash, pathname, courses])
  return <>
    <a href="#principal" className="skip">Pular para o conteúdo</a>
    <header className="header" onKeyDown={event => {
      if (event.key === 'Escape' && open) { setOpen(false); trigger.current?.focus() }
    }}>
      <div className="container-shell header-inner"><Brand/>
        <button ref={trigger} className="menu-toggle" aria-label={open ? 'Fechar menu' : 'Abrir menu'} aria-expanded={open} aria-controls="menu-principal" onClick={() => setOpen(!open)}>{open ? <X/> : <Menu/>}</button>
        <nav id="menu-principal" className={'main-nav' + (open ? ' open' : '')} aria-label="Navegação principal">
          {navigation.map(({to,label}) => {
            const active = to === pathname + hash || (to === '/cursos' && pathname.startsWith('/cursos/'))
            return <Link key={to} to={to} className={active ? 'active' : ''} aria-current={active ? 'page' : undefined} onClick={() => setOpen(false)}>{label}</Link>
          })}
          <a href={whatsappHref()} target="_blank" rel="noreferrer">Falar no WhatsApp</a>
          <Link className="btn primary" to="/pre-matricula">Agende já</Link>
        </nav>
      </div>
    </header>
    <main id="principal" ref={main} tabIndex={-1}><Outlet/></main>
    <footer><div className="container-shell footer-grid"><Brand/>
      <div><h2>Navegação</h2>{navigation.map(item => <Link key={item.to} to={item.to}>{item.label}</Link>)}</div>
      <div><h2>Cursos</h2>{courses.map(course => <Link key={course.id} to={'/cursos/' + course.id}>{course.name}</Link>)}</div>
      <div><h2>Atendimento</h2><p>{contactConfig.classification}</p>
        <p>{contactConfig.attendanceFormats.join(' · ')}</p>
        <a href={'tel:' + contactConfig.phoneLink}>{contactConfig.phone}</a>
        <a href={whatsappHref()} target="_blank" rel="noreferrer">Falar no WhatsApp</a>
        <Link to="/turmas">Consultar turmas</Link><Link to="/admin/login">Acesso administrativo</Link><AdminNote/></div>
    </div><div className="container-shell footer-note">{contactConfig.institution} · {contactConfig.location}</div></footer>
  </>
}
