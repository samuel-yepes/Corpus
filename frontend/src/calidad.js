// Calidad gráfica según el equipo: los móviles y equipos modestos dibujan con menos píxeles.
// La GPU paga por píxel: pasar de densidad 2 a 1,25 es dibujar ~2,5 veces menos.
const nav = typeof navigator === 'undefined' ? {} : navigator
const tactil = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches
const estrecho = typeof innerWidth === 'number' && innerWidth < 900
const modesto = (nav.deviceMemory && nav.deviceMemory <= 4) || (nav.hardwareConcurrency && nav.hardwareConcurrency <= 4)

export const CALIDAD_BAJA = tactil || estrecho || !!modesto
// densidad de píxeles [mínima, máxima] para <Canvas dpr>
export const DPR = CALIDAD_BAJA ? [1, 1.25] : [1, 1.6]
export const GL = { antialias: !CALIDAD_BAJA, alpha: true, powerPreference: 'high-performance', stencil: false }
export const MOVIMIENTO_REDUCIDO = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
