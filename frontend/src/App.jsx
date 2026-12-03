import { useEffect, useState } from 'react'
import { canonicalSlug } from './format'
import { useNavigate, useParams, Routes, Route } from 'react-router-dom'
import CountryPanel from './components/CountryPanel'
import Globe from './components/Globe'
import SearchBox from './components/SearchBox'
import Brand from './components/Brand'
import Starfield from './components/Starfield'
import LegalPage from './components/LegalPage'
import SiteFooter from './components/SiteFooter'
import TopicBar from './components/TopicBar'
import { OrgBanner } from './components/sections/OrganizationsSection'
import { getOrganizations, getRegions } from './api'
import { loadRegions } from './regions'
import { useFetch } from './useFetch'
import { useContarVisitas } from './useContarVisitas'
import { useLang } from './i18n'
import { pageTitle } from './pageTitle'

// División interna del país abierto y sus noticias de las últimas 24 h por región
function useRegions(iso3, slug) {
  const [regions, setRegions] = useState([])
  const [counts, setCounts] = useState({})
  useEffect(() => {
    setRegions([])
    setCounts({})
    if (!iso3) return
    let alive = true
    loadRegions(iso3).then((r) => alive && setRegions(r)).catch(() => {})
    getRegions(slug).then((d) => alive && setCounts(d.counts)).catch(() => {})
    return () => { alive = false }
  }, [iso3, slug])
  return { regions, counts }
}

function Home({ legal = false }) {
  const { slug } = useParams()
  const { lang } = useLang()
  const navigate = useNavigate()
  const [features, setFeatures] = useState([])
  const [zoomed, setZoomed] = useState(false)
  const organizations = useFetch(getOrganizations, 'todas').data
  const [activeOrg, setActiveOrg] = useState(null)
  const highlighted = organizations?.organizations.find((o) => o.id === activeOrg) ?? null
  const toggleOrg = (id) => setActiveOrg((current) => (current === id ? null : id))
  // modo portada: globo a su tamaño inicial o más lejos y ningún panel abierto
  const hero = !slug && !legal && !zoomed

  useEffect(() => {
    fetch('/data/countries.geojson').then((r) => r.json()).then((g) => setFeatures(g.features))
  }, [])

  const selected = features.find((f) => f.properties.slug === slug)
  const goTo = (s) => navigate(`/pais/${s}`)
  const { regions, counts: regionCounts } = useRegions(selected?.properties.iso3, slug)
  const [activeRegion, setActiveRegion] = useState(null)
  useEffect(() => setActiveRegion(null), [slug])
  // tema elegido: colorea el globo y filtra las noticias del país abierto
  const [topic, setTopic] = useState(null)
  const toggleRegion = (r) => setActiveRegion((current) => (current?.properties.id === r.properties.id ? null : r))

  // en un país se espera a tener el mapa: mientras, vale el título que ya envió el servidor
  useEffect(() => {
    if (slug && !features.length) return
    document.title = pageTitle({ lang, slug, country: selected?.properties, legal })
  }, [lang, slug, legal, selected, features.length])

  // /pais/afganistán → /pais/afganistan, para que el globo encuentre el país
  useEffect(() => {
    if (slug && canonicalSlug(slug) !== slug) navigate(`/pais/${canonicalSlug(slug)}`, { replace: true })
  }, [slug, navigate])

  return (
    <div className={`app ${hero ? 'app--hero' : ''}`}>
      <Starfield />
      <Brand />
      <SearchBox onSelect={goTo} hero={hero} />
      <Globe features={features} onSelect={goTo} selectedIso3={selected?.properties.iso3 ?? null} panelOpen={Boolean(slug) || legal} onZoomedChange={setZoomed}
        highlight={highlighted?.members}
        regions={regions} regionCounts={regionCounts} activeRegionId={activeRegion?.properties.id ?? null} onRegionSelect={toggleRegion}
        topic={topic} />
      {!legal && <TopicBar topic={topic} onChange={setTopic} panelOpen={Boolean(slug)} />}
      {highlighted && <OrgBanner org={highlighted} onClear={() => setActiveOrg(null)} />}
      {legal && <LegalPage onClose={() => navigate('/')} />}
      <SiteFooter />
      {slug && (
        <CountryPanel
          key={slug}
          slug={slug}
          fallbackName={selected?.properties.name_es}
          onClose={() => navigate('/')}
          organizations={organizations}
          activeOrg={activeOrg}
          onToggleOrg={toggleOrg}
          region={activeRegion}
          hasRegions={regions.length > 0}
          onClearRegion={() => setActiveRegion(null)}
          topic={topic}
          onTopicChange={setTopic}
        >
          <SearchBox onSelect={goTo} />
        </CountryPanel>
      )}
    </div>
  )
}

export default function App() {
  useContarVisitas()
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/pais/:slug" element={<Home />} />
      <Route path="/legal" element={<Home legal />} />
    </Routes>
  )
}
