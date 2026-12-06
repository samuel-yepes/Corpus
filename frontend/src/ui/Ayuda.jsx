// Ayuda: las partes de la pantalla, los órganos y qué significa cada palabra.
import { GLOSARIO, ORGANOS, PANTALLA, VENTANAS } from '../textos'

const Lista = ({ filas }) => <dl className="ayuda-lista">{filas.map(([t, q]) => <div key={t}><dt>{t}</dt><dd>{q}</dd></div>)}</dl>

export default function Ayuda({ ir }) {
  return (
    <div className="ayuda">
      <h3>Qué hay en la pantalla</h3>
      <Lista filas={PANTALLA} />
      <h3>Para ver más</h3>
      <ul className="ayuda-ir">{VENTANAS.filter((v) => v.id !== 'ayuda').map(({ id, t, desc, Ico }) => (
        <li key={id}><button onClick={() => ir(id)}><Ico size={20} /><span><b>{t}</b><small>{desc}</small></span></button></li>))}</ul>
      <h3>Los siete órganos</h3>
      <Lista filas={ORGANOS.map((o) => [o.t, o.que])} />
      <h3>Palabras que verás</h3>
      <Lista filas={GLOSARIO} />
    </div>
  )
}
