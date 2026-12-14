import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { Layout } from './components/Layout'
import { Missing } from './components/PageFrame'
import { Home } from './pages/Home'
import { Catalog, CourseDetail, Groups } from './pages/Courses'
import { AuthProvider, useAuth, type UserRole } from './admin/AuthContext'
import { AdminLayout } from './admin/AdminLayout'
import { AdminLogin } from './admin/AdminLogin'
import {
  AcademicPage,
  AttendancePage,
  DashboardPage,
  FinancePage,
  PreEnrollmentsPage,
  StudentsPage,
} from './admin/pages'
import './admin/admin.css'

const EnrollmentPage = lazy(() => import('./pages/Enrollment'))

function ProtectedRoute() {
  const { user, loading, authError, retrySession } = useAuth()
  const location = useLocation()
  if (loading) return <div className="admin-auth-screen"><p role="status">Validando sessão…</p></div>
  if (authError) {
    return <div className="admin-auth-screen"><section className="admin-login-card">
      <h1>Não foi possível validar sua sessão</h1><p role="alert">{authError}</p>
      <button className="admin-button primary" onClick={() => void retrySession()}>Tentar novamente</button>
    </section></div>
  }
  if (!user) return <Navigate to="/admin/login" replace state={{from: location.pathname}}/>
  return <Outlet/>
}

function RequireRole({ roles, children }: { roles: UserRole[]; children: React.ReactNode }) {
  const { user } = useAuth()
  if (!user) return <Navigate to="/admin/login" replace/>
  if (!roles.includes(user.role)) {
    return <Navigate to={user.role === 'TEACHER' ? '/admin/academico' : '/admin'} replace/>
  }
  return children
}

function RoutesView() {
  return <Routes>
    <Route element={<Layout/>}>
      <Route index element={<Home/>}/>
      <Route path="cursos" element={<Catalog/>}/>
      <Route path="cursos/:id" element={<CourseDetail/>}/>
      <Route path="turmas" element={<Groups/>}/>
      <Route path="pre-matricula" element={<Suspense fallback={<p role="status" className="container-shell page">Carregando formulário…</p>}><EnrollmentPage/></Suspense>}/>
      <Route path="*" element={<Missing/>}/>
    </Route>
    <Route path="/admin/login" element={<AdminLogin/>}/>
    <Route element={<ProtectedRoute/>}>
      <Route path="/admin" element={<AdminLayout/>}>
        <Route index element={<RequireRole roles={['ADMIN']}><DashboardPage/></RequireRole>}/>
        <Route path="pre-matriculas" element={<RequireRole roles={['ADMIN']}><PreEnrollmentsPage/></RequireRole>}/>
        <Route path="academico" element={<RequireRole roles={['ADMIN', 'TEACHER']}><AcademicPage/></RequireRole>}/>
        <Route path="alunos" element={<RequireRole roles={['ADMIN']}><StudentsPage/></RequireRole>}/>
        <Route path="financeiro" element={<RequireRole roles={['ADMIN']}><FinancePage/></RequireRole>}/>
        <Route path="frequencia" element={<RequireRole roles={['ADMIN', 'TEACHER']}><AttendancePage/></RequireRole>}/>
      </Route>
    </Route>
  </Routes>
}

export function App() {
  return <AuthProvider><BrowserRouter future={{v7_startTransition: true, v7_relativeSplatPath: true}}>
    <RoutesView/>
  </BrowserRouter></AuthProvider>
}
