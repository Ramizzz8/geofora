import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import { AuthProvider } from '../auth'
import AdminPanel from '../components/account/AdminPanel'
import FeedPanel from '../components/account/FeedPanel'
import FollowButton from '../components/account/FollowButton'
import LoginPanel from '../components/account/LoginPanel'
import { safeReturn } from '../components/account/SidePanel'
import { JAPON, NOW_S } from './mockApi'

afterEach(() => vi.unstubAllGlobals())

const ME = { email: 'ana@example.com', role: 'user', created_at: NOW_S, last_login_at: NOW_S, follows: [] }

// routes: { 'GET /api/me': body | { status, body } }; devuelve las llamadas hechas
function mockServer(routes) {
  const fetch = vi.fn(async (url, init = {}) => {
    const r = routes[`${init.method ?? 'GET'} ${url}`]
    if (r === undefined) return new Response('{"detail":"no mock"}', { status: 500 })
    const { status = 200, body } = r && r.status ? r : { body: r }
    return status === 204 ? new Response(null, { status }) : new Response(JSON.stringify(body), { status })
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

function Where() {
  const l = useLocation()
  return <output data-testid="where">{l.pathname + l.search}</output>
}

function renderAt(path, element, routePath = path.split('?')[0]) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Routes>
          <Route path={routePath} element={element} />
          <Route path="*" element={null} />
        </Routes>
        <Where />
      </AuthProvider>
    </MemoryRouter>,
  )
}

const where = () => screen.getByTestId('where').textContent

test('safeReturn solo acepta rutas de la propia web', () => {
  expect(safeReturn('/pais/japon')).toBe('/pais/japon')
  expect(safeReturn('//evil.com')).toBe('/mis-paises')
  expect(safeReturn('https://evil.com')).toBe('/mis-paises')
  expect(safeReturn(null)).toBe('/mis-paises')
})

test('entrar envía JSON y vuelve a la página de la que venía', async () => {
  const fetch = mockServer({ 'GET /api/me': { status: 401, body: {} }, 'POST /api/auth/login': ME })
  renderAt('/entrar?volver=%2Fpais%2Fjapon', <LoginPanel onClose={() => {}} />)
  fireEvent.change(screen.getByLabelText('Correo electrónico'), { target: { value: 'ana@example.com' } })
  fireEvent.change(screen.getByLabelText('Contraseña'), { target: { value: 'secreta123' } })
  fireEvent.click(screen.getByRole('button', { name: 'Entrar' }))
  await waitFor(() => expect(where()).toBe('/pais/japon'))
  const [, init] = fetch.mock.calls.find(([u]) => u === '/api/auth/login')
  expect(init.headers['Content-Type']).toBe('application/json')
  expect(JSON.parse(init.body)).toEqual({ email: 'ana@example.com', password: 'secreta123' })
})

test('con datos incorrectos muestra el error sin decir si el correo existe', async () => {
  mockServer({ 'GET /api/me': { status: 401, body: {} }, 'POST /api/auth/login': { status: 401, body: { detail: 'x' } } })
  renderAt('/entrar', <LoginPanel onClose={() => {}} />)
  fireEvent.change(screen.getByLabelText('Correo electrónico'), { target: { value: 'ana@example.com' } })
  fireEvent.change(screen.getByLabelText('Contraseña'), { target: { value: 'mala' } })
  fireEvent.click(screen.getByRole('button', { name: 'Entrar' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Correo o contraseña incorrectos')
})

test('crear cuenta pide aceptar la privacidad y enlaza a ella', async () => {
  mockServer({ 'GET /api/me': { status: 401, body: {} } })
  renderAt('/entrar', <LoginPanel onClose={() => {}} />)
  fireEvent.click(screen.getByRole('tab', { name: 'Crear cuenta' }))
  const check = screen.getByRole('checkbox')
  expect(check).toBeRequired()
  expect(screen.getByRole('link', { name: 'política de privacidad' })).toHaveAttribute('href', '/legal')
})

test('sin sesión, «Seguir» lleva a entrar y luego vuelve al país', async () => {
  mockServer({ 'GET /api/me': { status: 401, body: {} } })
  renderAt('/pais/japon', <FollowButton iso3="JPN" />)
  fireEvent.click(await screen.findByRole('button', { name: /Seguir/ }))
  expect(where()).toBe('/entrar?volver=%2Fpais%2Fjapon')
})

test('con sesión, «Seguir» sigue el país y cambia a «Siguiendo»', async () => {
  const fetch = mockServer({ 'GET /api/me': ME, 'PUT /api/me/follows/JPN': { status: 204 } })
  renderAt('/pais/japon', <FollowButton iso3="JPN" />)
  await waitFor(() => expect(fetch).toHaveBeenCalledWith('/api/me'))
  const button = screen.getByRole('button', { name: /Seguir/ })
  await waitFor(() => expect(button).toHaveAttribute('aria-pressed', 'false'))
  fireEvent.click(button)
  await waitFor(() => expect(button).toHaveAttribute('aria-pressed', 'true'))
  expect(button).toHaveTextContent('Siguiendo')
})

test('«Mis países» sin sesión manda a entrar', async () => {
  mockServer({ 'GET /api/me': { status: 401, body: {} } })
  renderAt('/mis-paises', <FeedPanel onClose={() => {}} />)
  await waitFor(() => expect(where()).toBe('/entrar?volver=%2Fmis-paises'))
})

test('«Mis países» muestra lo nuevo, el tema principal y los titulares', async () => {
  mockServer({
    'GET /api/me': { ...ME, follows: ['JPN'] },
    'GET /api/me/feed': {
      last_visit: NOW_S - 3600, updated_at: NOW_S,
      countries: [{
        ...JAPON, news_24h: 42, new_since_last_visit: 5, top_topic: 'economia',
        articles: [{ url: 'https://a.jp/1', title: 'Sube el yen', domain: 'a.jp', seen_at: NOW_S }],
      }],
    },
  })
  renderAt('/mis-paises', <FeedPanel onClose={() => {}} />)
  const card = (await screen.findByRole('heading', { name: 'Japón' })).closest('article')
  expect(within(card).getByText('42 noticias en 24 h')).toBeInTheDocument()
  expect(within(card).getByText('5 nuevas desde tu última visita')).toBeInTheDocument()
  expect(within(card).getByText(/Economía/)).toBeInTheDocument()
  expect(within(card).getByRole('link', { name: 'Sube el yen' })).toHaveAttribute('href', 'https://a.jp/1')
})

test('«Mis países» vacío explica cómo seguir un país', async () => {
  mockServer({ 'GET /api/me': ME, 'GET /api/me/feed': { last_visit: null, updated_at: null, countries: [] } })
  renderAt('/mis-paises', <FeedPanel onClose={() => {}} />)
  expect(await screen.findByText(/Aún no sigues ningún país/)).toBeInTheDocument()
})

test('la administración no se muestra a un usuario normal', async () => {
  mockServer({ 'GET /api/me': ME })
  renderAt('/admin', <AdminPanel onClose={() => {}} />)
  expect(await screen.findByText('Solo para administradores')).toBeInTheDocument()
})

test('el administrador ve las cifras y la lista, y no puede tocarse a sí mismo', async () => {
  const admin = { ...ME, email: 'jefe@example.com', role: 'admin' }
  const fetch = mockServer({
    'GET /api/me': admin,
    'GET /api/admin/stats': {
      users: { total: 2, admins: 1, active_7d: 2, with_follows: 1, signups_14d: [...Array(13).fill(0), 2] },
      most_followed: [{ iso3: 'JPN', name_es: 'Japón', name_en: 'Japan', followers: 1 }],
      news: { last_seen: NOW_S, items_24h: 1000, countries_24h: 150, translations: 30 },
    },
    'GET /api/admin/users': [
      { id: 1, email: 'jefe@example.com', role: 'admin', created_at: NOW_S, last_login_at: NOW_S, follows: 0 },
      { id: 2, email: 'ana@example.com', role: 'user', created_at: NOW_S, last_login_at: null, follows: 1 },
    ],
    'PATCH /api/admin/users/2': { id: 2, role: 'admin' },
  })
  renderAt('/admin', <AdminPanel onClose={() => {}} />)
  const rows = await screen.findAllByRole('row')
  const self = rows.find((r) => r.textContent.includes('jefe@example.com'))
  const other = rows.find((r) => r.textContent.includes('ana@example.com'))
  expect(within(self).queryByRole('button')).toBeNull()
  fireEvent.click(within(other).getByRole('button', { name: 'Hacer administrador' }))
  await waitFor(() => expect(fetch.mock.calls.some(([u, i]) => u === '/api/admin/users/2' && i?.method === 'PATCH')).toBe(true))
})
