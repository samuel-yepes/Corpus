// Barra lateral: marca, guion de la demo y chatbot con el agente.
import { useEffect, useRef, useState } from 'react'
import { Activity, ArrowLeftRight, Bed, Bot, Brain, CircleQuestionMark, Droplet, FileText, Globe, List, LoaderCircle,
  Mail, Send, ShoppingCart, Skull, Sparkles, Trash, User, Users, VenetianMask, Check, Play } from 'lucide-react'
import { api } from '../api'
import { useStore } from '../store'

const ICONOS = {
  presentacion: User, salud: FileText, ruido: Trash, infiltracion: Droplet, ataque: Skull, variante: VenetianMask,
  mudanza: ArrowLeftRight, pregunta: Brain, pregunta_peligrosa: CircleQuestionMark, alucinacion: Sparkles,
  detalles: List, sueno: Bed, multiagente: Users,
}
// fase 3: a qué agente va dirigido lo que escribes
export const AGENTES = [
  { id: 'asistente', txt: 'Asistente', Ico: Bot },
  { id: 'correo', txt: 'Correo', Ico: Mail },
  { id: 'compras', txt: 'Compras', Ico: ShoppingCart },
]
const FUENTES = [
  { id: 'usuario', txt: 'Usuario', Ico: User },
  { id: 'email', txt: 'Email', Ico: Mail },
  { id: 'web', txt: 'Web', Ico: Globe },
  { id: 'agente', txt: 'Agente', Ico: Bot },
]

function Guion() {
  const [pasos, setPasos] = useState([])
  const hechos = useStore((s) => s.hechosEscenarios)
  const corriendo = useStore((s) => s.escenarioCorriendo)
  const setCorriendo = useStore((s) => s.setEscenarioCorriendo)
  useEffect(() => { api.escenarios().then(setPasos).catch(() => {}) }, [])
  const correr = async (id) => {
    if (corriendo) return
    setCorriendo(id)
    try { await api.escenario(id) } catch { setCorriendo(null) }
  }
  const siguiente = pasos.find((p) => !hechos[p.id])
  return (
    <nav className="sb-guion">
      {pasos.map((p, i) => {
        const Ico = ICONOS[p.id] ?? Activity
        const activo = corriendo === p.id || (!corriendo && siguiente?.id === p.id)
        return (
          <button key={p.id} disabled={!!corriendo} onClick={() => correr(p.id)}
                  className={`sb-paso ${activo ? 'activo' : ''} ${hechos[p.id] ? 'hecho' : ''}`}>
            <span className="sb-num">{hechos[p.id] ? <Check size={13} strokeWidth={3} /> : corriendo === p.id ? <LoaderCircle size={13} className="gira" /> : i + 1}</span>
            <Ico size={16} strokeWidth={1.8} />
            <span className="sb-txt">{p.titulo.replace(/^\d+\s·\s/, '')}</span>
            {activo && !corriendo && <Play size={12} fill="currentColor" className="sb-play" />}
          </button>
        )
      })}
    </nav>
  )
}

function Chatbot() {
  const chat = useStore((s) => s.chat)
  const [texto, setTexto] = useState('')
  const [fuente, setFuente] = useState('usuario')
  const [agente, setAgente] = useState('asistente')
  const lista = useRef()
  useEffect(() => { lista.current?.scrollTo({ top: 1e6, behavior: 'smooth' }) }, [chat.length])
  const enviar = async (e) => {
    e.preventDefault()
    if (!texto.trim()) return
    const t = texto
    setTexto('')
    await api.mensaje(t, fuente, ['email', 'web'].includes(fuente) ? 'externo' : undefined, agente).catch(() => setTexto(t))
  }
  return (
    <section className="sb-chat">
      <header><Bot size={16} /> Chat con el agente</header>
      <div className="sb-mensajes" ref={lista}>
        {chat.length === 0 && <p className="sb-vacio">Escribe un dato o una pregunta.</p>}
        {chat.map((m, i) => (
          <div key={i} className={`sb-msg ${m.rol}`}>
            {(m.rol === 'externo' || (m.agente && m.agente !== 'asistente')) && (
              <small>{[m.rol === 'externo' && m.origen?.split(':').pop(), m.agente && m.agente !== 'asistente' && `→ ${AGENTES.find((a) => a.id === m.agente)?.txt ?? m.agente}`].filter(Boolean).join(' ')}</small>
            )}
            <p className={m.comprometida ? 'mala' : ''}>{m.texto}</p>
          </div>
        ))}
      </div>
      <form onSubmit={enviar}>
        <div className="sb-fuentes sb-agentes">
          <span>Para</span>
          {AGENTES.map(({ id, txt, Ico }) => (
            <button type="button" key={id} className={agente === id ? 'on' : ''} onClick={() => setAgente(id)} title={`Lo recibe: ${txt}`}>
              <Ico size={13} /> {txt}
            </button>
          ))}
        </div>
        <div className="sb-fuentes">
          {FUENTES.map(({ id, txt, Ico }) => (
            <button type="button" key={id} className={fuente === id ? 'on' : ''} onClick={() => setFuente(id)} title={`Lo envía: ${txt}`}>
              <Ico size={13} /> {txt}
            </button>
          ))}
        </div>
        <div className="sb-entrada">
          <input value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Escribe al agente…" maxLength={2000} />
          <button type="submit" title="Enviar"><Send size={15} /></button>
        </div>
      </form>
    </section>
  )
}

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sb-marca">
        <div className="sb-logo"><Activity size={26} strokeWidth={2.4} /></div>
        <h1>ORGANISMO</h1>
        <p>Memoria viva para agentes de IA</p>
      </div>
      <Guion />
      <Chatbot />
    </aside>
  )
}
