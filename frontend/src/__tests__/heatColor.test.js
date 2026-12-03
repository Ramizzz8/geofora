import { expect, test } from 'vitest'
import { heatColor } from '../heatColor'

test('sin noticias y con el máximo dan colores distintos', () => {
  expect(heatColor(0, 10)).not.toBe(heatColor(10, 10))
})

test('max 0 no falla', () => {
  expect(() => heatColor(5, 0)).not.toThrow()
  expect(heatColor(5, 0)).toBe(heatColor(0, 0))
})

test('un país sin noticias es transparente para que se vea la Tierra', () => {
  expect(heatColor(0, 10)).toMatch(/rgba\(.*, 0\)$/)
})

test('el país con más noticias tiene un tinte visible pero deja ver la textura', () => {
  const alpha = Number(heatColor(10, 10).match(/, ([\d.]+)\)$/)[1])
  expect(alpha).toBeGreaterThan(0.4)
  expect(alpha).toBeLessThan(0.8)
})

test('en el país abierto las regiones pasan de azul a naranja y nunca son transparentes', async () => {
  const { focusColor } = await import('../heatColor')
  expect(focusColor(0, 10)).toBe('rgba(124, 196, 255, 0.5)')
  expect(focusColor(10, 10)).toBe('rgba(255, 170, 51, 0.85)')
  expect(focusColor(3, 0)).toBe(focusColor(0, 0))
})
