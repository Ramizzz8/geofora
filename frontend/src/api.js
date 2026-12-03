export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

const SERVER_DOWN = 'El servidor no responde ahora mismo. Inténtalo de nuevo en unos minutos.'

async function get(path) {
  const res = await fetch(`/api${path}`)
  if (!res.ok) {
    let detail = null
    try {
      detail = (await res.json()).detail
    } catch {
      // cuerpo sin JSON (p. ej. una página de error de Caddy): se usa el mensaje genérico
    }
    throw new ApiError(res.status, detail ?? SERVER_DOWN)
  }
  return res.json()
}

// Peticiones que cambian algo: siempre en JSON (el servidor rechaza otras, ver backend/app/auth.py)
async function send(method, path, body = {}) {
  const res = await fetch(`/api${path}`, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    let detail = null
    try {
      detail = (await res.json()).detail
    } catch {
      // sin JSON: mensaje genérico
    }
    throw new ApiError(res.status, typeof detail === 'string' ? detail : SERVER_DOWN)
  }
  return res.status === 204 ? null : res.json()
}

export const getCountries = () => get('/countries')
export const getCountry = (slug) => get(`/country/${encodeURIComponent(slug)}`)
export const getHeatmap = () => get('/heatmap')
const langQuery = (lang) => (lang === 'en' ? '?lang=en' : '')
export function getNews(slug, lang, regionCodes, topic) {
  const params = new URLSearchParams()
  if (lang === 'en') params.set('lang', 'en')
  if (regionCodes?.length) params.set('region', regionCodes.join(','))
  if (topic) params.set('topic', topic)
  const query = params.size ? `?${params}` : ''
  return get(`/country/${encodeURIComponent(slug)}/news${query}`)
}
export const getTopics = (slug) => get(`/country/${encodeURIComponent(slug)}/topics`)
export const getRegions = (slug) => get(`/country/${encodeURIComponent(slug)}/regions`)
export const getMusic = (slug) => get(`/country/${encodeURIComponent(slug)}/music`)
export const getCulture = (slug, lang) => get(`/country/${encodeURIComponent(slug)}/culture${langQuery(lang)}`)
export const getPhotos = (slug) => get(`/country/${encodeURIComponent(slug)}/photos`)
export const getEconomy = (slug) => get(`/country/${encodeURIComponent(slug)}/economy`)
export const getOrganizations = () => get('/organizations')

// Cuentas (Fase 4)
export const getMe = () => get('/me')
export const register = (email, password, acceptPrivacy) =>
  send('POST', '/auth/register', { email, password, accept_privacy: acceptPrivacy })
export const login = (email, password) => send('POST', '/auth/login', { email, password })
export const logout = () => send('POST', '/auth/logout')
export const follow = (iso3) => send('PUT', `/me/follows/${encodeURIComponent(iso3)}`)
export const unfollow = (iso3) => send('DELETE', `/me/follows/${encodeURIComponent(iso3)}`)
export const getFeed = (lang) => get(`/me/feed${langQuery(lang)}`)
export const changePassword = (current, next) =>
  send('POST', '/me/password', { current_password: current, new_password: next })
export const deleteAccount = (password) => send('DELETE', '/me', { password })
export const EXPORT_URL = '/api/me/export'
export const getAdminStats = () => get('/admin/stats')
export const getAdminUsers = () => get('/admin/users')
export const setUserRole = (id, role) => send('PATCH', `/admin/users/${id}`, { role })
export const deleteUser = (id) => send('DELETE', `/admin/users/${id}`)
