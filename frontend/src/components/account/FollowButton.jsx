import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../auth'
import { useLang } from '../../i18n'

// En la ficha de un país. Sin sesión lleva a «Entrar» y después vuelve al país.
export default function FollowButton({ iso3 }) {
  const { t } = useLang()
  const { user, follows, toggleFollow } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [busy, setBusy] = useState(false)
  const following = follows.includes(iso3)

  const onClick = async () => {
    if (!user) {
      navigate(`/entrar?volver=${encodeURIComponent(location.pathname)}`)
      return
    }
    setBusy(true)
    try {
      await toggleFollow(iso3)
    } catch {
      // si falla, el botón se queda como estaba
    } finally {
      setBusy(false)
    }
  }

  return (
    <button type="button" className="follow-button" aria-pressed={following} disabled={busy}
      onClick={onClick} title={following ? undefined : t('followHint')}>
      <span aria-hidden="true">{following ? '★' : '☆'}</span> {t(following ? 'following' : 'follow')}
    </button>
  )
}
