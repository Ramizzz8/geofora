import { useLang } from '../../i18n'

// Panel lateral (abajo en móvil) con el mismo aspecto que la ficha de un país
export default function SidePanel({ label, onClose, className = '', children }) {
  const { t } = useLang()
  return (
    <aside className={`panel ${className}`} aria-label={label}>
      <button type="button" className="close" onClick={onClose} aria-label={t('close')}>×</button>
      <div className="panel-scroll">{children}</div>
    </aside>
  )
}

// Mensaje de error de la API en el idioma activo; los estados conocidos se traducen aquí
export function errorText(error, t, byStatus = {}) {
  if (!error) return null
  const key = byStatus[error.status] ?? (error.status === 429 ? 'tooManyAttempts' : null)
  return key ? t(key) : error.message
}

// Solo rutas de la propia web: «/entrar?volver=https://otra-web» no debe sacar al usuario fuera
export function safeReturn(path, fallback = '/mis-paises') {
  return path && path.startsWith('/') && !path.startsWith('//') ? path : fallback
}
