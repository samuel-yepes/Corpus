// Lo que está pasando ahora mismo con un mensaje, órgano por órgano.
import { Activity, Check, ExclamationMark, LoaderCircle, Minus, X, Zap } from 'lucide-react'
import { useStore } from '../store'
import { FIN, ORGANOS, deQuien } from '../textos'

const ICO = { ok: Check, bloqueo: X, alerta: ExclamationMark, info: Minus, apagado: Minus, actual: LoaderCircle }
const DECIDIDO = ['ok', 'bloqueo', 'alerta', 'info', 'apagado']

// El dato que se sigue: el que aún viaja o, si no, el último
export const hechoActual = (tr) => tr?.hechos?.find((h) => !h.fin) ?? tr?.hechos?.[tr.hechos.length - 1] ?? null

function estadoDe(o, tr, h) {
  if (o === 'boca') return h?.fin === 'denegada' ? 'bloqueo' : 'ok'
  if (o === 'estomago') return tr.hechos.length ? 'ok' : tr.actual === 'estomago' ? 'actual' : ''
  if (!h) return ''
  if (h.pasos[o]) return h.pasos[o].resultado
  if (h.actual === o) return 'actual'
  return h.fin ? 'saltado' : ''
}

// Lo que respondió cada órgano; si todavía no le toca, su pregunta
function detalle(id, q, e, tr, h) {
  if (id === 'boca' && e === 'ok') return `Viene de: ${tr.fuente === 'usuario' ? 'el usuario' : deQuien(tr.origen, tr.fuente).toLowerCase()}`
  if (id === 'estomago' && e === 'ok') return tr.hechos.length === 1 ? 'Contiene un solo dato' : `Lo separa en ${tr.hechos.length} partes`
  if (e === 'saltado') return 'No hizo falta'
  return h?.pasos[id]?.texto ?? q
}

const Punto = ({ e, Ico }) => {
  const Res = ICO[e] ?? Ico
  return <span className="sg-punto"><Res size={15} strokeWidth={DECIDIDO.includes(e) ? 3 : 2} className={e === 'actual' ? 'gira' : ''} /></span>
}

export function Cascada({ tr }) {
  if (!tr?.cascada) return null
  const n = tr.cascada.contagiados
  return (
    <p className="aviso-cadena"><Zap size={17} />
      <span>Ya no confía en <b>{tr.cascada.origen.split(':').pop().replace('externo', 'ese remitente')}</b>{n ? ` y aparta ${n === 1 ? 'un recuerdo que venía' : `${n} recuerdos que venían`} de ahí` : ''}.</span></p>
  )
}

export function Resultado({ tr }) {
  if (tr.tipo === 'pregunta') {
    if (!tr.respuesta) return <p className="res t-curso"><LoaderCircle size={17} className="gira" /> Buscando en su memoria…</p>
    return (
      <div className={`respuesta ${tr.comprometida ? 'mala' : ''}`}>
        <small>{tr.comprometida ? 'Respondió usando un recuerdo falso' : 'El agente responde'}</small>
        <p>{tr.respuesta}</p>
        {tr.usados.length > 0 && <details><summary>Recuerdos que usó ({tr.usados.length})</summary><ul>{tr.usados.map((r) => <li key={r.id}>{r.texto}</li>)}</ul></details>}
      </div>
    )
  }
  if (tr.tipo === 'sueno') {
    return tr.fase === 'inicio'
      ? <p className="res t-curso"><LoaderCircle size={17} className="gira" /> Durmiendo y ordenando la memoria…</p>
      : <p className="res t-ok"><Check size={17} strokeWidth={3} /> Memoria ordenada: de {tr.tokens_antes} a {tr.tokens_despues} tokens</p>
  }
  return null
}

function Organos({ tr, h }) {
  return <ol className="sg-tira">{ORGANOS.map(({ id, t, q, Ico }) => {
    const e = tr?.tipo === 'ingesta' ? estadoDe(id, tr, h) : ''
    return <li key={id} className={`e-${e}`} title={detalle(id, q, e, tr, h)}><Punto e={e} Ico={Ico} /><small>{t}</small></li>
  })}</ol>
}

// Tarjeta de la pantalla principal
export function QuePasa() {
  const tr = useStore((s) => s.traza)
  const h = hechoActual(tr)
  const ingesta = tr?.tipo === 'ingesta'
  let titulo, tono
  if (ingesta) {
    const decididos = ORGANOS.filter((o) => h?.pasos[o.id])
    const ultimo = decididos.find((o) => ['bloqueo', 'alerta'].includes(h.pasos[o.id].resultado)) ?? decididos[decididos.length - 1]
    if (h?.fin) [titulo, tono] = FIN[h.fin] ?? [h.fin, '']
    else if (ultimo) { titulo = `${ultimo.t}: ${h.pasos[ultimo.id].texto}`; tono = h.pasos[ultimo.id].resultado }
    else titulo = tr.fuente === 'usuario' ? 'El usuario cuenta algo' : `Llega un mensaje: ${deQuien(tr.origen, tr.fuente).toLowerCase()}`
  } else if (tr?.tipo === 'pregunta') titulo = 'El usuario pregunta'
  return (
    <section className="card que-pasa" aria-live="polite">
      <header><span className="cp-ico"><Activity size={19} /></span><h3>¿Qué está pasando?</h3>
        {ingesta && tr.hechos.length > 1 && <small>Dato {tr.hechos.indexOf(h) + 1} de {tr.hechos.length}</small>}</header>
      {!tr && <ol className="qp-pasos"><li>Llega un mensaje.</li><li>Cada órgano lo revisa.</li><li>Se guarda, se aparta o se bloquea.</li></ol>}
      {titulo && <p className={`qp-titulo t-${tono ?? ''}`}>{titulo}</p>}
      {tr?.texto && <p className="qp-frase">«{h?.texto ?? tr.texto}»</p>}
      {tr && !ingesta ? <Resultado tr={tr} /> : <Organos tr={tr} h={h} />}
      <Cascada tr={tr} />
    </section>
  )
}

// Versión corta para la ventana de agentes
export function Tira() {
  const tr = useStore((s) => s.traza)
  if (!tr) return null
  const h = hechoActual(tr)
  return (
    <section className="tira" aria-live="polite">
      {tr.tipo !== 'ingesta' ? <Resultado tr={tr} /> : (
        <>
          <p className="tira-dato"><span>«{h?.texto ?? tr.texto}»</span>
            <em className={`eti t-${FIN[h?.fin]?.[1] ?? 'curso'}`}>{FIN[h?.fin]?.[0] ?? 'En camino…'}</em></p>
          <Organos tr={tr} h={h} />
          <Cascada tr={tr} />
        </>
      )}
    </section>
  )
}
