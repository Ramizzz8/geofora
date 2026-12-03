import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import TopicBar from '../components/TopicBar'
import { getHeatmap } from '../api'
import { mockApi } from './mockApi'

test('elige un tema, al volver a pulsarlo se quita y «Todos los temas» lo limpia', async () => {
  const onChange = vi.fn()
  const { rerender } = render(<TopicBar topic={null} onChange={onChange} />)
  expect(screen.getByRole('button', { name: 'Todos los temas' })).toHaveAttribute('aria-pressed', 'true')
  await userEvent.click(screen.getByRole('button', { name: 'Economía' }))
  expect(onChange).toHaveBeenLastCalledWith('economia')
  rerender(<TopicBar topic="economia" onChange={onChange} />)
  expect(screen.getByRole('button', { name: 'Economía' })).toHaveAttribute('aria-pressed', 'true')
  await userEvent.click(screen.getByRole('button', { name: 'Economía' }))
  expect(onChange).toHaveBeenLastCalledWith(null)
  expect(screen.getAllByRole('button')).toHaveLength(9)
})

test('el mapa de calor pide solo el tema elegido', async () => {
  const fetch = mockApi({ '/api/heatmap?topic=salud': { counts: { JPN: 3 } }, '/api/heatmap': { counts: {} } })
  expect((await getHeatmap('salud')).counts).toEqual({ JPN: 3 })
  await getHeatmap()
  expect(fetch.mock.calls.map((c) => c[0])).toEqual(['/api/heatmap?topic=salud', '/api/heatmap'])
})
