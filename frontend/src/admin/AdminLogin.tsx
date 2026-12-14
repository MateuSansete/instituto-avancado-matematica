import { FormEvent, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, LockKeyhole } from 'lucide-react'
import { useAuth } from './AuthContext'

export function AdminLogin() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    try {
      await login(email.trim(), password)
      const requestedPath = (location.state as { from?: string } | null)?.from
      navigate(requestedPath && requestedPath !== '/admin'
        ? requestedPath
        : '/admin', { replace: true })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Não foi possível entrar. Verifique seus dados.')
    } finally {
      setBusy(false)
    }
  }

  return <main className="admin-auth-screen">
    <section className="admin-login-card">
      <Link to="/" className="admin-login-back"><ArrowLeft size={17}/>Voltar ao site</Link>
      <div className="admin-login-mark"><LockKeyhole size={23}/></div>
      <p className="admin-eyebrow">Instituto Avançado de Matemática</p>
      <h1>Acesso administrativo</h1>
      <p className="admin-muted">Entre com suas credenciais institucionais.</p>
      <form onSubmit={submit}>
        <label>E-mail<input required type="email" autoComplete="username" value={email} onChange={event => setEmail(event.target.value)}/></label>
        <label>Senha<input required type="password" autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)}/></label>
        {error && <p className="admin-form-error" role="alert">{error}</p>}
        <button className="admin-button primary full-width" type="submit" disabled={busy}>{busy ? 'Validando…' : 'Entrar'}</button>
      </form>
    </section>
  </main>
}
