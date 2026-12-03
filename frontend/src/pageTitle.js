import { countryName, translator } from './i18n'

// Título de la pestaña; en español coincide con el que manda el servidor (backend/app/seo.py)
const VIEW_TITLES = { legal: 'legalLink', login: 'login', feed: 'myCountries', account: 'myAccount', admin: 'adminTitle' }

export function pageTitle({ lang, slug, country, legal = false, view = legal ? 'legal' : null }) {
  const t = translator(lang)
  if (view) return `${t(VIEW_TITLES[view])} · GEOFORA`
  if (country) return t('titleCountry', { name: countryName(country, lang) })
  if (slug) return `${t('notFound')} · GEOFORA`
  return `GEOFORA: ${t('tagline').toLowerCase()}`
}
