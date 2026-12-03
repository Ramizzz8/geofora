import { useEffect, useMemo, useRef, useState } from 'react'
import GlobeGL from 'react-globe.gl'
import { getHeatmap } from '../api'
import { center, isZoomedIn, viewAltitude } from '../geo'
import { escapeHtml } from '../format'
import { focusColor, heatColor } from '../heatColor'
import { countryName, useLang } from '../i18n'
import { isRegion, regionCount } from '../regions'

const HEATMAP_REFRESH_MS = 10 * 60 * 1000

function useWindowSize() {
  const [size, setSize] = useState({ w: window.innerWidth, h: window.innerHeight })
  useEffect(() => {
    const onResize = () => setSize({ w: window.innerWidth, h: window.innerHeight })
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])
  return size
}

const PANEL_SPACE = 570 // ancho del panel lateral + margen

// Con un país abierto el resto del mundo queda en penumbra y el país, en relieve
const DIMMED = 0.2 // brillo de la textura de la Tierra (1 = normal)
const DIM_MS = 700
const RELIEF = 0.035 // altura del país abierto sobre la superficie
const RELIEF_UP = 0.05 // región bajo el ratón o elegida

// Material de la esfera (MeshPhongMaterial con la foto de la Tierra): react-globe.gl no
// da acceso directo, se busca en la escena. globe.gl le deja el color en null, así que se
// le pone uno blanco (que no cambia la foto) creado con la clase Color de otro material
// de la escena, para no depender de three.js directamente.
function globeMaterial(globe) {
  let found = null
  let ColorClass = null
  globe.scene().traverse((o) => {
    if (!found && o.geometry?.type === 'SphereGeometry' && o.material?.isMeshPhongMaterial) found = o.material
    if (!ColorClass && o.material?.color) ColorClass = o.material.color.constructor
  })
  if (found && !found.color && ColorClass) found.color = new ColorClass(1, 1, 1)
  return found?.color ? found : null
}
const MOBILE_LAT_SHIFT = 22

export default function Globe({
  features = [], onSelect, selectedIso3, panelOpen = false, onZoomedChange, highlight,
  regions = [], regionCounts = {}, activeRegionId = null, onRegionSelect, topic = null,
}) {
  const { lang, t } = useLang()
  const globeRef = useRef()
  const { w, h } = useWindowSize()
  // en escritorio el globo se aparta para no quedar tapado por el panel
  const width = panelOpen && w >= 768 ? w - PANEL_SPACE : w
  const [counts, setCounts] = useState({})
  const [hovered, setHovered] = useState(null)
  // distancia inicial de la cámara: por encima de ella (o igual) la web está en modo portada
  const initialAltitude = useRef(null)
  const zoomed = useRef(false)

  useEffect(() => {
    let alive = true
    const load = () => getHeatmap(topic).then((d) => alive && setCounts(d.counts)).catch(() => {})
    load()
    const id = setInterval(load, HEATMAP_REFRESH_MS)
    return () => { alive = false; clearInterval(id) }
  }, [topic])

  useEffect(() => {
    const controls = globeRef.current?.controls()
    if (!controls) return
    controls.autoRotate = true
    controls.autoRotateSpeed = 0.35
    // deja de girar en cuanto el usuario toca el globo
    const stop = () => { controls.autoRotate = false }
    controls.addEventListener('start', stop)
    return () => controls.removeEventListener('start', stop)
  }, [features.length])

  useEffect(() => {
    const f = features.find((x) => x.properties.iso3 === selectedIso3)
    if (!f || !globeRef.current) return
    globeRef.current.controls().autoRotate = false
    const { lat, lng } = center(f)
    // en móvil la hoja inferior tapa la mitad de abajo: se mira algo más al sur
    const shift = window.innerWidth < 768 ? MOBILE_LAT_SHIFT : 0
    const altitude = viewAltitude(f)
    globeRef.current.pointOfView({ lat: lat - shift * Math.min(1, altitude / 1.9), lng, altitude }, 900)
  }, [selectedIso3, features])

  // penumbra: el color del material multiplica la textura; se anima de un brillo a otro.
  // globe.gl crea la esfera tarde y puede cambiar su material al cargar la foto de la
  // Tierra, así que se comprueba cada poco y, si no tiene el brillo que toca, se anima
  const focus = Boolean(selectedIso3)
  useEffect(() => {
    const to = focus ? DIMMED : 1
    let frame
    let animating = false
    const animate = (material) => {
      const from = material.color.r
      const begin = performance.now()
      animating = true
      const step = (now) => {
        const k = Math.min(1, (now - begin) / DIM_MS)
        material.color.setScalar(from + (to - from) * (1 - (1 - k) ** 3))
        if (k < 1) frame = requestAnimationFrame(step)
        else animating = false
      }
      frame = requestAnimationFrame(step)
    }
    const check = () => {
      const material = globeRef.current && globeMaterial(globeRef.current)
      if (material && !animating && Math.abs(material.color.r - to) > 0.01) animate(material)
    }
    check()
    const id = setInterval(check, 500)
    return () => { clearInterval(id); cancelAnimationFrame(frame) }
  }, [focus])

  const max = useMemo(() => Math.max(0, ...Object.values(counts)), [counts])
  const members = useMemo(() => new Set(highlight ?? []), [highlight])

  // el país abierto se sustituye por sus regiones, coloreadas por sus propias noticias
  const showRegions = Boolean(selectedIso3) && regions.length > 0
  const polygons = useMemo(
    () => (showRegions ? [...features.filter((f) => f.properties.iso3 !== selectedIso3), ...regions] : features),
    [showRegions, features, regions, selectedIso3],
  )
  const regionMax = useMemo(
    () => Math.max(0, ...regions.map((r) => regionCount(r, regionCounts))),
    [regions, regionCounts],
  )

  const regionColor = (f) => {
    if (f.properties.id === activeRegionId) return 'rgba(190, 228, 255, 0.92)'
    if (f === hovered) return 'rgba(169, 214, 255, 0.75)'
    return focusColor(regionCount(f, regionCounts), regionMax)
  }
  const lifted = (f) => isRegion(f) || f.properties.iso3 === selectedIso3

  return (
    <div className="globe-wrap">
    <GlobeGL
      ref={globeRef}
      width={width}
      height={h}
      backgroundColor="rgba(0,0,0,0)"
      // NASA Blue Marble (julio de 2004): color real, dominio público
      globeImageUrl="/textures/earth-blue-marble.jpg"
      showAtmosphere
      atmosphereColor="#5b8cff"
      atmosphereAltitude={0.18}
      polygonsData={polygons}
      polygonCapColor={(f) =>
        isRegion(f) ? regionColor(f)
          : f.properties.iso3 === selectedIso3 ? 'rgba(124, 196, 255, 0.6)'
          : f === hovered ? (focus ? 'rgba(169, 214, 255, 0.15)' : 'rgba(169, 214, 255, 0.3)')
            // miembros de la organización seleccionada: tienen prioridad sobre el mapa de calor
            : members.size ? (members.has(f.properties.iso3) ? 'rgba(186, 150, 255, 0.62)' : 'rgba(0, 0, 0, 0)')
            // con un país abierto, los demás quedan en la penumbra del globo
            : focus ? 'rgba(0, 0, 0, 0)'
            : heatColor(counts[f.properties.iso3] ?? 0, max)}
      // los laterales del relieve, más opacos para que el país parezca una pieza maciza
      polygonSideColor={(f) =>
        lifted(f) ? 'rgba(90, 150, 230, 0.55)' : focus ? 'rgba(0, 0, 0, 0)' : 'rgba(124, 196, 255, 0.15)'}
      polygonStrokeColor={(f) =>
        lifted(f) ? 'rgba(225, 242, 255, 0.9)' : focus ? 'rgba(255, 255, 255, 0.1)' : 'rgba(255, 255, 255, 0.28)'}
      polygonAltitude={(f) =>
        lifted(f) ? (f === hovered || f.properties.id === activeRegionId ? RELIEF_UP : RELIEF)
          : f === hovered ? 0.03 : 0.008}
      polygonsTransitionDuration={400}
      polygonLabel={(f) => {
        const n = isRegion(f) ? regionCount(f, regionCounts) : counts[f.properties.iso3] ?? 0
        // las regiones siempre cuentan todas sus noticias; los países, las del tema elegido
        const text = topic && !isRegion(f)
          ? t('globeNewsTopic', { n, topic: t(`topic.${topic}`).toLowerCase() })
          : t('globeNews', { n })
        return `<div class="globe-label"><b>${escapeHtml(countryName(f.properties, lang))}</b><br>${text}</div>`
      }}
      onZoom={({ altitude }) => {
        initialAltitude.current ??= altitude
        const now = isZoomedIn(altitude, initialAltitude.current)
        if (now !== zoomed.current) {
          zoomed.current = now
          onZoomedChange?.(now)
        }
      }}
      onPolygonHover={setHovered}
      onPolygonClick={(f) => (isRegion(f) ? onRegionSelect?.(f) : onSelect(f.properties.slug))}
    />
    </div>
  )
}
