import { useCallback, useEffect, useRef, useState } from 'react'
import { getNews, getTopics } from '../../api'
import { languageName, timeAgo } from '../../format'
import { countryName, useLang } from '../../i18n'
import { TOPICS } from '../../topics'
import { useFetch } from '../../useFetch'
import Section from './Section'

// tonos para las tarjetas sin foto: cada medio conserva siempre el mismo
const TEXT_CARD_HUES = [210, 265, 330, 20, 160, 45]

const VISIBLE_CARDS = 6 // además de la destacada; el resto, al pulsar «Ver más»

function hueFor(domain) {
  let h = 0
  for (const ch of domain) h = (h * 31 + ch.charCodeAt(0)) >>> 0
  return TEXT_CARD_HUES[h % TEXT_CARD_HUES.length]
}

function Translated({ a, original, onToggle }) {
  const { lang, t } = useLang()
  if (!a.translated) return null
  return (
    <div className="meta translated">
      {t('translatedFrom', { lang: languageName(a.language, lang) })}{' '}
      <button type="button" className="link-button" onClick={onToggle}>
        {t(original ? 'showTranslation' : 'showOriginal')}
      </button>
    </div>
  )
}

function NewsCard({ a, hero = false }) {
  const { lang, t } = useLang()
  const [original, setOriginal] = useState(false)
  const [broken, setBroken] = useState(false)
  const image = a.image && !broken ? a.image : null
  const kind = hero ? 'news-hero' : 'news-card'
  return (
    <article
      className={`${kind} ${image ? '' : `${kind}--text`}`}
      style={image ? undefined : { '--card-hue': hueFor(a.domain) }}
    >
      <a href={a.url} target="_blank" rel="noopener noreferrer" className="news-link">
        {image && (
          <img src={image} alt="" loading="lazy" referrerPolicy="no-referrer" onError={() => setBroken(true)} />
        )}
        <div className="news-body">
          <span className="news-source">
            {a.topic && <span className="news-topic">{t(`topic.${a.topic}`)}</span>}
            {a.domain} · {timeAgo(a.seen_at, lang)}
          </span>
          <h4>{original ? a.title_original : a.title}</h4>
        </div>
      </a>
      <Translated a={a} original={original} onToggle={() => setOriginal(!original)} />
    </article>
  )
}

function NewsGrid({ articles }) {
  const { t } = useLang()
  const [expanded, setExpanded] = useState(false)
  const hidden = articles.length - VISIBLE_CARDS
  const shown = expanded ? articles : articles.slice(0, VISIBLE_CARDS)
  return (
    <>
      <div className="news-grid">{shown.map((a) => <NewsCard key={a.url} a={a} />)}</div>
      {hidden > 0 && (
        <button type="button" className="more-button" onClick={() => setExpanded(!expanded)}>
          {expanded ? t('lessNews') : t('moreNews', { n: hidden })}
        </button>
      )}
    </>
  )
}

function RegionFilter({ region, hasRegions, onClear }) {
  const { lang, t } = useLang()
  if (!region) return hasRegions ? <p className="muted small">{t('regionsHint')}</p> : null
  return (
    <p className="region-filter">
      <span>{t('regionNews', { name: countryName(region.properties, lang) })}</span>
      <button type="button" className="link-button" onClick={onClear}>{t('wholeCountry')}</button>
    </p>
  )
}

// Temas con noticias en las últimas 24 h, con cuántas hay de cada uno
function TopicFilter({ slug, topic, onChange }) {
  const { t } = useLang()
  const [counts, setCounts] = useState(null)
  useEffect(() => {
    let alive = true
    getTopics(slug).then((d) => alive && setCounts(d.counts)).catch(() => alive && setCounts(null))
    return () => { alive = false }
  }, [slug])
  const shown = TOPICS.filter((k) => counts?.[k] || k === topic)
  if (!onChange || (!shown.length && !topic)) return null
  return (
    <div className="topic-filter" role="group" aria-label={t('topicsLabel')}>
      <button type="button" aria-pressed={topic === null} onClick={() => onChange(null)}>{t('allTopics')}</button>
      {shown.map((k) => (
        <button key={k} type="button" aria-pressed={topic === k} onClick={() => onChange(topic === k ? null : k)}>
          {t(`topic.${k}`)}{counts?.[k] ? <span className="count">{counts[k]}</span> : null}
        </button>
      ))}
    </div>
  )
}

// region: región del globo pulsada (feature de data/regions) o null para todo el país
// topic: tema elegido (en el globo o aquí) o null para todos
export default function NewsSection({
  slug, region = null, hasRegions = false, onClearRegion, topic = null, onTopicChange,
}) {
  const { lang, t } = useLang()
  const codes = region?.properties.codes.join(',')
  const state = useFetch(
    useCallback((s) => getNews(s, lang, codes?.split(','), topic), [lang, codes, topic]), slug)
  const ref = useRef(null)

  // al elegir una región en el globo se lleva la vista a sus noticias
  useEffect(() => {
    if (region) ref.current?.scrollIntoView?.({ behavior: 'smooth', block: 'start' })
  }, [region])

  return (
    <div ref={ref}>
    <Section title={t('news')} state={state}>
      {(data) => {
        const filter = (
          <>
            <TopicFilter slug={slug} topic={topic} onChange={onTopicChange} />
            <RegionFilter region={region} hasRegions={hasRegions} onClear={onClearRegion} />
          </>
        )
        const empty = topic ? 'noTopicNews' : region ? 'noRegionNews' : 'noNews'
        if (data.articles.length === 0) return <>{filter}<p className="muted">{t(empty)}</p></>
        const hero = data.articles.find((a) => a.image)
        const rest = data.articles.filter((a) => a !== hero)
        return (
          <>
            {filter}
            {data.updated_at && <p className="muted small">{t('updated', { when: timeAgo(data.updated_at, lang) })}</p>}
            {data.range === '7d' && <p className="muted small">{t('last7Days')}</p>}
            {hero && <NewsCard a={hero} hero />}
            <NewsGrid articles={rest} />
            <p className="source">{t('newsSource')} · {t('topicsNote')}</p>
          </>
        )
      }}
    </Section>
    </div>
  )
}
