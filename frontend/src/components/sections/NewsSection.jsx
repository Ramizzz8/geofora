import { useCallback, useEffect, useRef, useState } from 'react'
import { getNews } from '../../api'
import { languageName, timeAgo } from '../../format'
import { countryName, useLang } from '../../i18n'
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
  const { lang } = useLang()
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
          <span className="news-source">{a.domain} · {timeAgo(a.seen_at, lang)}</span>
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

// region: región del globo pulsada (feature de data/regions) o null para todo el país
export default function NewsSection({ slug, region = null, hasRegions = false, onClearRegion }) {
  const { lang, t } = useLang()
  const codes = region?.properties.codes.join(',')
  const state = useFetch(useCallback((s) => getNews(s, lang, codes?.split(',')), [lang, codes]), slug)
  const ref = useRef(null)

  // al elegir una región en el globo se lleva la vista a sus noticias
  useEffect(() => {
    if (region) ref.current?.scrollIntoView?.({ behavior: 'smooth', block: 'start' })
  }, [region])

  return (
    <div ref={ref}>
    <Section title={t('news')} state={state}>
      {(data) => {
        const filter = <RegionFilter region={region} hasRegions={hasRegions} onClear={onClearRegion} />
        if (data.articles.length === 0) return <>{filter}<p className="muted">{t(region ? 'noRegionNews' : 'noNews')}</p></>
        const hero = data.articles.find((a) => a.image)
        const rest = data.articles.filter((a) => a !== hero)
        return (
          <>
            {filter}
            {data.updated_at && <p className="muted small">{t('updated', { when: timeAgo(data.updated_at, lang) })}</p>}
            {data.range === '7d' && <p className="muted small">{t('last7Days')}</p>}
            {hero && <NewsCard a={hero} hero />}
            <NewsGrid articles={rest} />
            <p className="source">{t('newsSource')}</p>
          </>
        )
      }}
    </Section>
    </div>
  )
}
