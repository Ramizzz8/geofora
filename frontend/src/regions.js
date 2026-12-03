// Regiones de un país (frontend/public/data/regions, generadas con backend/scripts/build_regions.py)

export const isRegion = (feature) => Array.isArray(feature.properties.codes)

// Una región puede tener varios códigos de GDELT (Francia, Reino Unido): se suman
export const regionCount = (feature, counts) =>
  feature.properties.codes.reduce((n, code) => n + (counts[code] ?? 0), 0)

export async function loadRegions(iso3) {
  const res = await fetch(`/data/regions/${iso3}.geojson`)
  // sin archivo el servidor devuelve la web (HTML): el país no tiene división interna
  if (!res.ok || res.headers.get('content-type')?.includes('html')) return []
  return (await res.json()).features
}
