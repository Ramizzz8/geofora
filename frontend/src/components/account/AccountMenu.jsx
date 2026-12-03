import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../auth'
import { useLang } from '../../i18n'

// Arriba a la derecha: «Entrar» o el menú de la cuenta. Con un panel abierto se
// aparta a su izquierda (en escritorio) para no quedar debajo.
export default function AccountMenu({ panelOpen }) {
  const { t } = useLang()
  const { user, ready, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [open, setOpen] = useState(false)
  const ref = useRef(null)

  useEffect(() => setOpen(false), [location.pathname])
  useEffect(() => {
    if (!open) return
    const onDown = (e) => { if (!ref.current?.contains(e.target)) setOpen(false) }
    const onKey = (e) => { if (e.key === 'Escape') setOpen(false) }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  if (!ready) return null
  const cls = `account-menu ${panelOpen ? 'account-menu--panel' : ''}`
  if (!user) {
    const back = location.pathname === '/entrar' ? '' : `?volver=${encodeURIComponent(location.pathname)}`
    return <nav className={cls} aria-label={t('accountMenu')}><Link className="account-trigger" to={`/entrar${back}`}>{t('login')}</Link></nav>
  }
  return (
    <nav className={cls} ref={ref} aria-label={t('accountMenu')}>
      <button type="button" className="account-trigger" aria-haspopup="menu" aria-expanded={open}
        aria-label={t('accountMenu')} onClick={() => setOpen(!open)}>
        <span className="avatar" aria-hidden="true">{user.email[0].toUpperCase()}</span>
        <span className="account-label">{t('myCountries')}</span>
      </button>
      {open && (
        <div className="account-dropdown" role="menu">
          <p className="muted small" title={user.email}>{user.email}</p>
          <Link role="menuitem" to="/mis-paises">{t('myCountries')}</Link>
          <Link role="menuitem" to="/cuenta">{t('myAccount')}</Link>
          {user.role === 'admin' && <Link role="menuitem" to="/admin">{t('adminTitle')}</Link>}
          <button type="button" role="menuitem" onClick={async () => { await logout(); navigate('/') }}>{t('logout')}</button>
        </div>
      )}
    </nav>
  )
}
