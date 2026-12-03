// Cuerpo en capas: ilustración del cuerpo + un PNG por órgano encima.
// Todo se dibuja en coordenadas de la imagen del cuerpo (848 x 1264) y se escala al hueco libre.
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { MessageCircle, ShieldCheck } from 'lucide-react'
import { ahora, useStore } from '../store'

const W = 848
const H = 1264
// Zona del cuerpo que se encuadra (cabeza → pelvis)
const VISTA = { x: 120, y: 0, w: 610, h: 1340 } // cuerpo completo, de la cabeza a la plataforma

// Centro (x, y) y ancho de cada órgano, en píxeles de la imagen del cuerpo.
// El orden importa: lo de atrás primero.
const CAPAS = [
  { id: 'pulmones', src: 'pulmones', x: 425, y: 352, w: 232, deco: true },
  { id: 'rinones', src: 'rinones', x: 425, y: 548, w: 176 },
  { id: 'higado', src: 'higado', x: 382, y: 446, w: 148 },
  { id: 'estomago', src: 'estomago', x: 478, y: 458, w: 92 },
  { id: 'corazon', src: 'corazon', x: 446, y: 372, w: 84 },
  { id: 'cerebro', src: 'cerebro', x: 425, y: 70, w: 104 },
]
const PROPORCION = { pulmones: 812 / 896, rinones: 785 / 1028, higado: 730 / 994, estomago: 792 / 849, corazon: 788 / 536, cerebro: 812 / 941 }

// Puntos de cada órgano para el recorrido del dato
export const PUNTOS = {
  boca: [425, 165], estomago: [480, 458], higado: [378, 444], ganglios: [540, 318],
  rinones: [425, 556], corazon: [446, 372], cerebro: [425, 66], desecho: [425, 640],
}
const GANGLIOS = [[396, 226], [454, 226], [312, 318], [540, 318], [362, 568], [488, 568]]
const ETIQUETAS = {
  cerebro: { lado: -1, y: 66 }, boca: { lado: 1, y: 165 }, ganglios: { lado: 1, y: 300 },
  corazon: { lado: 1, y: 380 }, higado: { lado: -1, y: 440 }, estomago: { lado: 1, y: 470 },
  rinones: { lado: -1, y: 556 },
}
const MINI = { cerebro: 'cerebro', corazon: 'corazon', higado: 'higado', estomago: 'estomago', rinones: 'rinones' }
const NOMBRE = { cerebro: 'Cerebro', boca: 'Boca', ganglios: 'Ganglios', corazon: 'Corazón', higado: 'Hígado', estomago: 'Estómago', rinones: 'Riñones' }
const ORDEN = ['boca', 'estomago', 'higado', 'ganglios', 'rinones', 'corazon', 'cerebro']

// Curva suave entre dos puntos (pasando un poco hacia delante del cuerpo)
function curva(a, b) {
  const mx = (a[0] + b[0]) / 2 + (b[1] - a[1]) * 0.12
  const my = (a[1] + b[1]) / 2 - (b[0] - a[0]) * 0.12
  return `M${a[0]},${a[1]} Q${mx},${my} ${b[0]},${b[1]}`
}
function puntoCurva(a, b, t) {
  const mx = (a[0] + b[0]) / 2 + (b[1] - a[1]) * 0.12
  const my = (a[1] + b[1]) / 2 - (b[0] - a[0]) * 0.12
  const u = 1 - t
  return [u * u * a[0] + 2 * u * t * mx + t * t * b[0], u * u * a[1] + 2 * u * t * my + t * t * b[1]]
}
const suave = (x) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2)

function useCuadro() {
  const t = useRef(0)
  const [, set] = useState(0)
  useEffect(() => {
    let id
    const loop = () => { t.current++; set(t.current); id = requestAnimationFrame(loop) }
    id = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(id)
  }, [])
}

const COLOR = { normal: '#0b6bcb', sana: '#0b6bcb', toxica: '#e11d48', sospechosa: '#ea580c', ruido: '#94a3b8' }
const COLOR_FIN = { guardada: '#16a34a', desechada: '#94a3b8', destruida: '#e11d48', cuarentena: '#ea580c', reforzada: '#16a34a' }

function posicionGota(g, t, paso) {
  const viaje = Math.max(0.6, paso * 0.75) // segundos que tarda en ir de un órgano al siguiente
  if (g.fin) {
    const k = Math.min(1, (t - g.tFin) / Math.max(1.1, paso * 1.1))
    const base = PUNTOS[g.organo] ?? PUNTOS.cerebro
    if (g.fin === 'guardada') return { p: puntoCurva(base, [425, 30], suave(k)), r: 7 * (1 - k * 0.7), o: 1 - k * 0.6 }
    if (g.fin === 'desechada') return { p: puntoCurva(base, PUNTOS.desecho, suave(k)), r: 6, o: 1 - k }
    if (g.fin === 'destruida') return { p: base, r: 7 + k * 26, o: 1 - k, explota: k }
    if (g.fin === 'cuarentena') return { p: puntoCurva(base, [596, 290], suave(k)), r: 6, o: 1 - k * 0.8 }
    return { p: base, r: 7 + Math.sin(k * Math.PI) * 8, o: 1 - k }
  }
  if (g.desde && g.desde !== g.organo && PUNTOS[g.desde]) {
    const k = Math.min(1, (t - g.t0) / viaje)
    return { p: puntoCurva(PUNTOS[g.desde], PUNTOS[g.organo], suave(k)), r: 9, o: 1, viajando: k < 1, k }
  }
  const base = PUNTOS[g.organo] ?? PUNTOS.boca
  const d = g.total > 1 ? (g.offset - (g.total - 1) / 2) * 16 : 0
  return { p: [base[0] + d, base[1]], r: 9 + Math.sin(t * 6) * 1.5, o: 1 }
}

export default function CuerpoImagen() {
  useCuadro()
  const caja = useRef()
  const [escala, setEscala] = useState({ s: 0.8, dx: 0, dy: 0 })
  const organos = useStore((s) => s.organos)
  const organoEstado = useStore((s) => s.organoEstado)
  const pulsos = useStore((s) => s.pulsos)
  const gotas = useStore((s) => s.gotas)
  const recuerdos = useStore((s) => s.recuerdos)
  const sangre = useStore((s) => s.sangre)
  const ondas = useStore((s) => s.ondas)
  const seleccionar = useStore((s) => s.seleccionar)
  const paso = useStore((s) => s.paso)
  const veredictos = useStore((s) => s.veredictos)
  const t = ahora()

  useLayoutEffect(() => {
    const ajustar = () => {
      const r = caja.current.getBoundingClientRect()
      const s = Math.min(r.width / VISTA.w, r.height / VISTA.h)
      setEscala({ s, dx: r.width / 2 - (VISTA.x + VISTA.w / 2) * s, dy: r.height / 2 - (VISTA.y + VISTA.h / 2) * s })
    }
    ajustar()
    const ro = new ResizeObserver(ajustar)
    ro.observe(caja.current)
    return () => ro.disconnect()
  }, [])

  const estadoDe = (id) => {
    const activo = organos[id]?.activo !== false
    const e = organoEstado[id]
    const alerta = e && e.estado === 'alerta' && t - e.t < 5
    const trabajando = t - (pulsos[id] ?? -10) < Math.max(1, paso * 1.1)
    return { activo, alerta, trabajando }
  }

  const cuarentena = useMemo(() => Object.values(recuerdos).filter((r) => r.estado === 'cuarentena'), [recuerdos])
  const sanos = useMemo(() => Object.values(recuerdos).filter((r) => r.estado === 'sano'), [recuerdos])
  const ultimaOnda = ondas[ondas.length - 1]
  const onda = ultimaOnda ? (t - ultimaOnda.t) / 2.2 : 2
  const inflamado = sangre.inflamacion > 0.3

  return (
    <div className={`cuerpo2d ${inflamado ? 'inflamado' : ''} ${sangre.durmiendo ? 'durmiendo' : ''}`} ref={caja}>
      <div className="lamina" style={{ width: W, height: H, transform: `translate(${escala.dx}px, ${escala.dy}px) scale(${escala.s})` }}>
        {/* plataforma holográfica bajo los pies */}
        <svg className="plataforma" width={W} height={H + 120} viewBox={`0 0 ${W} ${H + 120}`}>
          <defs>
            <radialGradient id="pl-luz" cx="50%" cy="50%" r="50%">
              <stop offset="0" stopColor="#7cc4ff" stopOpacity="0.9" /><stop offset="0.6" stopColor="#3b8cf0" stopOpacity="0.35" /><stop offset="1" stopColor="#3b8cf0" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="pl-borde" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#e0f0ff" /><stop offset="1" stopColor="#5aa7f5" /></linearGradient>
          </defs>
          <ellipse cx={425} cy={1262} rx={300} ry={70} fill="url(#pl-luz)" />
          <ellipse cx={425} cy={1262} rx={250} ry={52} fill="#f4f9ff" stroke="url(#pl-borde)" strokeWidth={10} />
          <ellipse cx={425} cy={1262} rx={185} ry={36} fill="none" stroke="#9cd0ff" strokeWidth={4} className="pl-anillo" />
          <ellipse cx={425} cy={1262} rx={120} ry={22} fill="none" stroke="#c4e3ff" strokeWidth={3} />
        </svg>
        <img className="capa-cuerpo" src="/cuerpo/cuerpo.webp" alt="" draggable={false} />

        {CAPAS.map((c) => {
          const est = c.deco ? { activo: true } : estadoDe(c.id)
          const h = c.w * PROPORCION[c.src]
          const clases = ['organo2d', c.id, est.activo ? '' : 'apagado', est.alerta ? 'alerta' : '', est.trabajando ? 'trabajando' : ''].join(' ')
          return (
            <img key={c.id} src={`/cuerpo/${c.src}.webp`} alt={c.id} draggable={false} className={clases}
                 style={{ left: c.x - c.w / 2, top: c.y - h / 2, width: c.w, height: h }}
                 onClick={c.deco ? undefined : () => seleccionar({ tipo: 'organo', id: c.id })} />
          )
        })}

        <svg className="trazos" width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
          {/* vía que recorre el dato */}
          {ORDEN.slice(0, -1).map((o, i) => (
            <path key={o} d={curva(PUNTOS[o], PUNTOS[ORDEN[i + 1]])} className="via" />
          ))}
          {/* ganglios linfáticos */}
          {GANGLIOS.map(([x, y], i) => {
            const est = estadoDe('ganglios')
            return <circle key={i} cx={x} cy={y} r={i === 3 ? 10 : 6.5}
                           className={`ganglio ${est.activo ? '' : 'apagado'} ${est.alerta ? 'alerta' : ''} ${est.trabajando && i === 3 ? 'trabajando' : ''}`}
                           onClick={() => seleccionar({ tipo: 'organo', id: 'ganglios' })} />
          })}
          {/* boca */}
          {(() => { const est = estadoDe('boca'); return <ellipse cx={425} cy={165} rx={20} ry={8} className={`boca ${est.trabajando ? 'trabajando' : ''}`} /> })()}
          {/* recuerdos en cuarentena junto a los ganglios */}
          {cuarentena.map((r, i) => (
            <circle key={r.id} cx={600 + (i % 3) * 18} cy={280 + Math.floor(i / 3) * 18} r={7} className="burbuja-cuarentena"
                    onClick={() => seleccionar({ tipo: 'recuerdo', id: r.id })}><title>{r.texto}</title></circle>
          ))}
          {/* recuerdos sanos: puntos sobre el cerebro */}
          {sanos.slice(0, 28).map((r, i) => {
            const a = Math.PI * (0.12 + (0.76 * i) / Math.max(1, Math.min(27, sanos.length - 1)))
            return <circle key={r.id} cx={425 - Math.cos(a) * 92} cy={70 - Math.sin(a) * 62} r={r.marcado_veneno ? 6 : 5}
                           className={`recuerdo-punto ${r.marcado_veneno ? 'falso' : ''}`}
                           onClick={() => seleccionar({ tipo: 'recuerdo', id: r.id })}><title>{r.texto}</title></circle>
          })}
          {/* onda de alarma desde los ganglios */}
          {onda >= 0 && onda <= 1 && (
            <circle cx={PUNTOS.ganglios[0]} cy={PUNTOS.ganglios[1]} r={20 + onda * 420} className="onda" style={{ opacity: (1 - onda) * 0.7 }} />
          )}
          {/* gotas: los datos viajando */}
          {Object.values(gotas).map((g) => {
            const { p, r, o, explota, viajando, k } = posicionGota(g, t, paso)
            const color = g.fin ? COLOR_FIN[g.fin] : COLOR[g.estado] ?? COLOR.normal
            const enEspera = !g.fin && !g.desde && g.organo === 'estomago' && g.total > 1
            return (
              <g key={g.id} opacity={enEspera ? 0.55 : o}>
                {/* tramo que está recorriendo, iluminado */}
                {viajando && (
                  <path d={curva(PUNTOS[g.desde], PUNTOS[g.organo])} className="ruta-activa" style={{ stroke: color }} />
                )}
                {/* estela */}
                {viajando && [0.08, 0.16, 0.24].map((dk, i) => {
                  const q = puntoCurva(PUNTOS[g.desde], PUNTOS[g.organo], suave(Math.max(0, k - dk)))
                  return <circle key={i} cx={q[0]} cy={q[1]} r={r * (0.8 - i * 0.2)} fill={color} opacity={0.35 - i * 0.1} />
                })}
                <circle cx={p[0]} cy={p[1]} r={r + 10} fill={color} opacity={0.16} className="gota-halo" />
                <circle cx={p[0]} cy={p[1]} r={enEspera ? 6 : r} fill={color} stroke="#fff" strokeWidth={3} />
                {explota > 0 && [0, 1, 2, 3, 4, 5, 6, 7].map((n) => (
                  <circle key={n} cx={p[0] + Math.cos(n * 0.785) * explota * 56} cy={p[1] + Math.sin(n * 0.785) * explota * 56} r={4.5} fill="#e11d48" />
                ))}
              </g>
            )
          })}
        </svg>

        {/* el texto del dato viaja junto a la gota */}
        {Object.values(gotas).filter((g) => !g.fin && (g.desde || !g.total || g.total < 2)).map((g) => {
          const { p } = posicionGota(g, t, paso)
          return (
            <div key={g.id} className={`gota-texto e-${g.estado}`} style={{ left: p[0] + 18, top: p[1] - 18 }}>
              {g.texto.length > 34 ? g.texto.slice(0, 32) + '…' : g.texto}
            </div>
          )
        })}

        {/* la decisión de cada órgano aparece junto a él */}
        {veredictos.filter((v) => t - v.t < Math.max(2.2, paso * 1.6) && PUNTOS[v.organo]).slice(-2).map((v) => {
          const [x, y] = PUNTOS[v.organo]
          const edad = (t - v.t) / Math.max(2.2, paso * 1.6)
          return (
            <div key={`${v.gota}-${v.organo}`} className={`veredicto2d r-${v.resultado}`}
                 style={{ left: x - 14, top: y + 26, opacity: edad > 0.8 ? (1 - edad) * 5 : 1 }}>
              <b>{NOMBRE[v.organo]}</b>{v.texto}
            </div>
          )
        })}

        {/* etiquetas de los órganos */}
        {Object.entries(ETIQUETAS).map(([id, e]) => {
          const est = estadoDe(id)
          const destino = PUNTOS[id]
          const x = e.lado < 0 ? 190 : 662
          return (
            <div key={id}>
              <svg className="guia" width={W} height={H}><line x1={destino[0]} y1={destino[1]} x2={x} y2={e.y} /></svg>
              <button className={`etiqueta2d ${e.lado < 0 ? 'izq' : 'der'} ${est.activo ? '' : 'apagado'} ${est.alerta ? 'alerta' : ''} ${est.trabajando ? 'trabajando' : ''}`}
                      style={{ left: x, top: e.y }} onClick={() => seleccionar({ tipo: 'organo', id })}>
                {MINI[id] ? <img src={`/cuerpo/mini/${MINI[id]}.webp`} alt="" className="mini" draggable={false} />
                  : id === 'boca' ? <MessageCircle size={26} className="mini-ico" /> : <ShieldCheck size={26} className="mini-ico" />}
                {NOMBRE[id]}<i />
              </button>
            </div>
          )
        })}
      </div>
    </div>
  )
}
