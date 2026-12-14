import { useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import {
  BookOpen,
  ChartNoAxesCombined,
  ClipboardList,
  CreditCard,
  GraduationCap,
  LogOut,
  Menu,
  Users,
  X,
} from 'lucide-react'
import { useAuth } from './AuthContext'

const links = [
  { to: '/admin', label: 'Visão geral', icon: ChartNoAxesCombined, roles: ['ADMIN'] },
  { to: '/admin/pre-matriculas', label: 'Pré-matrículas', icon: ClipboardList, roles: ['ADMIN'] },
  { to: '/admin/academico', label: 'Cursos e turmas', icon: BookOpen, roles: ['ADMIN', 'TEACHER'] },
  { to: '/admin/alunos', label: 'Alunos e matrículas', icon: Users, roles: ['ADMIN'] },
  { to: '/admin/financeiro', label: 'Financeiro', icon: CreditCard, roles: ['ADMIN'] },
  { to: '/admin/frequencia', label: 'Frequência', icon: GraduationCap, roles: ['ADMIN', 'TEACHER'] },
]

export function AdminLayout() {
  const { user, logout } = useAuth()
  const [open, setOpen] = useState(false)
  if (!user) return null

  return <div className="iam-admin">
    <button className="admin-mobile-toggle" aria-label={open ? 'Fechar menu' : 'Abrir menu'} onClick={() => setOpen(!open)}>
      {open ? <X size={21}/> : <Menu size={21}/>}
    </button>
    {open && <button className="admin-sidebar-scrim" aria-label="Fechar menu" onClick={() => setOpen(false)}/>}
    <aside className={'admin-sidebar' + (open ? ' is-open' : '')}>
      <Link to="/" className="admin-brand" onClick={() => setOpen(false)}>
        <img src="/imagens/simbolo.png" alt="" width="44" height="44"/>
        <span>Instituto Avançado<br/>de Matemática</span>
      </Link>
      <div className="admin-user">
        <span className="admin-avatar">{user.full_name.trim().charAt(0).toUpperCase()}</span>
        <div><strong>{user.full_name}</strong><span>{user.role === 'ADMIN' ? 'Administrador' : 'Professor'}</span></div>
      </div>
      <nav className="admin-nav" aria-label="Navegação administrativa">
        {links.filter(link => link.roles.includes(user.role)).map(({to, label, icon: Icon}) =>
          <NavLink key={to} to={to} end={to === '/admin'} onClick={() => setOpen(false)}>
            <Icon size={19}/><span>{label}</span>
          </NavLink>,
        )}
      </nav>
      <div className="admin-sidebar-bottom">
        <Link to="/" onClick={() => setOpen(false)}>Voltar ao site</Link>
        <button type="button" onClick={() => { logout(); setOpen(false) }}><LogOut size={18}/>Sair</button>
      </div>
    </aside>
    <main className="admin-main">
      <header className="admin-topbar"><span>Instituto Avançado de Matemática</span><span>{user.role === 'ADMIN' ? 'Área administrativa' : 'Área do professor'}</span></header>
      <div className="admin-content"><Outlet/></div>
    </main>
  </div>
}
