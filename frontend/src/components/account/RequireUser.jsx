import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../../auth'
import { useLang } from '../../i18n'
import SidePanel from './SidePanel'

// Páginas de cuenta: sin sesión se va a «Entrar» y, al entrar, se vuelve aquí
export default function RequireUser({ label, onClose, children }) {
  const { t } = useLang()
  const { user, ready } = useAuth()
  const location = useLocation()
  if (!ready) {
    return <SidePanel label={label} onClose={onClose}><p className="muted loading">{t('loading')}</p></SidePanel>
  }
  if (!user) return <Navigate to={`/entrar?volver=${encodeURIComponent(location.pathname)}`} replace />
  return children(user)
}
