// Página de inicio: portada del proyecto con la vista del laboratorio (futuro modelo 3D).
import { Activity, ArrowRight, Biohazard, Bot, Brain, Code, Database, History, Play, Server, ShieldCheck, Sparkles } from 'lucide-react'
import { useStore } from '../store'
import Laboratorio3D from './Laboratorio3D'

const FLUJO = [
  { id: 'boca', t: 'Boca', d: 'Origen' },
  { id: 'estomago', t: 'Estómago', d: 'Separa', img: 'estomago' },
  { id: 'higado', t: 'Hígado', d: 'Detecta veneno', img: 'higado' },
  { id: 'ganglios', t: 'Ganglios', d: 'Aísla' },
  { id: 'rinones', t: 'Riñones', d: 'Filtra', img: 'rinones' },
  { id: 'corazon', t: 'Corazón', d: 'Prioriza', img: 'corazon' },
  { id: 'cerebro', t: 'Cerebro', d: 'Recuerda', img: 'cerebro' },
]

const VENTAJAS = [
  { Ico: Biohazard, t: 'Detecta recuerdos envenenados', d: 'Las órdenes disfrazadas de dato nunca llegan a la memoria.' },
  { Ico: History, t: 'Limpia el pasado', d: 'Si una fuente ataca, aísla también lo que ya había metido.' },
  { Ico: ShieldCheck, t: 'Aprende de cada ataque', d: 'Cada amenaza deja un anticuerpo que reconoce sus variantes.' },
]

const STACK = [
  { Ico: Bot, t: 'Claude API' }, { Ico: Server, t: 'FastAPI' }, { Ico: Database, t: 'SQLite' },
  { Ico: Brain, t: 'Embeddings · RAG' }, { Ico: Code, t: 'React · Three.js' },
]

export default function Inicio() {
  const setVista = useStore((s) => s.setVista)
  return (
    <div className="inicio">
      <header className="in-cab">
        <div className="in-marca"><span className="in-logo"><Activity size={20} strokeWidth={2.4} /></span>ORGANISMO</div>
        <nav>
          <button className="on">Inicio</button>
          <button onClick={() => setVista('organismo')}>Demo en vivo</button>
        </nav>
        <button className="in-cta-sm" onClick={() => setVista('organismo')}>Abrir demo <ArrowRight size={15} /></button>
      </header>

      {/* ------------------------------------------------ portada */}
      <section className="in-hero">
        <div className="in-texto">
          <span className="in-eyebrow"><Sparkles size={14} /> Memoria para agentes de IA</span>
          <h1>La memoria de tu agente, <span>protegida como un organismo vivo.</span></h1>
          <p>Cada dato que el agente lee pasa por órganos que deciden si es verdad, si importa y si debe recordarse.</p>
          <div className="in-botones">
            <button className="in-cta" onClick={() => setVista('organismo')}><Play size={16} fill="currentColor" /> Ver la demo en vivo</button>
          </div>
          <div className="in-cifras">
            <div><b>100%</b><small>ataques bloqueados</small></div>
            <div><b>0/8</b><small>recuerdos del atacante</small></div>
            <div><b>−66%</b><small>tokens en memoria</small></div>
          </div>
          <p className="in-nota">Resultados del benchmark propio (dataset sintético reproducible).</p>
        </div>

        <div className="in-visual">
          <div className="in-marco">
            <Laboratorio3D />
            <span className="in-badge b1"><Database size={14} /> Memoria SQLite</span>
            <span className="in-badge b2"><ShieldCheck size={14} /> 7 órganos</span>
            <span className="in-badge b3"><History size={14} /> Reacción en cadena</span>
          </div>
          <small className="in-pie">Arrastra para girar el laboratorio</small>
        </div>
      </section>

      {/* ------------------------------------------------ cómo funciona */}
      <section className="in-seccion">
        <h2>Cómo funciona</h2>
        <p className="in-sub">Del dato que llega a la memoria del agente, en siete pasos.</p>
        <ol className="in-flujo">
          {FLUJO.map((o, i) => (
            <li key={o.id}>
              <span className="in-org">
                {o.img ? <img src={`/cuerpo/${o.img}.png`} alt="" draggable={false} />
                  : o.id === 'boca' ? <Bot size={30} strokeWidth={1.6} /> : <ShieldCheck size={30} strokeWidth={1.6} />}
              </span>
              <b>{o.t}</b>
              <small>{o.d}</small>
              {i < FLUJO.length - 1 && <ArrowRight size={18} className="in-flecha" />}
            </li>
          ))}
        </ol>
      </section>

      {/* ------------------------------------------------ ventajas */}
      <section className="in-seccion">
        <div className="in-ventajas">
          {VENTAJAS.map(({ Ico, t, d }) => (
            <article key={t}>
              <span><Ico size={22} /></span>
              <h3>{t}</h3>
              <p>{d}</p>
            </article>
          ))}
        </div>
      </section>

      <footer className="in-pie-pagina">
        <div className="in-stack">{STACK.map(({ Ico, t }) => <span key={t}><Ico size={15} /> {t}</span>)}</div>
        <button className="in-cta" onClick={() => setVista('organismo')}>Empezar la demo <ArrowRight size={16} /></button>
      </footer>
    </div>
  )
}
