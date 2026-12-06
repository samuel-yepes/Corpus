// Piezas fijas de la pantalla: guion, cabecera, explicación del paso y resumen de la memoria.
import { useState } from 'react'
import { Activity, ArrowRight, Brain, Check, ChevronRight, House, Lightbulb, LoaderCircle, Play, X } from 'lucide-react'
import { api } from '../api'
import { useStore } from '../store'
import { CAPITULOS, ESTADOS, PASOS, VENTANAS } from '../textos'
import BotonReinicio from './BotonReinicio'
import { hechoActual } from './Seguimiento'

// El paso que se cuenta ahora, el que viene después y cómo lanzarlos
export function useGuion() {
  const hechos = useStore((s) => s.hechosEscenarios)
  const corriendo = useStore((s) => s.escenarioCorriendo)
  const setCorriendo = useStore((s) => s.setEscenarioCorriendo)
  const ultimo = useStore((s) => s.escenario?.id)
  const [error, setError] = useState(false)
  const i = PASOS.findIndex((p) => p.id === (corriendo ?? ultimo))
  const correr = async (id) => {
    if (useStore.getState().escenarioCorriendo) return
    setError(false); setCorriendo(id)
    try { await api.escenario(id) } catch { setCorriendo(null); setError(true) }
  }
  return { hechos, corriendo, correr, error, i, actual: PASOS[i], siguiente: PASOS[i + 1] }
}

const NOMBRE_LLM = { claude: 'Claude', groq: 'Groq' }

// ---------------------------------------------------------------- barra lateral
export function Guion({ guion }) {
  const { hechos, corriendo, correr, siguiente } = guion
  const conectado = useStore((s) => s.conectado)
  const modo = useStore((s) => s.modoLlm)
  return (
    <aside className="sidebar">
      <div className="sb-marca">
        <div className="sb-logo"><Activity size={24} strokeWidth={2.4} /></div>
        <div><h1>ORGANISMO</h1><p>Memoria viva para agentes de IA</p></div>
      </div>
      <Explicacion guion={guion} className="en-barra" />
      <nav className="sb-guion" aria-label="La historia paso a paso">
        {CAPITULOS.map((c, k) => (
          <section key={c.t}>
            <h2>{c.t}</h2>
            {PASOS.map((p, n) => {
              if (p.cap !== k) return null
              const enCurso = corriendo === p.id
              const activo = enCurso || (!corriendo && siguiente?.id === p.id)
              return (
                <button key={p.id} disabled={!!corriendo || !conectado} onClick={() => correr(p.id)} aria-current={activo ? 'step' : undefined}
                        className={`sb-paso ${activo ? 'activo' : ''} ${hechos[p.id] ? 'hecho' : ''}`}>
                  <span className="sb-num">{enCurso ? <LoaderCircle size={13} className="gira" /> : hechos[p.id] ? <Check size={13} strokeWidth={3} /> : n + 1}</span>
                  <span className="sb-txt">{p.t}</span>
                  {activo && !corriendo && <Play size={12} fill="currentColor" />}
                </button>
              )
            })}
          </section>
        ))}
      </nav>
      <p className={`sb-estado ${conectado ? '' : 'mal'}`}><i />{conectado ? `En línea · ${NOMBRE_LLM[modo] ?? 'modo local'}` : 'Sin conexión'}</p>
    </aside>
  )
}

// ---------------------------------------------------------------- cabecera
const FASES = [
  { t: 'Entrada', organos: ['boca', 'estomago'] }, { t: 'Evaluación', organos: ['higado', 'ganglios', 'rinones'] },
  { t: 'Prioridad', organos: ['corazon'] }, { t: 'Resultado', organos: ['cerebro'] },
]
export function Fases() {
  const tr = useStore((s) => s.traza)
  const h = tr?.tipo === 'ingesta' ? hechoActual(tr) : null
  let actual = tr?.tipo === 'ingesta' ? 0 : -1
  if (h) FASES.forEach((f, i) => { if (f.organos.some((o) => h.pasos[o] || h.actual === o)) actual = i })
  if (h?.fin) actual = 4
  const mala = h?.fin && !['guardada', 'reforzada'].includes(h.fin)
  return (
    <ol className="fases" aria-label="Fase del dato">
      {FASES.map((f, i) => {
        const hecha = i < actual
        const no = i === 3 && hecha && mala
        return <li key={f.t} className={`fase ${hecha ? 'hecha' : i === actual ? 'actual' : ''} ${no ? 'mala' : ''}`}>
          <span>{no ? <X size={14} strokeWidth={3} /> : hecha ? <Check size={14} strokeWidth={3} /> : i + 1}</span><b>{f.t}</b></li>
      })}
    </ol>
  )
}

export function Cabecera({ abrir }) {
  const setVista = useStore((s) => s.setVista)
  return (
    <header className="cab-demo">
      <button className="cab-redondo" aria-label="Volver a la portada" title="Volver a la portada" onClick={() => setVista('inicio')}><House size={18} /></button>
      <nav className="cab-acciones" aria-label="Más información">
        {VENTANAS.filter((v) => v.id !== 'memoria').map(({ id, t, Ico }) => <button key={id} aria-haspopup="dialog" onClick={() => abrir(id)}><Ico size={17} />{t}</button>)}
      </nav>
    </header>
  )
}

// ---------------------------------------------------------------- qué cuenta este paso, y el botón para seguir
// (en pantallas anchas va en la barra azul; en móvil, arriba del todo)
export function Explicacion({ className, guion: { corriendo, correr, error, i, actual, siguiente } }) {
  const n = useStore((s) => Object.keys(s.recuerdos).length)
  const conectado = useStore((s) => s.conectado)
  return (
    <section className={`card explicacion ${className}`} aria-live="polite">
      <Lightbulb size={26} className="foco" />
      <div className="ex-texto">
        {actual
          ? <><small>Paso {i + 1} de {PASOS.length}</small><h3>{actual.t}</h3><p>{corriendo ? actual.antes : actual.idea}</p></>
          : <><h3>Así decide una IA qué recordar</h3><p>Cada dato que lee pasa por estos órganos antes de guardarse, para que nadie le cuele un recuerdo falso. Sigue la historia de Ana y míralo.</p></>}
        {error && <p className="rojo">No se pudo iniciar. Comprueba que el servidor está encendido.</p>}
      </div>
      <div className="ex-botones">
        <button className="bt bt-azul bt-grande" disabled={!!corriendo || !conectado} onClick={() => correr((siguiente ?? PASOS[0]).id)}>
          {corriendo ? <><LoaderCircle size={17} className="gira" /> Mira el cuerpo…</>
            : !actual ? <><Play size={15} fill="currentColor" /> Empezar</>
              : siguiente ? <>Siguiente paso <ArrowRight size={17} /></> : 'Volver al paso 1'}
        </button>
        {!actual && n > 0 && <BotonReinicio texto="Borrar lo guardado antes" className="bt bt-texto" />}
      </div>
    </section>
  )
}

// ---------------------------------------------------------------- memoria, resumida
export function MemoriaResumen({ abrir }) {
  const recuerdos = useStore((s) => s.recuerdos)
  const cuenta = (e) => Object.values(recuerdos).filter((r) => r.estado === e).length
  return (
    <button className="card memoria-resumen" aria-haspopup="dialog" onClick={() => abrir('memoria')}>
      <span className="cp-ico"><Brain size={19} /></span>
      <span className="mr-texto"><b>Memoria del agente</b>
        <span className="mr-cifras">{['sano', 'cuarentena', 'historico'].map((e) => <span key={e} className={`f-${e}`}><b>{cuenta(e)}</b> {{ sano: 'activos' }[e] ?? ESTADOS[e].t.toLowerCase()}</span>)}</span></span>
      <span className="mr-ver">Ver <ChevronRight size={16} /></span>
    </button>
  )
}
