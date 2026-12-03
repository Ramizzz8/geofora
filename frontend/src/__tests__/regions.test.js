import { afterEach, expect, test, vi } from 'vitest'
import { viewAltitude } from '../geo'
import { isRegion, loadRegions, regionCount } from '../regions'

afterEach(() => vi.unstubAllGlobals())

const rect = (w, h) => ({ geometry: { type: 'Polygon', coordinates: [[[0, 0], [w, 0], [w, h], [0, h]]] } })

test('una región suma las noticias de todos sus códigos', () => {
  const grandEst = { properties: { codes: ['FRA4', 'FRC1'] } }
  expect(regionCount(grandEst, { FRA4: 3, FRC1: 2, FRA8: 9 })).toBe(5)
  expect(isRegion(grandEst)).toBe(true)
  expect(isRegion({ properties: { iso3: 'FRA' } })).toBe(false)
})

test('los países pequeños se ven más de cerca que los enormes', () => {
  expect(viewAltitude(rect(12, 8))).toBe(0.45) // España: lo más cerca posible
  expect(viewAltitude(rect(12, 17))).toBeCloseTo(0.74, 2) // Colombia, más alta que ancha
  expect(viewAltitude(rect(170, 50))).toBe(1.9) // Rusia
})

test('sin archivo de regiones (el servidor devuelve la web) no hay regiones', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response('<html></html>', { headers: { 'content-type': 'text/html' } })))
  expect(await loadRegions('TUV')).toEqual([])
  vi.stubGlobal('fetch', vi.fn(async () => new Response('{"features":[{"id":1}]}', { headers: { 'content-type': 'application/geo+json' } })))
  expect(await loadRegions('ESP')).toEqual([{ id: 1 }])
})
