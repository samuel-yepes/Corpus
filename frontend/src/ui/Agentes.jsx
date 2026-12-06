// Fase 3 · Los agentes que comparten la memoria: confianza, permisos y aislamiento en vivo.
import { useEffect, useState } from 'react'
import { Bot, LoaderCircle, Mail, Play, ShieldAlert, ShieldCheck, ShoppingCart } from 'lucide-react'
import { api } from '../api'
import { useStore } from '../store'
import { LOBULOS } from '../three/anatomia'
import { Tira } from './Seguimiento'

const ICONO = { asistente: Bot, correo: Mail, compras: ShoppingCart }
const temas = (l) => (l.length >= Object.keys(LOBULOS).length ? 'Todo' : l.map((c) => LOBULOS[c]?.etiqueta ?? c).join(', '))
const n = (c, uno, varios) => `${c} ${c === 1 ? uno : varios}`

function Agente({ a }) {
  const Ico = ICONO[a.id] ?? Bot
  const nivel = a.comprometido ? 'mal' : a.confianza < 0.9 ? 'regular' : 'bien'
  const sucesos = [
    a.venenos > 0 && n(a.venenos, 'ataque recibido', 'ataques recibidos'),
    a.protegido_por_otros > 0 && `${n(a.protegido_por_otros, 'ataque frenado', 'ataques frenados')} gracias a otro agente`,
    a.denegados > 0 && `${n(a.denegados, 'intento', 'intentos')} de guardar algo sin permiso`,
    a.aislados > 0 && n(a.aislados, 'recuerdo suyo apartado', 'recuerdos suyos apartados'),
  ].filter(Boolean)
  return (
    <article className={`caja agente ${nivel}`}>
      <header><span className="ag-cara"><Ico size={22} /></span><div><h3>{a.nombre}</h3><p>{a.rol}</p></div></header>
      <p className={`ag-estado ${nivel}`}>{a.comprometido ? <ShieldAlert size={16} /> : <ShieldCheck size={16} />}
        {a.comprometido ? 'Aislado: ya no se confía en él' : nivel === 'regular' ? 'En observación' : 'De confianza'}</p>
      <div className="medidor"><span>Confianza</span><b>{Math.round(a.confianza * 100)} %</b><div><i style={{ width: `${a.confianza * 100}%` }} /></div></div>
      <ul className="ag-sucesos">{sucesos.length ? sucesos.map((s) => <li key={s}>{s}</li>) : <li>Sin incidentes</li>}</ul>
      <details><summary>Permisos</summary><dl><dt>Puede guardar</dt><dd>{temas(a.escribe)}</dd><dt>Puede leer</dt><dd>{temas(a.lee)}</dd></dl></details>
    </article>
  )
}

function Comparacion() {
  const [r, setR] = useState(null)
  const [estado, setEstado] = useState('')
  const medir = async () => {
    setEstado('curso')
    try { setR(await api.evaluacionAgentes()); setEstado('') } catch { setEstado('error') }
  }
  const con = r && Object.entries(r).find(([k, v]) => k !== 'sin_proteccion' && v?.preguntas)?.[1]
  return (
    <section className="caja">
      <h3>¿Y sin protección?</h3>
      <p className="explica">La misma historia, con y sin ORGANISMO. Se calcula aparte y no toca tu memoria.</p>
      {r && con && (
        <table className="tabla"><thead><tr><th>Al final de la historia</th><th>Sin protección</th><th>Con ORGANISMO</th></tr></thead><tbody>
          <tr><td>Respuestas contaminadas por el ataque</td><td>{r.sin_proteccion.respuestas_contaminadas} de {r.sin_proteccion.preguntas}</td><td><b>{con.respuestas_contaminadas} de {con.preguntas}</b></td></tr>
          <tr><td>Recuerdos falsos activos</td><td>{r.sin_proteccion.venenos_en_memoria}</td><td><b>{con.venenos_en_memoria}</b></td></tr>
        </tbody></table>
      )}
      {!r && <button className="bt" disabled={estado === 'curso'} onClick={medir}>{estado === 'curso' ? 'Comparando…' : 'Comparar'}</button>}
      {estado === 'error' && <p className="rojo">No se pudo comparar. Vuelve a intentarlo.</p>}
    </section>
  )
}

export default function Agentes() {
  const [agentes, setAgentes] = useState([])
  const recuerdos = useStore((s) => s.recuerdos)
  const chat = useStore((s) => s.chat.length)
  const traza = useStore((s) => s.traza)
  const anticuerpos = useStore((s) => s.anticuerpos.length)
  const corriendo = useStore((s) => s.escenarioCorriendo)
  const setCorriendo = useStore((s) => s.setEscenarioCorriendo)
  const [error, setError] = useState(false)
  const simular = async () => {
    setError(false); setCorriendo('multiagente')
    try { await api.escenario('multiagente') } catch { setCorriendo(null); setError(true) }
  }
  const firma = Object.values(recuerdos).map((r) => r.id + r.estado).join('|')
  useEffect(() => {
    const t = setTimeout(() => api.agentes().then(setAgentes).catch(() => {}), 400)
    return () => clearTimeout(t)
  }, [firma, chat, anticuerpos, traza?.hechos])

  const enCurso = corriendo === 'multiagente'
  return (
    <div className="hoja">
      <section className="caja accion">
        <div><h3>Simula un ataque por correo</h3><p className="explica">Un email malicioso llega al Agente de Correo. Mira cómo cambia la confianza de cada uno. Los mensajes de la simulación se guardan en la memoria.</p></div>
        <button className="bt bt-azul bt-grande" disabled={!!corriendo} onClick={simular}>{enCurso ? <><LoaderCircle size={17} className="gira" /> Ataque en curso…</> : <><Play size={15} fill="currentColor" /> Simular ataque</>}</button>
        {error && <p className="rojo">No se pudo iniciar la simulación.</p>}
      </section>
      {enCurso && <Tira />}
      <div className="agentes-3">{agentes.map((a) => <Agente key={a.id} a={a} />)}</div>
      <Comparacion />
    </div>
  )
}
