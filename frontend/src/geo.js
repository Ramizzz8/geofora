// Centro aproximado del país a partir de la caja que envuelve sus polígonos.
// Si la caja ocupa más de 180° de longitud (Rusia, Fiyi), el país cruza el
// antimeridiano: se calcula en [0, 360) para no acabar mirando a lng 0.
export function center(feature) {
  const { lat, lng } = bounds(feature)
  return { lat, lng }
}

function bounds(feature) {
  const rings = feature.geometry.type === 'Polygon'
    ? feature.geometry.coordinates
    : feature.geometry.coordinates.flat()
  const points = rings.flat()

  const box = (lngOf) => {
    let minLat = 90, maxLat = -90, minLng = Infinity, maxLng = -Infinity
    for (const [lng, lat] of points) {
      const x = lngOf(lng)
      minLat = Math.min(minLat, lat); maxLat = Math.max(maxLat, lat)
      minLng = Math.min(minLng, x); maxLng = Math.max(maxLng, x)
    }
    return { lat: (minLat + maxLat) / 2, lng: (minLng + maxLng) / 2, span: maxLng - minLng, latSpan: maxLat - minLat }
  }

  const plain = box((lng) => lng)
  if (plain.span <= 180) return plain
  const wrapped = box((lng) => (lng < 0 ? lng + 360 : lng))
  return { ...wrapped, lng: wrapped.lng > 180 ? wrapped.lng - 360 : wrapped.lng }
}

// Distancia de la cámara al abrir un país: los pequeños se acercan para que se
// distingan sus regiones; los enormes (Rusia, Estados Unidos) se ven enteros
const MIN_ALTITUDE = 0.45
const MAX_ALTITUDE = 1.9

export function viewAltitude(feature) {
  const { span, latSpan } = bounds(feature)
  const size = Math.max(span, latSpan * 1.4)
  return Math.min(MAX_ALTITUDE, Math.max(MIN_ALTITUDE, size / 32))
}

// Margen para que los pequeños cambios de distancia al girar no cuenten como zoom
const ZOOM_TOLERANCE = 0.97

export function isZoomedIn(altitude, initialAltitude) {
  return altitude < initialAltitude * ZOOM_TOLERANCE
}
