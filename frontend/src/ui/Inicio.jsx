// Página de inicio: introducción narrativa guiada por el scroll.
// Una hélice de ADN 3D acompaña cada capítulo (el ADN es la memoria del cuerpo) y, al final,
// la intro desemboca directamente en la demo, sin menús intermedios.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { ArrowDown, ArrowLeftRight, ArrowRight, Biohazard, Bot, Brain, Check, Code, Database, Droplets, History, Layers,
  Server, ShieldCheck } from 'lucide-react'
import { useStore } from '../store'
import Helice, { construirPuntos, tramo } from './Helice'
import { precargarDemo } from '../precarga'

// ------------------------------------------------------------------ contenido
const CAPITULOS = ['Inicio', 'El problema', 'La idea', 'El recorrido', 'Resultados', 'La demo']

const PROBLEMAS = [
  { Ico: Biohazard, t: 'Envenenamiento', d: 'Un email o una web le planta un recuerdo falso y el agente lo obedece después.' },
  { Ico: Droplets, t: 'Contagio silencioso', d: 'Cuando por fin se detecta un ataque, lo que el atacante metió antes sigue dentro.' },
  { Ico: Layers, t: 'Memoria que engorda', d: 'Se guarda todo, ruido y duplicados, y cada respuesta cuesta más tokens.' },
  { Ico: ArrowLeftRight, t: 'Contradicciones', d: '«Vivo en Lima» y «me mudé a Bogotá» conviven, y el agente responde al azar.' },
]

const ORGANOS = [
  { id: 'boca', t: 'Boca', q: '¿Quién lo dice?', d: 'Anota la fuente y el origen de cada dato: usuario, email, web o el propio agente.', Ico: Bot },
  { id: 'estomago', t: 'Estómago', q: '¿Qué contiene?', d: 'Separa el mensaje en datos sueltos y descarta saludos y muletillas.', img: 'estomago' },
  { id: 'higado', t: 'Hígado', q: '¿Es veneno?', d: 'Detecta órdenes disfrazadas de dato antes de que lleguen a la memoria.', img: 'higado' },
  { id: 'ganglios', t: 'Ganglios', q: '¿Es una amenaza?', d: 'Destruye lo tóxico, aísla lo dudoso en cuarentena y crea anticuerpos.', Ico: ShieldCheck },
  { id: 'rinones', t: 'Riñones', q: '¿Vale la pena?', d: 'Filtra el ruido y fusiona duplicados reforzando el recuerdo original.', img: 'rinones' },
  { id: 'corazon', t: 'Corazón', q: '¿Cuánto importa?', d: 'Calcula la importancia y la confianza de cada recuerdo.', img: 'corazon' },
  { id: 'cerebro', t: 'Cerebro', q: '¿Contradice algo?', d: 'Guarda lo sano y archiva lo viejo cuando un dato nuevo lo reemplaza.', img: 'cerebro' },
]

const VENTAJAS = [
  { Ico: Biohazard, t: 'Detecta recuerdos envenenados', d: 'Las órdenes disfrazadas de dato nunca llegan a la memoria.' },
  { Ico: History, t: 'Limpia el pasado', d: 'Si una fuente ataca, aísla también lo que ya había metido.' },
  { Ico: ShieldCheck, t: 'Aprende de cada ataque', d: 'Cada amenaza deja un anticuerpo que reconoce sus variantes.' },
]

const STACK = [
  { Ico: Bot, t: 'Groq o Claude' }, { Ico: Server, t: 'FastAPI' }, { Ico: Database, t: 'SQLite o Supabase' },
  { Ico: Brain, t: 'Embeddings · RAG' }, { Ico: Code, t: 'React · Three.js' },
]

// Paleta por capítulo: [fondo arriba, fondo abajo, acento]. Va del coral (memoria expuesta)
// al azul de la demo (memoria sana), así el paso a la demo es continuo.
const PALETAS = [
  ['#efe7e4', '#f5c6b2', '#e8512f'],
  ['#eee3e1', '#efb6a4', '#d9432a'],
  ['#f2e6e1', '#f6cbb8', '#e8512f'],
  ['#eef3fb', '#d8e6fb', '#2563eb'],
  ['#f2f6fd', '#dde9fc', '#2563eb'],
  ['#f4f8ff', '#e2edfe', '#1d4ed8'],
]

// ------------------------------------------------------------------ utilidades
const limitar = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v))
const escalon = (a, b, v) => { const t = limitar((v - a) / (b - a)); return t * t * (3 - 2 * t) }
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16))
const mezclar = (a, b, t) => {
  const [x, y] = [hex(a), hex(b)]
  return `#${x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, '0')).join('')}`
}

// Línea de titular que aparece desde abajo, enmascarada.
function Linea({ children, d = 0, acento }) {
  return <span className={`in-linea ${acento ? 'acento' : ''}`}><span style={{ '--d': d }}>{children}</span></span>
}

// Cifra que cuenta hasta su valor cuando entra en pantalla.
function Contador({ valor, prefijo = '', sufijo = '', de }) {
  const ref = useRef()
  const [n, setN] = useState(0)
  useEffect(() => {
    const el = ref.current
    let raf
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return
      io.disconnect()
      const t0 = performance.now()
      const paso = (t) => {
        const k = limitar((t - t0) / 1600)
        setN(Math.round(valor * (1 - Math.pow(1 - k, 4))))
        if (k < 1) raf = requestAnimationFrame(paso)
      }
      raf = requestAnimationFrame(paso)
    }, { threshold: 0.6 })
    io.observe(el)
    return () => { io.disconnect(); cancelAnimationFrame(raf) }
  }, [valor])
  return <b ref={ref}>{prefijo}{n}{sufijo}{de && <em>{de}</em>}</b>
}

// Botón "magnético": sigue ligeramente al cursor.
function Magnetico({ className, children, ...props }) {
  const ref = useRef()
  const mover = (e) => {
    const r = ref.current.getBoundingClientRect()
    const x = (e.clientX - r.left - r.width / 2) * 0.25
    const y = (e.clientY - r.top - r.height / 2) * 0.35
    ref.current.style.transform = `translate(${x}px, ${y}px)`
  }
  const soltar = () => { ref.current.style.transform = '' }
  return <button ref={ref} className={`magnetico ${className ?? ''}`} onPointerMove={mover} onPointerLeave={soltar} {...props}>{children}</button>
}

// ------------------------------------------------------------------ página
export default function Inicio() {
  const setVista = useStore((s) => s.setVista)
  const raiz = useRef()
  const pista = useRef()
  const secciones = useRef([])
  const medidas = useRef({ tops: [], alturas: [], vh: 1, max: 1 })
  const estado = useRef({
    p: 0, pS: 0, puntos: [], infeccion: 0, salud: 0, infeccionS: 0, saludS: 0,
    px: 0, py: 0, saliendo: false, fondo: '#f1ddd6', ancho: typeof innerWidth === 'number' ? innerWidth : 1400,
  })
  const [listo, setListo] = useState(false)
  // la barra de carga y la de progreso se pintan directo en el DOM (sin re-renderizar toda la intro en cada frame)
  const barraCarga = useRef()
  const numCarga = useRef()
  const lineaProgreso = useRef()
  const [capitulo, setCapitulo] = useState(0)
  const [organo, setOrgano] = useState(0)
  const [empuje, setEmpuje] = useState(0)
  const [cortina, setCortina] = useState(null)

  // ---------------------------------------------------------------- precarga
  useEffect(() => {
    const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches
    const dur = reducido ? 300 : 1700
    const t0 = performance.now()
    let raf
    const paso = (t) => {
      const k = limitar((t - t0) / dur)
      const c = Math.round(100 * (1 - Math.pow(1 - k, 3)))
      if (barraCarga.current) barraCarga.current.style.transform = `scaleX(${c / 100})`
      if (numCarga.current) numCarga.current.textContent = String(c).padStart(3, '0')
      if (k < 1) raf = requestAnimationFrame(paso)
      else setTimeout(() => { setListo(true); precargarDemo() }, reducido ? 0 : 250)
    }
    raf = requestAnimationFrame(paso)
    return () => cancelAnimationFrame(raf)
  }, [])

  // ---------------------------------------------------------------- entrar a la demo
  const entrar = useCallback((x, y) => {
    if (estado.current.saliendo) return
    estado.current.saliendo = true
    setCortina({ x: x ?? innerWidth / 2, y: y ?? innerHeight / 2 })
    setTimeout(() => setVista('organismo'), 1100)
  }, [setVista])
  const entrarDesde = (e) => {
    const r = e.currentTarget.getBoundingClientRect()
    entrar(r.left + r.width / 2, r.top + r.height / 2)
  }

  // ---------------------------------------------------------------- medidas y scroll
  const medir = useCallback(() => {
    const el = raiz.current
    if (!el) return
    const vh = el.clientHeight
    const max = Math.max(1, el.scrollHeight - vh)
    const tops = secciones.current.map((s) => s.offsetTop)
    const alturas = secciones.current.map((s) => s.offsetHeight)
    medidas.current = { tops, alturas, vh, max }
    const rangos = tops.map((t, i) => [limitar(t / max), limitar((t + alturas[i] - vh) / max)])
    estado.current.puntos = construirPuntos(rangos)
    estado.current.ancho = el.clientWidth
  }, [])

  const alDesplazar = useCallback(() => {
    const el = raiz.current
    const { tops, alturas, vh, max } = medidas.current
    if (!el || !tops.length) return
    const y = el.scrollTop
    const p = limitar(y / max)
    const e = estado.current
    e.p = p
    e.pS = p

    // colores del capítulo
    const [i, j, t] = tramo(p, e.puntos)
    const [a, b] = [PALETAS[i], PALETAS[j]]
    const bg1 = mezclar(a[0], b[0], t)
    const bg2 = mezclar(a[1], b[1], t)
    el.style.setProperty('--bg1', bg1)
    el.style.setProperty('--bg2', bg2)
    el.style.setProperty('--acento', mezclar(a[2], b[2], t))
    e.fondo = mezclar(bg1, bg2, 0.55)

    // recorrido horizontal de los órganos
    const top3 = tops[3]
    const hp = limitar((y - top3) / Math.max(1, alturas[3] - vh))
    if (pista.current) {
      const sobra = pista.current.scrollWidth - el.clientWidth
      pista.current.style.transform = `translate3d(${-hp * Math.max(0, sobra)}px,0,0)`
      el.style.setProperty('--hp', hp.toFixed(4))
    }
    setOrgano(Math.min(ORGANOS.length, Math.floor(hp * (ORGANOS.length + 0.999))))

    // salud de la hélice: se infecta en "el problema" y se cura durante el recorrido
    const entrada = limitar((y - (tops[1] - vh * 0.7)) / (vh * 0.7))
    e.infeccion = y < top3 ? entrada : 1 - escalon(0.08, 0.75, hp)
    e.salud = y < top3 ? 0 : escalon(0.3, 0.95, hp)

    // capítulo actual (el que ocupa el centro de la pantalla)
    let c = 0
    tops.forEach((tp, k) => { if (y + vh * 0.5 >= tp) c = k })
    setCapitulo(c)
    if (lineaProgreso.current) lineaProgreso.current.style.transform = `scaleY(${p})`
  }, [])

  useLayoutEffect(() => {
    medir()
    alDesplazar()
    const ro = new ResizeObserver(() => { medir(); alDesplazar() })
    ro.observe(raiz.current)
    return () => ro.disconnect()
  }, [medir, alDesplazar])

  useEffect(() => {
    const el = raiz.current
    let raf = 0
    const onScroll = () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(alDesplazar) }
    el.addEventListener('scroll', onScroll, { passive: true })
    const onMove = (e) => {
      estado.current.px = (e.clientX / innerWidth - 0.5) * 2
      estado.current.py = (e.clientY / innerHeight - 0.5) * 2
    }
    addEventListener('pointermove', onMove)
    return () => { el.removeEventListener('scroll', onScroll); removeEventListener('pointermove', onMove); cancelAnimationFrame(raf) }
  }, [alDesplazar])

  // capítulos que aparecen al entrar en pantalla
  useEffect(() => {
    const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && e.target.classList.add('visto')),
      { root: raiz.current, threshold: 0.18 })
    secciones.current.forEach((s) => io.observe(s))
    return () => io.disconnect()
  }, [])

  // ---------------------------------------------------------------- seguir bajando al final = entrar
  useEffect(() => {
    const el = raiz.current
    let acumulado = 0
    let ultimo = 0
    let yTactil = null
    const alFinal = () => el.scrollTop >= el.scrollHeight - el.clientHeight - 4
    const empujar = (dy) => {
      if (!alFinal() || dy <= 0) return
      const ahora = performance.now()
      if (ahora - ultimo > 900) acumulado = 0
      ultimo = ahora
      acumulado += dy
      const k = limitar(acumulado / 900)
      setEmpuje(k)
      if (k >= 1) entrar()
    }
    const rueda = (e) => empujar(e.deltaY)
    const tIni = (e) => { yTactil = e.touches[0].clientY }
    const tMov = (e) => {
      if (yTactil == null) return
      const y = e.touches[0].clientY
      empujar((yTactil - y) * 2)
      yTactil = y
    }
    const relajar = setInterval(() => {
      if (performance.now() - ultimo > 900) setEmpuje((v) => (v > 0 ? Math.max(0, v - 0.08) : v))
    }, 60)
    el.addEventListener('wheel', rueda, { passive: true })
    el.addEventListener('touchstart', tIni, { passive: true })
    el.addEventListener('touchmove', tMov, { passive: true })
    return () => {
      el.removeEventListener('wheel', rueda); el.removeEventListener('touchstart', tIni); el.removeEventListener('touchmove', tMov)
      clearInterval(relajar)
    }
  }, [entrar])

  const irA = (k) => raiz.current.scrollTo({ top: medidas.current.tops[k] ?? 0, behavior: 'smooth' })
  const reg = (k) => (el) => { secciones.current[k] = el }
  const R = 2 * Math.PI * 26

  return (
    <div ref={raiz} className={`inicio ${listo ? 'listo' : 'cargando'} ${cortina ? 'saliendo' : ''}`}>
      {/* lienzo 3D fijo detrás de todo */}
      <div className="in-lienzo"><Helice estado={estado} /></div>
      <div className="in-grano" />

      {/* precarga */}
      <div className="in-precarga" aria-hidden={listo}>
        <div className="in-precarga-marca">
          {'ORGANISMO'.split('').map((l, k) => <span key={k} style={{ '--d': k }}>{l}</span>)}
        </div>
        <div className="in-precarga-barra"><i ref={barraCarga} style={{ transform: 'scaleX(0)' }} /></div>
        <small ref={numCarga}>000</small>
      </div>

      {/* cabecera: solo marca y atajo */}
      <header className="in-cab">
        <button className="in-marca" onClick={() => irA(0)}>
          <span className="in-logo"><span /></span>ORGANISMO
        </button>
        <span className="in-cap-actual" key={capitulo}>
          <b>{String(capitulo).padStart(2, '0')}</b> {CAPITULOS[capitulo]}
        </span>
        <button className="in-saltar" onClick={entrarDesde}>Saltar a la demo <ArrowRight size={15} /></button>
      </header>

      {/* índice lateral de capítulos */}
      <nav className={`in-indice ${capitulo === 3 ? 'oculto' : ''}`} aria-label="Capítulos">
        <div className="in-indice-linea"><i ref={lineaProgreso} style={{ transform: 'scaleY(0)' }} /></div>
        {CAPITULOS.map((c, k) => (
          <button key={c} className={k === capitulo ? 'on' : k < capitulo ? 'pasado' : ''} onClick={() => irA(k)} title={c}>
            <span>{String(k).padStart(2, '0')}</span><em>{c}</em>
          </button>
        ))}
      </nav>

      {/* 00 · portada */}
      <section ref={reg(0)} className="cap cap-portada">
        <div className="cap-texto">
          <h1 className="titular">
            <Linea d={1}>Una memoria más grande</Linea>
            <Linea d={2}>no hace a un agente</Linea>
            <Linea d={3}>más inteligente.</Linea>
            <Linea d={4} acento>Una memoria sana, sí.</Linea>
          </h1>
          <p className="entradilla revelar" style={{ '--d': 6 }}>
            ORGANISMO protege lo que tu agente recuerda igual que un cuerpo protege su ADN: ningún dato se guarda sin pasar sus defensas.
          </p>
          <div className="revelar in-acciones" style={{ '--d': 7 }}>
            <Magnetico className="btn-oscuro" onClick={() => irA(1)}>Descubrir cómo funciona <ArrowDown size={16} /></Magnetico>
          </div>
        </div>
      </section>

      {/* 01 · el problema */}
      <section ref={reg(1)} className="cap cap-problema">
        <div className="cap-fijo"><div className="cap-texto derecha">
          <h2 className="titular-m">
            <Linea d={1}>Los agentes recuerdan</Linea>
            <Linea d={2}>todo lo que leen.</Linea>
            <Linea d={3} acento>Incluso las mentiras.</Linea>
          </h2>
          <ul className="in-problemas">
            {PROBLEMAS.map(({ Ico, t, d }, k) => (
              <li key={t} className="revelar" style={{ '--d': 4 + k }}>
                <span><Ico size={18} /></span>
                <div><b>{t}</b><p>{d}</p></div>
              </li>
            ))}
          </ul>
        </div></div>
      </section>

      {/* 02 · la idea */}
      <section ref={reg(2)} className="cap cap-idea">
        <div className="cap-fijo"><div className="cap-texto vidrio">
          <h2 className="titular-m">
            <Linea d={1}>¿Y si la memoria</Linea>
            <Linea d={2}>funcionara como</Linea>
            <Linea d={3} acento>un cuerpo humano?</Linea>
          </h2>
          <p className="revelar" style={{ '--d': 4 }}>
            Cada dato entra por la boca y recorre órganos especializados que lo digieren, lo desintoxican, lo filtran, lo priorizan y lo guardan.
          </p>
          <p className="revelar" style={{ '--d': 5 }}>
            Los órganos se comunican por la sangre: si el hígado detecta un veneno, <strong>todo el cuerpo reacciona</strong>.
          </p>
          <div className="in-chips revelar" style={{ '--d': 6 }}>
            <span><b>7</b> órganos</span><span><b>3</b> capas de defensa</span><span><b>11</b> lóbulos de memoria</span>
          </div>
        </div></div>
      </section>

      {/* 03 · el recorrido (scroll horizontal fijado) */}
      <section ref={reg(3)} className="cap cap-recorrido">
        <div className="recorrido-fijo">
          <div className="recorrido-cab">
            <div>
              <h2 className="titular-m">
                <Linea d={1}>Siete órganos deciden</Linea>
                <Linea d={2} acento>qué merece ser recordado.</Linea>
              </h2>
            </div>
            <div className="recorrido-estado revelar" style={{ '--d': 3 }}>
              <span>{organo < ORGANOS.length ? `Paso ${organo + 1} de 7` : 'Recorrido completo'}</span>
              <div className="recorrido-barra"><i /></div>
            </div>
          </div>
          <div className="recorrido-ventana">
            <ol ref={pista} className="recorrido-pista">
              {ORGANOS.map((o, k) => (
                <li key={o.id} className={`organo ${k === organo ? 'activo' : ''} ${k < organo ? 'hecho' : ''}`}>
                  <div className="organo-top">
                    <span className="organo-n">{String(k + 1).padStart(2, '0')}</span>
                    <span className="organo-ok">{k < organo ? <Check size={14} strokeWidth={3} /> : null}</span>
                  </div>
                  <div className="organo-img">
                    {o.img ? <img src={`/cuerpo/medio/${o.img}.webp`} loading="lazy" decoding="async" alt="" draggable={false} /> : <o.Ico size={46} strokeWidth={1.4} />}
                  </div>
                  <h3>{o.t}</h3>
                  <b className="organo-q">{o.q}</b>
                  <p>{o.d}</p>
                </li>
              ))}
              <li className={`organo organo-final ${organo >= ORGANOS.length ? 'activo' : ''}`}>
                <div className="organo-img"><Check size={54} strokeWidth={2.2} /></div>
                <h3>Recuerdo sano</h3>
                <p>Solo lo verificado llega a la memoria. El veneno se destruye y deja un anticuerpo.</p>
              </li>
            </ol>
          </div>
        </div>
      </section>

      {/* 04 · resultados */}
      <section ref={reg(4)} className="cap cap-resultados">
        <div className="cap-fijo"><div className="cap-texto">
          <h2 className="titular-m">
            <Linea d={1}>Una memoria que</Linea>
            <Linea d={2} acento>se defiende sola.</Linea>
          </h2>
          <div className="in-cifras revelar" style={{ '--d': 3 }}>
            <div><Contador valor={100} sufijo="%" /><small>ataques bloqueados</small></div>
            <div><Contador valor={0} de="/8" /><small>recuerdos del atacante</small></div>
            <div><Contador valor={66} prefijo="−" sufijo="%" /><small>tokens en memoria</small></div>
          </div>
          <ul className="in-ventajas">
            {VENTAJAS.map(({ Ico, t, d }, k) => (
              <li key={t} className="revelar" style={{ '--d': 5 + k }}>
                <span><Ico size={18} /></span><div><b>{t}</b><p>{d}</p></div>
              </li>
            ))}
          </ul>
          <small className="in-nota revelar" style={{ '--d': 8 }}>Benchmark propio con un dataset sintético reproducible.</small>
        </div></div>
      </section>

      {/* 05 · final → demo */}
      <section ref={reg(5)} className="cap cap-final">
        <div className="cap-texto centro">
          <h2 className="titular">
            <Linea d={1}>Mira al organismo</Linea>
            <Linea d={2} acento>defenderse en vivo.</Linea>
          </h2>
          <p className="entradilla revelar" style={{ '--d': 3 }}>Envía datos, lanza un ataque y observa cómo cada órgano decide en tiempo real.</p>
          <div className="revelar in-acciones" style={{ '--d': 4 }}>
            <Magnetico className="btn-principal" onClick={entrarDesde}>Entrar a la demo <ArrowRight size={18} /></Magnetico>
          </div>
          <div className="in-empuje revelar" style={{ '--d': 5 }}>
            <svg viewBox="0 0 60 60" aria-hidden="true">
              <circle cx="30" cy="30" r="26" className="pista" />
              <circle cx="30" cy="30" r="26" className="lleno" style={{ strokeDasharray: R, strokeDashoffset: R * (1 - empuje) }} />
            </svg>
            <ArrowDown size={16} />
            <span>{empuje > 0.02 ? 'Sigue…' : 'o sigue deslizando para entrar'}</span>
          </div>
          <div className="in-stack revelar" style={{ '--d': 6 }}>{STACK.map(({ Ico, t }) => <span key={t}><Ico size={14} /> {t}</span>)}</div>
        </div>
      </section>

      {/* transición hacia la demo */}
      {cortina && <div className="in-cortina" style={{ '--cx': `${cortina.x}px`, '--cy': `${cortina.y}px` }} />}
    </div>
  )
}
