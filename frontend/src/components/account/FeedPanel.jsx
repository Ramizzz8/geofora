import { useCallback } from 'react'
import { Link } from 'react-router-dom'
import { getFeed } from '../../api'
import { useAuth } from '../../auth'
import { timeAgo } from '../../format'
import { countryName, useLang } from '../../i18n'
import { useFetch } from '../../useFetch'
import RequireUser from './RequireUser'
import SidePanel from './SidePanel'

function CountryCard({ c }) {
  const { lang, t } = useLang()
  const { toggleFollow } = useAuth()
  const name = countryName(c, lang)
  return (
    <article className="feed-card">
      <header>
        {c.flag_svg && <img className="flag" src={c.flag_svg} alt="" />}
        <h3><Link to={`/pais/${c.slug}`}>{name}</Link></h3>
        <button type="button" className="follow-button" aria-pressed="true"
          aria-label={`${t('following')}: ${name}`} onClick={() => toggleFollow(c.iso3).catch(() => {})}>
          <span aria-hidden="true">★</span> {t('following')}
        </button>
      </header>
      <p className="feed-stats">
        <span>{t('news24h', { n: c.news_24h })}</span>
        {c.new_since_last_visit != null && c.new_since_last_visit > 0 && (
          <span className="badge">{t('newSince', { n: c.new_since_last_visit })}</span>
        )}
        {c.top_topic && <span>{t('mainTopic', { topic: t(`topic.${c.top_topic}`) })}</span>}
      </p>
      {c.articles.length ? (
        <ul className="feed-news">
          {c.articles.map((a) => (
            <li key={a.url}>
              <a href={a.url} target="_blank" rel="noopener noreferrer">{a.title}</a>
              <span className="muted small"> · {a.domain} · {timeAgo(a.seen_at, lang)}</span>
            </li>
          ))}
        </ul>
      ) : <p className="muted small">{t('noFeedNews')}</p>}
      <Link className="small" to={`/pais/${c.slug}`}>{t('openCountry', { name })} →</Link>
    </article>
  )
}

function Feed({ follows }) {
  const { lang, t } = useLang()
  // se vuelve a pedir al seguir o dejar de seguir un país
  const key = `${lang}|${follows.join(',')}`
  const state = useFetch(useCallback(() => getFeed(lang), [lang]), key)
  if (state.loading && !state.data) return <p className="muted loading">{t('loading')}</p>
  if (state.error) return <p className="muted">{state.error.message}</p>
  const { countries, last_visit: lastVisit } = state.data
  if (!countries.length) return <p className="muted">{t('feedEmpty')}</p>
  return (
    <>
      {lastVisit == null && <p className="muted small">{t('firstVisit')}</p>}
      {countries.map((c) => <CountryCard key={c.iso3} c={c} />)}
    </>
  )
}

export default function FeedPanel({ onClose }) {
  const { t } = useLang()
  const { follows } = useAuth()
  return (
    <RequireUser label={t('myCountries')} onClose={onClose}>
      {() => (
        <SidePanel label={t('myCountries')} onClose={onClose} className="account">
          <h2>{t('myCountries')}</h2>
          <p className="muted">{t('feedIntro')}</p>
          <Feed follows={follows} />
        </SidePanel>
      )}
    </RequireUser>
  )
}
