import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { EXPORT_URL, changePassword, deleteAccount } from '../../api'
import { useAuth } from '../../auth'
import { formatDate } from '../../format'
import { useLang } from '../../i18n'
import RequireUser from './RequireUser'
import SidePanel, { errorText } from './SidePanel'

function PasswordForm() {
  const { t } = useLang()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [status, setStatus] = useState(null)
  const submit = async (e) => {
    e.preventDefault()
    try {
      await changePassword(current, next)
      setCurrent('')
      setNext('')
      setStatus({ ok: true, text: t('passwordChanged') })
    } catch (err) {
      setStatus({ ok: false, text: errorText(err, t, { 403: 'wrongPassword' }) })
    }
  }
  return (
    <form className="form" onSubmit={submit}>
      <label>{t('currentPassword')}
        <input type="password" autoComplete="current-password" required value={current} onChange={(e) => setCurrent(e.target.value)} />
      </label>
      <label>{t('newPassword')}
        <input type="password" autoComplete="new-password" required minLength={8} value={next} onChange={(e) => setNext(e.target.value)} />
        <small className="muted">{t('passwordHint')}</small>
      </label>
      {status && <p className={status.ok ? 'form-ok' : 'form-error'} role="status">{status.text}</p>}
      <button type="submit" className="primary">{t('save')}</button>
    </form>
  )
}

function DeleteForm() {
  const { t } = useLang()
  const { forget } = useAuth()
  const navigate = useNavigate()
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const submit = async (e) => {
    e.preventDefault()
    try {
      await deleteAccount(password)
      forget()
      navigate('/')
    } catch (err) {
      setError(errorText(err, t, { 403: 'wrongPassword' }))
    }
  }
  return (
    <form className="form" onSubmit={submit}>
      <p className="muted small">{t('deleteHint')}</p>
      <label>{t('confirmPassword')}
        <input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
      </label>
      {error && <p className="form-error" role="alert">{error}</p>}
      <button type="submit" className="danger">{t('deleteConfirm')}</button>
    </form>
  )
}

export default function AccountPanel({ onClose }) {
  const { lang, t } = useLang()
  return (
    <RequireUser label={t('myAccount')} onClose={onClose}>
      {(user) => (
        <SidePanel label={t('myAccount')} onClose={onClose} className="account">
          <h2>{t('myAccount')}</h2>
          <p><b>{user.email}</b> · {t(`role.${user.role}`)}</p>
          <p className="muted small">{t('memberSince', { date: formatDate(user.created_at, lang) })}</p>
          <section className="section">
            <h3>{t('changePassword')}</h3>
            <PasswordForm />
          </section>
          <section className="section">
            <h3>{t('yourData')}</h3>
            <p className="muted small">{t('exportHint')}</p>
            <a className="button" href={EXPORT_URL} download>{t('exportData')}</a>
          </section>
          <section className="section">
            <h3>{t('deleteAccount')}</h3>
            <DeleteForm />
          </section>
        </SidePanel>
      )}
    </RequireUser>
  )
}
