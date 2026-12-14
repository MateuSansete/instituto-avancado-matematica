import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'

export function PageFrame({ title, description, parent, children }: {
  title: string; description?: string; parent?: { to: string; label: string }; children: ReactNode
}) {
  return <div className="container-shell page">
    <nav aria-label="Caminho de navegação" className="crumb"><Link to="/">Início</Link><ChevronRight/>
      {parent && <><Link to={parent.to}>{parent.label}</Link><ChevronRight/></>}<span aria-current="page">{title}</span>
    </nav>
    <header className="page-heading"><h1>{title}</h1>{description && <p>{description}</p>}</header>
    {children}
  </div>
}

export function Missing() {
  return <PageFrame title="Página não encontrada"><Link className="btn primary" to="/">Voltar ao início</Link></PageFrame>
}
