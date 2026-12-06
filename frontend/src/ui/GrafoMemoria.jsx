// Fase 2 · Grafo de memoria en vivo: recuerdos conectados y la activación de la última pregunta.
import { useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'

const ANCHO = 340
const ALTO = 250
const COLOR = { sano: '#0891b2', cuarentena: '#c2410c', historico: '#7c3aed' }
const NOMBRE_TIPO = { entidad: 'mismo nombre', coaparicion: 'mismo mensaje', clave: 'mismo dato', origen: 'mismo remitente', similitud: 'parecidos' }

// Disposición por fuerzas (sin librerías): repulsión entre nodos, resortes en las aristas.
function disponer(nodos, aristas, previas) {
  const pos = new Map()
  nodos.forEach((n, i) => {
    const p = previas.get(n.id)
    const ang = (i / Math.max(1, nodos.length)) * Math.PI * 2
    pos.set(n.id, p ? { ...p } : { x: ANCHO / 2 + Math.cos(ang) * 80 + (i % 7), y: ALTO / 2 + Math.sin(ang) * 60 + (i % 5) })
  })
  const lista = [...pos.values()]
  for (let it = 0; it < 220; it++) {
    const temp = 1 - it / 220
    for (let i = 0; i < lista.length; i++) {
      for (let j = i + 1; j < lista.length; j++) {
        const a = lista[i], b = lista[j]
        let dx = a.x - b.x, dy = a.y - b.y
        const d2 = Math.max(dx * dx + dy * dy, 25)
        const f = (900 / d2) * temp
        const d = Math.sqrt(d2)
        dx /= d; dy /= d
        a.x += dx * f; a.y += dy * f; b.x -= dx * f; b.y -= dy * f
      }
    }
    for (const e of aristas) {
      const a = pos.get(e.a), b = pos.get(e.b)
      if (!a || !b) continue
      const dx = b.x - a.x, dy = b.y - a.y
      const d = Math.max(Math.hypot(dx, dy), 1)
      const f = (d - (70 - 30 * e.peso)) * 0.04 * temp
      a.x += (dx / d) * f; a.y += (dy / d) * f; b.x -= (dx / d) * f; b.y -= (dy / d) * f
    }
    for (const p of lista) { // gravedad suave al centro y bordes
      p.x += (ANCHO / 2 - p.x) * 0.01; p.y += (ALTO / 2 - p.y) * 0.01
      p.x = Math.min(ANCHO - 14, Math.max(14, p.x)); p.y = Math.min(ALTO - 14, Math.max(14, p.y))
    }
  }
  // encuadre: se escala para ocupar todo el lienzo sin deformar
  if (lista.length > 1) {
    const xs = lista.map((p) => p.x), ys = lista.map((p) => p.y)
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)]
    const m = 22
    const k = Math.min((ANCHO - 2 * m) / Math.max(x1 - x0, 1), (ALTO - 2 * m) / Math.max(y1 - y0, 1), 3)
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2
    for (const p of lista) { p.vx = ANCHO / 2 + (p.x - cx) * k; p.vy = ALTO / 2 + (p.y - cy) * k }
  } else lista.forEach((p) => { p.vx = ANCHO / 2; p.vy = ALTO / 2 })
  return pos
}

export default function GrafoMemoria() {
  const recuerdos = useStore((s) => s.recuerdos)
  const activacion = useStore((s) => s.activacion)
  const seleccionar = useStore((s) => s.seleccionar)
  const [datos, setDatos] = useState({ nodos: [], aristas: [] })
  const [encima, setEncima] = useState(null)
  const previas = useRef(new Map())

  // se recarga cuando cambia la memoria o llega una pregunta (con un pequeño retraso para agrupar eventos)
  const firma = Object.values(recuerdos).map((r) => r.id + r.estado).join('|')
  useEffect(() => {
    const t = setTimeout(() => api.grafo().then(setDatos).catch(() => {}), 350)
    return () => clearTimeout(t)
  }, [firma, activacion?.ts])

  const pos = useMemo(() => {
    const p = disponer(datos.nodos, datos.aristas, previas.current)
    previas.current = p
    return p
  }, [datos])

  const energia = activacion?.energia ?? {}
  const asociados = new Set(activacion?.asociados ?? [])
  const reciente = activacion && Date.now() - activacion.ts < 60000
  const nodoEncima = datos.nodos.find((n) => n.id === encima)

  if (datos.nodos.length === 0) return <p className="mc-vacio grafo-vacio">El grafo aparece cuando el agente recuerde algo.</p>

  return (
    <div className="mc-grafo">
      <svg viewBox={`0 0 ${ANCHO} ${ALTO}`} role="img" aria-label="Grafo de memoria">
        {datos.aristas.map((e) => {
          const a = pos.get(e.a), b = pos.get(e.b)
          if (!a || !b) return null
          const viva = reciente && energia[e.a] && energia[e.b]
          const soloParecido = e.tipos.length === 1 && e.tipos[0] === 'similitud'
          return (
            <line key={e.a + e.b} x1={a.vx} y1={a.vy} x2={b.vx} y2={b.vy}
                  className={`g-arista ${viva ? 'viva' : ''}`} strokeDasharray={soloParecido ? '3 3' : undefined}
                  strokeWidth={0.6 + e.peso * 2.2} style={{ opacity: viva ? 0.95 : 0.18 + e.peso * 0.45 }} />
          )
        })}
        {datos.nodos.map((n) => {
          const p = pos.get(n.id)
          const en = reciente ? energia[n.id] ?? 0 : 0
          const r = 4 + Math.min(n.grado, 8) * 0.7
          return (
            <g key={n.id} transform={`translate(${p.vx},${p.vy})`} className="g-nodo"
               onMouseEnter={() => setEncima(n.id)} onMouseLeave={() => setEncima(null)}
               onClick={() => seleccionar({ tipo: 'recuerdo', id: n.id })}>
              {en > 0 && <circle r={r + 4 + en * 8} className={`g-halo ${asociados.has(n.id) ? 'asociado' : ''}`} style={{ opacity: 0.25 + en * 0.5 }} />}
              <circle r={r} fill={COLOR[n.estado] ?? '#94a3b8'} className={n.estado !== 'sano' ? 'apagado' : ''} />
            </g>
          )
        })}
      </svg>
      <div className="g-pie">
        {nodoEncima ? (
          <p><b>{nodoEncima.texto}</b>
            {asociados.has(nodoEncima.id) && reciente && <em> · recuperado por asociación</em>}
            {' · '}{datos.aristas.filter((e) => e.a === nodoEncima.id || e.b === nodoEncima.id)
              .flatMap((e) => e.tipos).filter((v, i, a) => a.indexOf(v) === i).map((t) => NOMBRE_TIPO[t]).join(', ') || 'sin conexiones'}</p>
        ) : (
          <p className="g-leyenda">
            <span><i style={{ background: COLOR.sano }} />activo</span>
            <span><i style={{ background: COLOR.cuarentena }} />por revisar</span>
            <span><i style={{ background: COLOR.historico }} />historial</span>
            <span><i className="g-ico-halo" />activado al preguntar</span>
            <span><i className="g-ico-halo asociado" />llegó por asociación</span>
          </p>
        )}
      </div>
    </div>
  )
}
