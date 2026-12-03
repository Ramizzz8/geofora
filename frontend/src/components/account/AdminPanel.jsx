import { useCallback, useEffect, useState } from 'react'
import { deleteUser, getAdminStats, getAdminUsers, setUserRole } from '../../api'
import { formatDate, timeAgo } from '../../format'
import { countryName, useLang } from '../../i18n'
import RequireUser from './RequireUser'
import SidePanel from './SidePanel'

// Barras de altas por día: HTML y CSS, no hace falta una librería de gráficos
function Signups({ days }) {
  const { t } = useLang()
  const max = Math.max(1, ...days)
  return (
    <figure className="signups" aria-label={t('signups14d')}>
      <div className="bars">
        {days.map((n, i) => (
          <span key={i} className={n ? undefined : 'zero'} style={{ height: `${(n / max) * 100}%` }} title={String(n)} />
        ))}
      </div>
      <figcaption className="muted small">{t('signups14d')}: {days.reduce((a, b) => a + b, 0)}</figcaption>
    </figure>
  )
}

function Stats({ stats }) {
  const { lang, t } = useLang()
  const { users, news } = stats
  return (
    <>
      <dl className="stat-grid">
        {[['usersTotal', users.total], ['admins', users.admins], ['active7d', users.active_7d], ['withFollows', users.with_follows]]
          .map(([k, v]) => <div key={k}><dt>{t(k)}</dt><dd>{v}</dd></div>)}
      </dl>
      <Signups days={users.signups_14d} />
      <section className="section">
        <h3>{t('mostFollowed')}</h3>
        {stats.most_followed.length ? (
          <ol className="ranking">
            {stats.most_followed.map((c) => (
              <li key={c.iso3}><span>{countryName(c, lang)}</span><span className="muted">{t('followers', { n: c.followers })}</span></li>
            ))}
          </ol>
        ) : <p className="muted small">{t('noFollowsYet')}</p>}
      </section>
      <section className="section">
        <h3>{t('newsStatus')}</h3>
        <p className="small">{news.last_seen ? t('lastNews', { when: timeAgo(news.last_seen, lang) }) : '—'}</p>
        <p className="small">{t('items24h', { n: news.items_24h.toLocaleString(lang), c: news.countries_24h })}</p>
        <p className="small">{t('cachedTranslations', { n: news.translations.toLocaleString(lang) })}</p>
      </section>
    </>
  )
}

function UserRow({ u, me, onChange }) {
  const { lang, t } = useLang()
  const [confirming, setConfirming] = useState(false)
  const [error, setError] = useState(null)
  const self = u.email === me.email
  const act = (fn) => fn().then(onChange).catch((e) => setError(e.message))
  return (
    <tr>
      <td data-l={t('colEmail')}>{u.email}{self && <span className="muted"> ({t('you')})</span>}</td>
      <td data-l={t('colRole')}>{t(`role.${u.role}`)}</td>
      <td data-l={t('colCreated')}>{formatDate(u.created_at, lang)}</td>
      <td data-l={t('colLastLogin')}>{u.last_login_at ? timeAgo(u.last_login_at, lang) : t('never')}</td>
      <td data-l={t('colFollows')} className="num">{u.follows}</td>
      <td className="actions">
        {!self && !confirming && (
          <>
            <button type="button" onClick={() => act(() => setUserRole(u.id, u.role === 'admin' ? 'user' : 'admin'))}>
              {t(u.role === 'admin' ? 'makeUser' : 'makeAdmin')}
            </button>
            <button type="button" className="danger" onClick={() => setConfirming(true)}>{t('removeUser')}</button>
          </>
        )}
        {confirming && (
          <span className="confirm">
            <span className="small">{t('confirmRemove', { email: u.email })}</span>
            <button type="button" className="danger" onClick={() => act(() => deleteUser(u.id))}>{t('removeUser')}</button>
            <button type="button" onClick={() => setConfirming(false)}>{t('cancel')}</button>
          </span>
        )}
        {error && <span className="form-error small" role="alert">{error}</span>}
      </td>
    </tr>
  )
}

function Admin({ me }) {
  const { t } = useLang()
  const [stats, setStats] = useState(null)
  const [users, setUsers] = useState(null)
  const [error, setError] = useState(null)
  const load = useCallback(() => {
    Promise.all([getAdminStats(), getAdminUsers()])
      .then(([s, u]) => { setStats(s); setUsers(u) })
      .catch(setError)
  }, [])
  useEffect(load, [load])
  if (error) return <p className="muted">{error.message}</p>
  if (!stats) return <p className="muted loading">{t('loading')}</p>
  return (
    <>
      <Stats stats={stats} />
      <section className="section">
        <h3>{t('usersTotal')}</h3>
        <table className="users-table stack">
          <thead><tr>
            <th>{t('colEmail')}</th><th>{t('colRole')}</th><th>{t('colCreated')}</th>
            <th>{t('colLastLogin')}</th><th className="num">{t('colFollows')}</th><th />
          </tr></thead>
          <tbody>{users.map((u) => <UserRow key={u.id} u={u} me={me} onChange={load} />)}</tbody>
        </table>
      </section>
    </>
  )
}

export default function AdminPanel({ onClose }) {
  const { t } = useLang()
  return (
    <RequireUser label={t('adminTitle')} onClose={onClose}>
      {(user) => (
        <SidePanel label={t('adminTitle')} onClose={onClose} className="account admin">
          <h2>{t('adminTitle')}</h2>
          {user.role === 'admin' ? <Admin me={user} /> : <p className="muted">{t('adminOnly')}</p>}
        </SidePanel>
      )}
    </RequireUser>
  )
}
