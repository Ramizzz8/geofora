import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../auth'
import { useLang } from '../../i18n'
import SidePanel, { errorText, safeReturn } from './SidePanel'

export default function LoginPanel({ onClose }) {
  const { t } = useLang()
  const { login, register } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [accept, setAccept] = useState(false)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const isRegister = mode === 'register'

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await (isRegister ? register(email, password, accept) : login(email, password))
      navigate(safeReturn(params.get('volver')), { replace: true })
    } catch (err) {
      setError(errorText(err, t, isRegister ? { 409: 'emailTaken' } : { 401: 'badCredentials' }))
    } finally {
      setBusy(false)
    }
  }

  return (
    <SidePanel label={t('loginTitle')} onClose={onClose} className="account">
      <h2>{t('loginTitle')}</h2>
      <p className="muted">{t('loginIntro')}</p>
      <div className="tabs" role="tablist">
        {['login', 'register'].map((m) => (
          <button key={m} type="button" role="tab" aria-selected={mode === m}
            onClick={() => { setMode(m); setError(null) }}>
            {t(m)}
          </button>
        ))}
      </div>
      <form className="form" onSubmit={submit}>
        <label>
          {t('email')}
          <input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          {t('password')}
          <input type="password" required minLength={isRegister ? 8 : undefined}
            autoComplete={isRegister ? 'new-password' : 'current-password'}
            value={password} onChange={(e) => setPassword(e.target.value)} />
          {isRegister && <small className="muted">{t('passwordHint')}</small>}
        </label>
        {isRegister && (
          <label className="check">
            <input type="checkbox" required checked={accept} onChange={(e) => setAccept(e.target.checked)} />
            <span>{t('acceptPrivacy')} <Link to="/legal" target="_blank">{t('privacyPolicy')}</Link></span>
          </label>
        )}
        {error && <p className="form-error" role="alert">{error}</p>}
        <button type="submit" className="primary" disabled={busy}>{t(mode)}</button>
        <p className="muted small">{t('noRecovery')}</p>
      </form>
    </SidePanel>
  )
}
