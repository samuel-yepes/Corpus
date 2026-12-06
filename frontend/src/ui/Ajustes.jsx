// Ajustes: servicios conectados, ritmo, órganos, tiempo y borrado, todo con su explicación.
import { useEffect, useState } from 'react'
import { Database, ExternalLink, FastForward, MessageSquareText, Moon, Search, Zap } from 'lucide-react'
import { api } from '../api'
import { useStore } from '../store'
import { ORGANOS } from '../textos'
import BotonReinicio from './BotonReinicio'

const NOMBRE = { groq: 'Groq', claude: 'Claude' }

function servicios(s) {
  const pg = s.base_de_datos.startsWith('PostgreSQL')
  const ram = s.base_de_datos.startsWith('memoria')
  const rechazada = NOMBRE[s.llm_clave_rechazada]
  return [
    { Ico: MessageSquareText, t: 'Entender y responder', ahora: NOMBRE[s.llm] ?? 'Reglas propias', tono: rechazada || s.llm_errores ? 'alerta' : 'ok',
      que: 'Los órganos lo usan para juzgar cada dato y el agente, para redactar la respuesta.',
      nota: rechazada ? `${rechazada} rechazó la clave. Pon una nueva en backend/.env y reinicia el servidor.`
        : NOMBRE[s.llm] ? (s.llm_errores ? `${s.llm_errores} llamadas fallaron y se resolvieron con las reglas propias.` : 'Si falla, siguen funcionando las reglas propias.')
          : 'Funciona sin internet. Para respuestas más naturales, añade GROQ_API_KEY en backend/.env.' },
    { Ico: Search, t: 'Encontrar recuerdos parecidos', ahora: s.embeddings.includes('gemini') ? 'Gemini' : s.embeddings.startsWith('lex') ? 'Buscador propio' : s.embeddings, tono: 'ok',
      que: 'Compara frases para saber qué recuerdo responde a cada pregunta.',
      nota: s.embeddings.includes('gemini') ? 'Compara por significado.' : 'Compara sobre todo por palabras. Para comparar por significado, añade GEMINI_API_KEY en backend/.env.' },
    { Ico: Database, t: 'Guardar la memoria', ahora: pg ? 'Postgres (Supabase)' : ram ? 'Memoria temporal' : 'Archivo SQLite', tono: ram ? 'alerta' : 'ok',
      que: 'Donde quedan los recuerdos aunque cierres la web.',
      nota: pg ? 'Está en la nube.' : ram ? 'Se borra al apagar el servidor.' : 'Está en este equipo. Para usar Supabase, añade DATABASE_URL en backend/.env.' },
  ]
}

function Interruptor({ activo, alCambiar, Ico, t, desc }) {
  return (
    <label className="fila-int"><Ico size={20} /><span><b>{t}</b><small>{desc}</small></span>
      <input type="checkbox" role="switch" checked={activo} onChange={alCambiar} /></label>
  )
}

export default function Ajustes() {
  const [salud, setSalud] = useState(null)
  const [error, setError] = useState('')
  const [hecho, setHecho] = useState('')
  const organos = useStore((s) => s.organos)
  const circulacion = useStore((s) => s.sangre.circulacion)
  const durmiendo = useStore((s) => s.sangre.durmiendo)
  const conectado = useStore((s) => s.conectado)
  const paso = useStore((s) => s.paso)
  const dias = useStore((s) => s.dias)
  const nivel = paso >= 2.2 ? 'lenta' : paso >= 1.2 ? 'normal' : 'rapida'
  useEffect(() => { api.salud().then(setSalud).catch(() => setSalud(false)) }, [conectado])
  const hacer = (fn, listo = '') => async () => {
    setError(''); setHecho('')
    try { await fn(); setHecho(listo) } catch { setError('No se pudo aplicar el cambio. Comprueba que el servidor está encendido.') }
  }
  return (
    <div className="hoja ajustes">
      {error && <p className="rojo" role="alert">{error}</p>}
      <section className="caja">
        <h3>Servicios conectados</h3>
        {salud ? (
          <ul className="servicios">{servicios(salud).map(({ Ico, t, ahora, tono, que, nota }) => (
            <li key={t}><Ico size={22} /><div><b>{t}</b><p>{que}</p><small>{nota}</small></div><em className={`eti t-${tono}`}>{ahora}</em></li>
          ))}</ul>
        ) : <p className="explica">{salud === false ? 'El servidor no responde.' : 'Consultando…'}</p>}
        <a className="enlace" href="#datos" target="_blank" rel="noreferrer">Ver las tablas de la base de datos <ExternalLink size={14} /></a>
      </section>

      <section className="caja">
        <h3>Ritmo de la animación</h3>
        <div className="segmento">{[['lenta', 'Lento'], ['normal', 'Normal'], ['rapida', 'Rápido']].map(([id, t]) => (
          <button key={id} aria-pressed={nivel === id} className={nivel === id ? 'on' : ''} onClick={hacer(() => api.velocidad(id))}>{t}</button>))}</div>
      </section>

      <section className="caja">
        <h3>Órganos</h3>
        <p className="explica">Apaga uno y repite un ataque: verás para qué servía.</p>
        {ORGANOS.filter((o) => o.sin).map((o) => {
          const activo = organos[o.id]?.activo !== false
          return <Interruptor key={o.id} Ico={o.Ico} t={o.t} desc={activo ? o.que : o.sin} activo={activo} alCambiar={hacer(() => api.alternar(o.id))} />
        })}
        <Interruptor Ico={Zap} t="Sangre" desc={circulacion ? 'Los órganos se avisan entre sí cuando hay peligro.' : 'Cada órgano trabaja sin saber qué ven los demás.'}
                     activo={circulacion} alCambiar={hacer(() => api.alternar('circulacion'))} />
      </section>

      <section className="caja">
        <h3>Paso del tiempo</h3>
        <div className="fila-accion"><div><b>Dormir</b><p>Junta recuerdos parecidos y elimina los caducados y los que sigan por revisar.</p></div>
          <button className="bt" disabled={durmiendo} onClick={hacer(api.dormir, '')}><Moon size={16} /> {durmiendo ? 'Durmiendo…' : 'Dormir ahora'}</button></div>
        <div className="fila-accion"><div><b>Avanzar 30 días</b><p>Simula que pasa un mes para ver qué caduca.{dias > 0 && ` Llevas ${Math.round(dias)} días adelantados.`}</p></div>
          <button className="bt" onClick={hacer(() => api.tiempo(30), 'Han pasado 30 días.')}><FastForward size={16} /> Avanzar</button></div>
        {hecho && <p className="verde" role="status">{hecho}</p>}
      </section>

      <section className="caja">
        <h3>Empezar de cero</h3>
        <p className="explica">Borra todos los recuerdos y lo aprendido de los ataques.</p>
        <BotonReinicio />
      </section>
    </div>
  )
}
