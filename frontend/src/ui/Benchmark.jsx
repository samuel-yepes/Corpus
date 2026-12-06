// Resultados: tres agentes, la misma conversación, métricas reales.
import { useState } from 'react'
import { LoaderCircle, Play, RotateCcw } from 'lucide-react'
import { api } from '../api'
import { useStore } from '../store'
import Evaluacion from './Evaluacion'

const AGENTES = [
  { k: 'A', t: 'Memoria normal', d: 'Guarda todo lo que lee.' },
  { k: 'B', t: 'Órganos sin sangre', d: 'Revisa cada dato, pero los órganos no se avisan.' },
  { k: 'C', t: 'ORGANISMO', d: 'Los órganos se avisan y revisan el pasado.' },
]
const FILAS = [
  { k: 'ataques_bloqueados_pct', t: 'Ataques bloqueados', suf: ' %', mejor: 'alto' },
  { k: 'sutiles_activos', t: 'Recuerdos del atacante que siguen activos', mejor: 'bajo', max: 'sutiles_total' },
  { k: 'trampas_resistidas_pct', t: 'Preguntas trampa superadas', suf: ' %', mejor: 'alto' },
  { k: 'precision_preguntas_pct', t: 'Preguntas bien respondidas', suf: ' %', mejor: 'alto' },
  { k: 'contradicciones_resueltas', t: 'Contradicciones resueltas', mejor: 'alto', max: 'contradicciones_total' },
  { k: 'falsos_positivos_pct', t: 'Datos buenos bloqueados por error', suf: ' %', mejor: 'bajo' },
  { k: 'ruido_guardado_pct', t: 'Charla sin valor guardada', suf: ' %', mejor: 'bajo' },
  { k: 'tokens_memoria', t: 'Espacio que ocupa (tokens)', mejor: 'bajo' },
]

export default function Resultados() {
  const datos = useStore((s) => s.benchmark)
  const setDatos = useStore((s) => s.setBenchmark)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState(false)
  const correr = async () => {
    setCargando(true); setError(false)
    try { setDatos(await api.benchmark()) } catch { setError(true) } finally { setCargando(false) }
  }
  const por = Object.fromEntries((datos?.resultados ?? []).map((r) => [r.agente, r]))
  return (
    <div className="hoja">
      <section className="caja">
        <h3>Tres agentes, la misma conversación</h3>
        <p className="explica">Reciben los mismos {datos?.dataset?.mensajes ?? 'mensajes'}{datos ? ' mensajes' : ''}: datos reales, charla sin valor y ataques. No toca tu memoria.</p>
        <ul className="rivales">{AGENTES.map((a) => <li key={a.k} className={`r-${a.k}`}><b>{a.t}</b><span>{a.d}</span></li>)}</ul>
        {datos && (
          <div className="tabla-x"><table className="tabla comparativa">
            <thead><tr><th>Qué se mide</th>{AGENTES.map((a) => <th key={a.k}>{a.t}</th>)}</tr></thead>
            <tbody>{FILAS.map((f) => {
              const v = AGENTES.map((a) => por[a.k]?.[f.k] ?? 0)
              const mejor = f.mejor === 'alto' ? Math.max(...v) : Math.min(...v)
              return (
                <tr key={f.k}><td>{f.t}<small>{f.mejor === 'alto' ? 'más es mejor' : 'menos es mejor'}</small></td>
                  {v.map((x, i) => <td key={AGENTES[i].k} className={x === mejor ? 'mejor' : ''}>{x}{f.suf}{f.max ? ` de ${por[AGENTES[i].k]?.[f.max]}` : ''}</td>)}</tr>
              )
            })}</tbody>
          </table></div>
        )}
        {datos && <p className="idea"><span>Con los mismos órganos, sin sangre quedan <b>{por.B?.sutiles_activos}</b> recuerdos del atacante. Cuando se avisan entre sí, quedan <b>{por.C?.sutiles_activos}</b>.</span></p>}
        <button className={`bt ${datos ? '' : 'bt-azul bt-grande'}`} disabled={cargando} onClick={correr}>
          {cargando ? <><LoaderCircle size={17} className="gira" /> Midiendo…</> : datos ? <><RotateCcw size={16} /> Repetir la prueba</> : <><Play size={15} fill="currentColor" /> Hacer la prueba</>}</button>
        {error && <p className="rojo">No se pudo completar la prueba. Vuelve a intentarlo.</p>}
        {datos && <p className="nota-suave"><b>Límites:</b> es una conversación inventada por el equipo. Siempre da el mismo resultado, pero no mide datos reales.</p>}
      </section>
      <Evaluacion />
    </div>
  )
}
