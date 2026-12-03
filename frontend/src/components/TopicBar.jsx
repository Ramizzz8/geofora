import { useLang } from '../i18n'
import { TOPICS } from '../topics'

// Colorea el globo solo con las noticias de un tema. El mismo tema filtra después
// las noticias del país que se abra.
export default function TopicBar({ topic, onChange, panelOpen }) {
  const { t } = useLang()
  return (
    <nav className={`topic-bar ${panelOpen ? 'topic-bar--panel' : ''}`} aria-label={t('topicsLabel')}>
      <button type="button" aria-pressed={topic === null} onClick={() => onChange(null)}>{t('allTopics')}</button>
      {TOPICS.map((key) => (
        <button key={key} type="button" aria-pressed={topic === key} onClick={() => onChange(topic === key ? null : key)}>
          {t(`topic.${key}`)}
        </button>
      ))}
    </nav>
  )
}
