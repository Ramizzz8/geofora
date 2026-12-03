const HOT = [255, 170, 51] // tinte del país con más noticias
const MAX_ALPHA = 0.65 // nunca opaco: la textura de la Tierra se sigue viendo

export function heatColor(count, max) {
  // raíz cuadrada: unos pocos países acaparan casi todas las noticias
  const t = max > 0 ? Math.sqrt(Math.min(count / max, 1)) : 0
  const alpha = Math.round(t * MAX_ALPHA * 100) / 100
  return `rgba(${HOT.join(', ')}, ${alpha})`
}

const LIT = [124, 196, 255] // azul del país abierto

// Regiones del país abierto: el globo está a oscuras, así que siempre se ven bien
// (azul con pocas noticias → naranja con muchas) y apenas dejan ver la textura
export function focusColor(count, max) {
  const t = max > 0 ? Math.sqrt(Math.min(count / max, 1)) : 0
  const rgb = LIT.map((c, i) => Math.round(c + (HOT[i] - c) * t))
  return `rgba(${rgb.join(', ')}, ${Math.round((0.5 + 0.35 * t) * 100) / 100})`
}
