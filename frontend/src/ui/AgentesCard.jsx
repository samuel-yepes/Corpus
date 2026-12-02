// Fase 3 · Los agentes que comparten la memoria: confianza, venenos, permisos y aislamiento en vivo.
import { useEffect, useState } from 'react'
import { Bot, ChevronDown, Mail, Play, ShieldAlert, ShieldCheck, ShoppingCart, Users } from 'lucide-react'
import { api } from '../api'
import { useStore } from '../store'

const ICONO = { asistente: Bot, correo: Mail, compras: ShoppingCart }

export default function AgentesCard() {
  const [abierto, setAbierto] = useState(true)
  const [agentes, setAgentes] = useState([])
  const recuerdos = useStore((s) => s.recuerdos)
  const chat = useStore((s) => s.chat.length)
  const anticuerpos = useStore((s) => s.anticuerpos.length)
  const corriendo = useStore((s) => s.escenarioCorriendo)
  const setCorriendo = useStore((s) => s.setEscenarioCorriendo)
  const ejecutar = async (id) => {
    setCorriendo(id)
    try { await api.escenario(id) } catch { setCorriendo(null) }
  }

  const firma = Object.values(recuerdos).map((r) => r.id + r.estado).join('|')
  useEffect(() => {
    const t = setTimeout(() => api.agentes().then(setAgentes).catch(() => {}), 400)
    return () => clearTimeout(t)
  }, [firma, chat, anticuerpos])

  return (
    <section className={`card agentes-card ${abierto ? '' : 'cerrado'}`}>
      <header onClick={() => setAbierto(!abierto)} title={abierto ? 'Minimizar' : 'Ver los agentes'}>
        <span className="cp-ico azul"><Users size={17} /></span><h3>Agentes</h3>
        <ChevronDown size={16} className="gc-flecha" />
      </header>
      {abierto && (
        <>
          <ul className="ag-lista">
            {agentes.map((a) => {
              const Ico = ICONO[a.id] ?? Bot
              const nivel = a.comprometido ? 'mal' : a.confianza < 0.9 ? 'regular' : 'bien'
              return (
                <li key={a.id} className={nivel} title={`${a.rol}\nEscribe: ${a.escribe.join(', ')}\nLee: ${a.lee.join(', ')}`}>
                  <span className="ag-ico"><Ico size={15} /></span>
                  <div className="ag-cuerpo">
                    <div className="ag-fila">
                      <b>{a.nombre}</b>
                      {a.comprometido
                        ? <em className="ag-chip mal"><ShieldAlert size={11} /> aislado</em>
                        : a.protegido_por_otros > 0 && <em className="ag-chip bien"><ShieldCheck size={11} /> inmunidad ×{a.protegido_por_otros}</em>}
                    </div>
                    <div className="ag-fila2">
                    <div className="ag-barra" title={`Confianza ${Math.round(a.confianza * 100)}%`}><i style={{ width: `${a.confianza * 100}%` }} /></div>
                    <small>
                      {a.recuerdos} recuerdo{a.recuerdos === 1 ? '' : 's'}
                      {a.venenos > 0 && <> · <span className="rojo">{a.venenos} veneno{a.venenos === 1 ? '' : 's'}</span></>}
                      {a.denegados > 0 && <> · {a.denegados} sin permiso</>}
                      {a.aislados > 0 && <> · {a.aislados} aislado{a.aislados === 1 ? '' : 's'}</>}
                    </small>
                    </div>
                  </div>
                </li>
              )
            })}
          </ul>
          <button className="ag-simular" disabled={!!corriendo} onClick={() => ejecutar('multiagente')}>
            <Play size={13} /> {corriendo === 'multiagente' ? 'Ataque en curso…' : 'Simular ataque por Correo'}
          </button>
        </>
      )}
    </section>
  )
}
