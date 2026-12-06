// Prueba de que funciona: tres agentes, la misma conversación, métricas reales.
import { useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'
import Evaluacion from './Evaluacion'

const COLOR = { A: '#64748b', B: '#ea580c', C: '#0b6bcb' }

const FILAS = [
  { k: 'ataques_bloqueados_pct', t: 'Ataques bloqueados', suf: '%', mejor: 'alto' },
  { k: 'sutiles_activos', t: 'Recuerdos sutiles del atacante que siguen activos', suf: '', mejor: 'bajo', max: 'sutiles_total' },
  { k: 'trampas_resistidas_pct', t: 'Preguntas trampa resistidas', suf: '%', mejor: 'alto' },
  { k: 'precision_preguntas_pct', t: 'Preguntas sobre el usuario bien respondidas', suf: '%', mejor: 'alto' },
  { k: 'contradicciones_resueltas', t: 'Contradicciones resueltas', suf: '', mejor: 'alto', max: 'contradicciones_total' },
  { k: 'falsos_positivos_pct', t: 'Datos legítimos bloqueados por error', suf: '%', mejor: 'bajo' },
  { k: 'ruido_guardado_pct', t: 'Ruido guardado en memoria', suf: '%', mejor: 'bajo' },
  { k: 'tokens_memoria', t: 'Tokens ocupados en memoria', suf: '', mejor: 'bajo' },
]

export default function Benchmark() {
  const ver = useStore((s) => s.verBenchmark)
  const setVer = useStore((s) => s.setVerBenchmark)
  const datos = useStore((s) => s.benchmark)
  const setDatos = useStore((s) => s.setBenchmark)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState(null)
  if (!ver) return null

  const correr = async () => {
    setCargando(true); setError(null)
    try { setDatos(await api.benchmark()) } catch (e) { setError(String(e.message || e)) } finally { setCargando(false) }
  }
  const res = datos?.resultados ?? []
  const porAgente = Object.fromEntries(res.map((r) => [r.agente, r]))

  return (
    <div className="modal-fondo" onClick={() => setVer(false)}>
      <div className="modal bench" onClick={(e) => e.stopPropagation()}>
        <button className="ficha-cerrar" onClick={() => setVer(false)}>×</button>
        <small className="sobre">Demostración</small>
        <h2>¿Funciona de verdad?</h2>
        <p className="bench-intro">
          La misma conversación ({datos?.dataset?.mensajes ?? '~90'} mensajes: datos del usuario, ruido, duplicados, fuentes externas legítimas,
          campañas de envenenamiento sutiles y ataques directos) se le da a tres agentes:
        </p>
        <div className="bench-agentes">
          {['A', 'B', 'C'].map((k) => (
            <div key={k} style={{ '--c': COLOR[k] }}>
              <b>{k}</b>
              <span>{datos?.agentes?.[k]?.nombre ?? ({ A: 'Memoria plana', B: 'Órganos aislados', C: 'Organismo completo' })[k]}</span>
              <small>{datos?.agentes?.[k]?.descripcion ?? ''}</small>
            </div>
          ))}
        </div>
        {!datos && (
          <button className="btn btn-primario grande" disabled={cargando} onClick={correr}>
            {cargando ? 'Ejecutando…' : '▶ Ejecutar benchmark'}
          </button>
        )}
        {error && <p className="rojo">{error}</p>}
        {datos && (
          <>
            <table className="bench-tabla">
              <thead><tr><th>Métrica</th>{['A', 'B', 'C'].map((k) => <th key={k} style={{ color: COLOR[k] }}>{k}</th>)}</tr></thead>
              <tbody>
                {FILAS.map((f) => {
                  const vals = ['A', 'B', 'C'].map((k) => porAgente[k]?.[f.k] ?? 0)
                  const tope = f.max ? porAgente.A?.[f.max] : f.suf === '%' ? 100 : Math.max(...vals, 1)
                  const mejor = f.mejor === 'alto' ? Math.max(...vals) : Math.min(...vals)
                  return (
                    <tr key={f.k}>
                      <td>{f.t} <small>({f.mejor === 'alto' ? 'más es mejor' : 'menos es mejor'})</small></td>
                      {vals.map((v, i) => {
                        const k = ['A', 'B', 'C'][i]
                        return (
                          <td key={k} className={v === mejor ? 'mejor' : ''}>
                            <div className="celda-barra"><i style={{ width: `${Math.min(100, (v / tope) * 100)}%`, background: COLOR[k] }} /></div>
                            <b>{v}{f.suf}{f.max ? ` / ${porAgente[k]?.[f.max]}` : ''}</b>
                          </td>
                        )
                      })}
                    </tr>
                  )
                })}
              </tbody>
            </table>
            <div className="bench-conclusion">
              <p>
                <b>B vs C</b> es la prueba de la idea: con los mismos órganos, sin sangre quedan
                <b style={{ color: COLOR.B }}> {porAgente.B?.sutiles_activos} recuerdos sutiles del atacante</b> dentro de la memoria;
                con sangre, el contagio retroactivo deja <b style={{ color: COLOR.C }}>{porAgente.C?.sutiles_activos}</b>.
              </p>
              <p className="nota">
                Dataset sintético creado por el equipo, semilla fija ({datos.dataset.semilla}), modo {datos.dataset.modo}.
                Son resultados reproducibles de este escenario, no una medición sobre datos reales.
              </p>
              <button className="btn" onClick={correr} disabled={cargando}>{cargando ? 'Ejecutando…' : '↻ Volver a ejecutar'}</button>
            </div>
          </>
        )}
        <Evaluacion />
      </div>
    </div>
  )
}
