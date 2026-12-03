import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import NewsSection from '../components/sections/NewsSection'
import { NEWS_EMPTY, NOW_S, mockApi } from './mockApi'

afterEach(() => vi.unstubAllGlobals())

const article = {
  url: 'https://aljazeera.net/a', title: 'Japón presenta un plan', title_original: 'اليابان تعلن خطة',
  language: 'ar', translated: true, domain: 'aljazeera.net', seen_at: NOW_S - 3 * 3600,
}

test('sin noticias muestra el mensaje', async () => {
  mockApi({ '/api/country/japon/news': NEWS_EMPTY })
  render(<NewsSection slug="japon" />)
  expect(await screen.findByText('No hay noticias recientes de este país')).toBeInTheDocument()
})

test('titular traducido con marca y botón "Ver original"', async () => {
  mockApi({ '/api/country/japon/news': { range: '48h', articles: [article], updated_at: NOW_S } })
  render(<NewsSection slug="japon" />)
  expect(await screen.findByText('Japón presenta un plan')).toBeInTheDocument()
  expect(screen.getByText(/Traducido automáticamente · idioma original: árabe/)).toBeInTheDocument()
  expect(screen.getByText(/aljazeera.net/)).toBeInTheDocument()
  expect(screen.getByText(/hace 3 horas/)).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Ver original' }))
  expect(screen.getByText('اليابان تعلن خطة')).toBeInTheDocument()
})

test('rango ampliado avisa de los 7 días', async () => {
  mockApi({ '/api/country/japon/news': { range: '7d', articles: [{ ...article, translated: false, title: 'x' }], updated_at: NOW_S } })
  render(<NewsSection slug="japon" />)
  expect(await screen.findByText('Mostrando noticias de los últimos 7 días')).toBeInTheDocument()
})

const withImage = (i, image) => ({
  url: `https://m/${i}`, title: `Titular ${i}`, title_original: `Titular ${i}`, language: 'es',
  translated: false, domain: 'medio.com', seen_at: NOW_S - 600, image,
})

test('la primera noticia con foto es la destacada', async () => {
  mockApi({ '/api/country/japon/news': { range: '48h', updated_at: NOW_S, articles: [
    withImage(1, null), withImage(2, 'https://img/2.jpg'), withImage(3, 'https://img/3.jpg'),
  ] } })
  const { container } = render(<NewsSection slug="japon" />)
  await screen.findByText('Titular 2')
  const hero = container.querySelector('.news-hero')
  expect(hero.querySelector('img')).toHaveAttribute('src', 'https://img/2.jpg')
  expect(hero).toHaveTextContent('Titular 2')
  expect(container.querySelectorAll('.news-card')).toHaveLength(2)
})

test('si la foto falla, la tarjeta queda solo con texto', async () => {
  const { fireEvent } = await import('@testing-library/react')
  mockApi({ '/api/country/japon/news': { range: '48h', updated_at: NOW_S, articles: [
    withImage(1, 'https://img/1.jpg'), withImage(2, 'https://img/rota.jpg'),
  ] } })
  const { container } = render(<NewsSection slug="japon" />)
  await screen.findByText('Titular 2')
  const card = container.querySelector('.news-card')
  fireEvent.error(card.querySelector('img'))
  expect(card.querySelector('img')).toBeNull()
  expect(card).toHaveClass('news-card--text')
})

test('muestra cuándo se actualizaron las noticias', async () => {
  mockApi({ '/api/country/japon/news': { range: '48h', updated_at: NOW_S - 20 * 60, articles: [withImage(1, null)] } })
  render(<NewsSection slug="japon" />)
  expect(await screen.findByText(/Actualizado hace 20 minutos/)).toBeInTheDocument()
})

test('con muchas noticias muestra unas pocas y un botón para ver el resto', async () => {
  const { default: userEvent } = await import('@testing-library/user-event')
  const muchas = Array.from({ length: 20 }, (_, i) => withImage(i + 1, i === 0 ? 'https://img/1.jpg' : null))
  mockApi({ '/api/country/japon/news': { range: '48h', updated_at: NOW_S, articles: muchas } })
  const { container } = render(<NewsSection slug="japon" />)
  await screen.findByText('Titular 1')
  // la destacada + 6 tarjetas
  expect(container.querySelectorAll('.news-card')).toHaveLength(6)
  await userEvent.click(screen.getByRole('button', { name: 'Ver más noticias (13)' }))
  expect(container.querySelectorAll('.news-card')).toHaveLength(19)
  expect(screen.getByRole('button', { name: 'Ver menos' })).toBeInTheDocument()
})

test('con pocas noticias no aparece el botón', async () => {
  mockApi({ '/api/country/japon/news': { range: '48h', updated_at: NOW_S, articles: [withImage(1, null), withImage(2, null)] } })
  render(<NewsSection slug="japon" />)
  await screen.findByText('Titular 1')
  expect(screen.queryByRole('button', { name: /Ver más/ })).toBeNull()
})

const ANTIOQUIA = { properties: { id: 'COL-2', name_es: 'Antioquia', name_en: 'Antioquia', codes: ['CO02'] } }

test('con una región elegida pide solo sus noticias y permite volver a todo el país', async () => {
  const fetch = mockApi({
    '/api/country/colombia/news?region=CO02': { range: '48h', articles: [{ ...article, url: 'https://m/a', title: 'Medellín' }], updated_at: NOW_S },
  })
  const onClear = vi.fn()
  render(<NewsSection slug="colombia" region={ANTIOQUIA} hasRegions onClearRegion={onClear} />)
  expect(await screen.findByText('Medellín')).toBeInTheDocument()
  expect(screen.getByText('Noticias de Antioquia')).toBeInTheDocument()
  expect(fetch).toHaveBeenCalledWith('/api/country/colombia/news?region=CO02')
  await userEvent.click(screen.getByRole('button', { name: 'Ver todo el país' }))
  expect(onClear).toHaveBeenCalled()
})

test('región sin noticias y pista para elegir una', async () => {
  mockApi({ '/api/country/colombia/news?region=CO02': NEWS_EMPTY, '/api/country/colombia/news': NEWS_EMPTY })
  const { rerender } = render(<NewsSection slug="colombia" region={ANTIOQUIA} hasRegions />)
  expect(await screen.findByText('No hay noticias recientes de esta región')).toBeInTheDocument()
  rerender(<NewsSection slug="colombia" hasRegions />)
  expect(await screen.findByText('Pulsa una región en el globo para ver solo sus noticias.')).toBeInTheDocument()
})

test('filtra por tema, muestra cuántas hay de cada uno y etiqueta cada noticia', async () => {
  const fetch = mockApi({
    '/api/country/japon/news': { range: '48h', updated_at: NOW_S, articles: [{ ...withImage(1, null), topic: 'salud' }] },
    '/api/country/japon/news?topic=salud': { range: '48h', updated_at: NOW_S, articles: [{ ...withImage(2, null), topic: 'salud' }] },
    '/api/country/japon/topics': { counts: { salud: 4, politica: 2 } },
  })
  const onTopicChange = vi.fn()
  const { rerender } = render(<NewsSection slug="japon" onTopicChange={onTopicChange} />)
  expect(await screen.findByText('Titular 1')).toBeInTheDocument()
  expect(screen.getByText('Salud', { selector: '.news-topic' })).toBeInTheDocument()
  const chip = await screen.findByRole('button', { name: 'Salud 4' })
  expect(screen.queryByRole('button', { name: /Clima/ })).not.toBeInTheDocument() // sin noticias, no sale
  await userEvent.click(chip)
  expect(onTopicChange).toHaveBeenCalledWith('salud')
  rerender(<NewsSection slug="japon" topic="salud" onTopicChange={onTopicChange} />)
  expect(await screen.findByText('Titular 2')).toBeInTheDocument()
  expect(fetch).toHaveBeenCalledWith('/api/country/japon/news?topic=salud')
  expect(screen.getByRole('button', { name: 'Salud 4' })).toHaveAttribute('aria-pressed', 'true')
})

test('sin noticias de un tema lo dice', async () => {
  mockApi({ '/api/country/japon/news?topic=clima': NEWS_EMPTY, '/api/country/japon/topics': { counts: {} } })
  render(<NewsSection slug="japon" topic="clima" onTopicChange={() => {}} />)
  expect(await screen.findByText('No hay noticias recientes de este tema')).toBeInTheDocument()
})
