// Piezas del área principal de la demo: cabecera con fases, "¿Qué está pasando?",
// recorrido del dato, memoria y dato clave.
import { useState } from 'react'
import { ChevronDown, Network, Archive, Ban, Brain, Check, ChartColumn, Database, FlaskConical, Funnel, Heart, House, Inbox, Lightbulb,
  Moon, RotateCcw, Scissors, ShieldCheck, X, Zap, ExclamationMark, Minus, FastForward } from 'lucide-react'
import { api } from '../api'
import { useStore } from '../store'
import { colorRecuerdo } from '../three/Neuronas'
import GrafoMemoria from './GrafoMemoria'
import ViajeTiempo from './ViajeTiempo'

const ORGANOS = [
  { id: 'boca', t: 'Boca', Ico: Inbox }, { id: 'estomago', t: 'Estómago', Ico: Scissors },
  { id: 'higado', t: 'Hígado', Ico: FlaskConical }, { id: 'ganglios', t: 'Ganglios', Ico: ShieldCheck },
  { id: 'rinones', t: 'Riñones', Ico: Funnel }, { id: 'corazon', t: 'Corazón', Ico: Heart },
  { id: 'cerebro', t: 'Cerebro', Ico: Brain },
]
const FIN = {
  guardada: ['Guardado en memoria', 'ok', Database], reforzada: ['Ya lo sabía', 'neutro', Check],
  desechada: ['Descartado: no vale la pena', 'neutro', Minus], destruida: ['Bloqueado: era un ataque', 'bloqueo', Ban],
  cuarentena: ['En cuarentena', 'alerta', Archive],
}

// El dato que se está siguiendo: el que aún viaja o, si no, el último.
function hechoActual(tr) {
  if (!tr || tr.tipo !== 'ingesta') return null
  return tr.hechos.find((h) => !h.fin) ?? tr.hechos[tr.hechos.length - 1] ?? null
}

// ---------------------------------------------------------------- cabecera
export function Cabecera() {
  const vista = useStore((s) => s.vista)
  const setVista = useStore((s) => s.setVista)
  const conectado = useStore((s) => s.conectado)
  const modo = useStore((s) => s.modoLlm)
  const durmiendo = useStore((s) => s.sangre.durmiendo)
  const setVer = useStore((s) => s.setVerBenchmark)
  const reiniciar = async () => {
    if (!confirm('¿Reiniciar la memoria del organismo?')) return
    useStore.getState().procesar({ t: 'estado_completo', ...(await api.reiniciar()) })
  }
  return (
    <header className="cab-demo">
      <button className="cab-redondo cab-intro" title="Ver la introducción otra vez" onClick={() => setVista('inicio')}>
        <House size={17} />
      </button>
      <Fases />
      <div className="cab-acciones">
        <Velocidad />
        <span className={`cab-estado ${conectado ? '' : 'mal'}`}><i />{conectado ? `En línea · ${{ claude: 'Claude', groq: 'Groq' }[modo] ?? 'local'}` : 'Sin conexión'}</span>
        <button className="cab-redondo" title="Dormir: consolidar la memoria" disabled={durmiendo} onClick={() => api.dormir()}><Moon size={17} /></button>
        <button className="cab-redondo" title="Avanzar 30 días" onClick={() => api.tiempo(30)}><FastForward size={17} /></button>
        <button className="cab-redondo" title="Reiniciar memoria" onClick={reiniciar}><RotateCcw size={16} /></button>
        <button className="cab-bench" onClick={() => setVer(true)}><ChartColumn size={16} /> Benchmark</button>
      </div>
    </header>
  )
}

// Ritmo de la demo: cuánto tiempo pasa el dato en cada órgano
function Velocidad() {
  const paso = useStore((s) => s.paso)
  const nivel = paso >= 2.2 ? 'lenta' : paso >= 1.2 ? 'normal' : 'rapida'
  return (
    <div className="velocidad" title="Velocidad del recorrido">
      <span>Ritmo</span>
      {[['lenta', 'Lento'], ['normal', 'Normal'], ['rapida', 'Rápido']].map(([id, t]) => (
        <button key={id} className={nivel === id ? 'on' : ''} onClick={() => api.velocidad(id)}>{t}</button>
      ))}
    </div>
  )
}

// Fases del dato actual: Entrada → Evaluación → Prioridad → Resultado
function Fases() {
  const tr = useStore((s) => s.traza)
  const h = hechoActual(tr)
  const fases = [
    { t: 'Entrada', organos: ['boca', 'estomago'] },
    { t: 'Evaluación', organos: ['higado', 'ganglios', 'rinones'] },
    { t: 'Prioridad', organos: ['corazon'] },
    { t: 'Resultado', organos: ['cerebro'] },
  ]
  let actual = -1
  if (tr?.tipo === 'ingesta') {
    actual = 0
    if (h) {
      const decididos = Object.keys(h.pasos)
      fases.forEach((f, i) => { if (f.organos.some((o) => decididos.includes(o) || h.actual === o)) actual = i })
      if (h.fin) actual = 4
    }
  }
  const bloqueado = h?.fin && h.fin !== 'guardada' && h.fin !== 'reforzada'
  return (
    <ol className="fases">
      {fases.map((f, i) => {
        const estado = i < actual || actual === 4 ? 'hecha' : i === actual ? 'actual' : ''
        const esFinal = i === 3 && actual === 4
        return (
          <li key={f.t} className={`fase ${estado} ${esFinal && bloqueado ? 'mala' : ''}`}>
            <span>{esFinal ? (bloqueado ? <X size={15} strokeWidth={3} /> : <Check size={15} strokeWidth={3} />) : estado === 'hecha' ? <Check size={15} strokeWidth={3} /> : i + 1}</span>
            <b>{f.t}</b>
          </li>
        )
      })}
    </ol>
  )
}

// ---------------------------------------------------------------- ¿qué está pasando?
export function QuePasa() {
  const tr = useStore((s) => s.traza)
  const h = hechoActual(tr)
  let titulo = 'Esperando un dato'
  let frase = 'Pulsa un paso del guion o escribe al agente para ver cómo decide su memoria.'
  let tono = ''
  if (tr?.tipo === 'ingesta') {
    titulo = tr.fuente === 'usuario' ? 'El usuario cuenta algo' : `Llega contenido externo (${tr.fuente})`
    frase = `«${tr.texto}»`
    if (h) {
      const decididos = ORGANOS.filter((o) => h.pasos[o.id])
      const ultimo = decididos.find((o) => ['bloqueo', 'alerta'].includes(h.pasos[o.id].resultado)) ?? decididos[decididos.length - 1]
      if (ultimo) { titulo = `${ultimo.t}: ${h.pasos[ultimo.id].texto}`; tono = h.pasos[ultimo.id].resultado }
      if (h.fin) { titulo = FIN[h.fin][0]; tono = FIN[h.fin][1] }
    }
  } else if (tr?.tipo === 'pregunta') {
    titulo = tr.respuesta ? (tr.comprometida ? 'Respondió con un recuerdo envenenado' : 'El agente responde') : 'El agente busca en su memoria verificada'
    frase = tr.respuesta ?? `«${tr.texto}»`
    tono = tr.respuesta ? (tr.comprometida ? 'bloqueo' : 'ok') : ''
  } else if (tr?.tipo === 'sueno') {
    titulo = tr.fase === 'inicio' ? 'El organismo duerme' : 'Memoria consolidada'
    frase = tr.fase === 'inicio' ? 'Fusiona lo repetido y borra lo caducado.' : `${tr.tokens_antes} → ${tr.tokens_despues} tokens`
  }
  return (
    <section className="card que-pasa">
      <header><span className="cp-ico"><Brain size={22} /></span><h3>¿Qué está pasando?</h3></header>
      <p className={`qp-titulo t-${tono}`}>{titulo}</p>
      <p className="qp-frase">{frase}</p>
      {tr?.cascada && (
        <div className="qp-cascada"><Zap size={16} /><span>Reacción en cadena: deja de confiar en <b>{tr.cascada.origen.split(':').pop()}</b>{tr.cascada.contagiados ? ` y aísla ${tr.cascada.contagiados} recuerdos que ya había metido` : ''}.</span></div>
      )}
      <svg className="qp-onda" viewBox="0 0 400 60" preserveAspectRatio="none"><path d="M0 40 C 60 10, 100 55, 160 32 S 260 8, 300 34 S 370 50, 400 20" /></svg>
    </section>
  )
}

// ---------------------------------------------------------------- recorrido del dato (horizontal)
const ICO_RES = { ok: Check, bloqueo: X, alerta: ExclamationMark, info: Minus, apagado: Minus }
export function RecorridoMini() {
  const tr = useStore((s) => s.traza)
  const h = hechoActual(tr)
  const estado = (o) => {
    if (!tr || tr.tipo !== 'ingesta') return ''
    if (o === 'boca') return 'ok'
    if (o === 'estomago') return tr.hechos.length ? 'ok' : tr.actual === 'estomago' ? 'actual' : ''
    if (!h) return ''
    if (h.pasos[o]) return h.pasos[o].resultado
    if (h.actual === o) return 'actual'
    return h.fin ? 'saltado' : ''
  }
  const hechos = ORGANOS.filter((o) => ['ok', 'bloqueo', 'alerta', 'info', 'apagado'].includes(estado(o.id))).length
  return (
    <section className="card recorrido-mini">
      <header><span className="cp-ico azul"><Database size={18} /></span><h3>Recorrido del dato</h3>
        {tr?.tipo === 'ingesta' && tr.hechos.length > 1 && <small>{tr.hechos.indexOf(h) + 1} de {tr.hechos.length} datos</small>}</header>
      <ol className="rm-pasos">
        {ORGANOS.map(({ id, t, Ico }) => {
          const e = estado(id)
          const Res = ICO_RES[e]
          return (
            <li key={id} className={`rm-paso e-${e}`}>
              <span>{Res ? <Res size={15} strokeWidth={3} /> : <Ico size={17} />}</span>
              <small>{t}</small>
            </li>
          )
        })}
      </ol>
      <div className="rm-barra"><i style={{ width: `${(hechos / ORGANOS.length) * 100}%` }} /></div>
      {h && <p className="rm-dato">«{h.texto}»</p>}
    </section>
  )
}

// ---------------------------------------------------------------- memoria del agente
export function MemoriaCard() {
  const recuerdos = useStore((s) => s.recuerdos)
  const organos = useStore((s) => s.organos)
  const circulacion = useStore((s) => s.sangre.circulacion)
  const seleccionar = useStore((s) => s.seleccionar)
  const [tab, setTab] = useState('memoria')
  const lista = Object.values(recuerdos).filter((r) => ['sano', 'cuarentena', 'historico'].includes(r.estado)).sort((a, b) => b.creado - a.creado)
  const cuenta = (e) => lista.filter((r) => r.estado === e).length
  return (
    <section className="card memoria-card">
      <header>
        <span className="cp-ico verde"><Database size={18} /></span><h3>Memoria del agente</h3>
        <div className="mc-tabs">
          <button className={tab === 'memoria' ? 'on' : ''} onClick={() => setTab('memoria')}>Recuerdos</button>
          <button className={tab === 'organos' ? 'on' : ''} onClick={() => setTab('organos')}>Órganos</button>
          <button className={tab === 'tiempo' ? 'on' : ''} onClick={() => setTab('tiempo')}>Tiempo</button>
        </div>
      </header>
      {tab === 'tiempo' ? <ViajeTiempo /> : tab === 'memoria' ? (
        <>
          <div className="mc-cifras">
            <span><b>{cuenta('sano')}</b> activos</span><span className="ambar"><b>{cuenta('cuarentena')}</b> cuarentena</span><span className="violeta"><b>{cuenta('historico')}</b> historial</span>
          </div>
          <ul className="mc-lista">
            {lista.length === 0 && <li className="mc-vacio">Todavía no recuerda nada.</li>}
            {lista.map((r) => (
              <li key={r.id} className={`e-${r.estado}`} onClick={() => seleccionar({ tipo: 'recuerdo', id: r.id })}>
                <i style={{ background: colorRecuerdo(r) }} /><span>{r.texto}</span>
                {r.estado !== 'sano' && <em>{r.estado === 'cuarentena' ? 'cuarentena' : 'antes'}</em>}
                {r.marcado_veneno && r.estado === 'sano' && <em className="falso">falso</em>}
              </li>
            ))}
          </ul>
        </>
      ) : (
        <ul className="mc-organos">
          {['higado', 'ganglios', 'rinones', 'corazon'].map((id) => {
            const activo = organos[id]?.activo !== false
            const o = ORGANOS.find((x) => x.id === id)
            return (
              <li key={id}><o.Ico size={16} /><span>{o.t}</span>
                <label className="interruptor"><input type="checkbox" checked={activo} onChange={() => api.alternar(id)} /><span /></label></li>
            )
          })}
          <li><Zap size={16} /><span>Sangre (comunicación)</span>
            <label className="interruptor"><input type="checkbox" checked={circulacion} onChange={() => api.alternar('circulacion')} /><span /></label></li>
        </ul>
      )}
    </section>
  )
}

// ---------------------------------------------------------------- grafo de memoria (fase 2)
export function GrafoCard() {
  const [abierto, setAbierto] = useState(true)
  return (
    <section className={`card grafo-card ${abierto ? '' : 'cerrado'}`}>
      <header onClick={() => setAbierto(!abierto)} title={abierto ? 'Minimizar' : 'Ver el grafo'}>
        <span className="cp-ico azul"><Network size={17} /></span><h3>Grafo de memoria</h3>
        <ChevronDown size={16} className="gc-flecha" />
      </header>
      {abierto && <GrafoMemoria />}
    </section>
  )
}

// ---------------------------------------------------------------- dato clave
export function DatoClave() {
  const e = useStore((s) => s.escenario)
  return (
    <section className="card dato-clave">
      <header><Lightbulb size={22} className="foco" /><h3>{e ? e.titulo.replace(/^\d+\s·\s/, '') : 'Dato clave'}</h3></header>
      <p>{e ? e.explica : 'Cada dato que lee el agente pasa por órganos que deciden si es verdad, si importa y si debe recordarse.'}</p>
    </section>
  )
}
