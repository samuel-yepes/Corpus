// Estado global de la interfaz. Todos los eventos del backend pasan por `procesar`.
import { create } from 'zustand'

export const ahora = () => performance.now() / 1000
const MAX_LOG = 140
const MAX_HIST = 160

const inicial = {
  conectado: false,
  modoLlm: 'local',
  modelos: {},
  sangre: { inflamacion: 0, presion: 0, fatiga: 0, durmiendo: false, circulacion: true, confianza_fuente: {}, confianza_origen: {} },
  metricas: {},
  organos: {},
  organoEstado: {},
  pulsos: {},
  recuerdos: {},
  anticuerpos: [],
  logs: [],
  narrador: null,
  chat: [],
  gotas: {},
  rayos: [],
  ondas: [],
  destellos: {},
  consulta: null,
  sueno: null,
  escenario: null,
  escenarioCorriendo: null,
  hechosEscenarios: {},
  historia: [],
  seleccion: null, // { tipo: 'organo'|'recuerdo', id }
  benchmark: null,
  verBenchmark: false,
  dias: 0,
  camara: 'cuerpo',
  camaraAuto: true,
  foco: null,
  ultimoAnticuerpo: null,
  traza: null, // lo que está pasando ahora mismo (panel «Qué está pasando»)
  paso: 1.6, // segundos que el dato pasa en cada órgano (ritmo de la animación)
  veredictos: [], // decisiones recientes de los órganos, para mostrarlas junto al órgano
  activacion: null, // fase 2: { energia: {id: 0..1}, asociados: [ids], ts } de la última pregunta
}

// ---------------------------------------------------------------- traza (recorrido explicado)
function actualizarTraza(e, s, set) {
  const tr = s.traza
  if (e.t === 'gota' && e.accion === 'crear') {
    set({ traza: { tipo: 'ingesta', id: e.id, texto: e.texto, fuente: e.fuente, origen: e.origen, hechos: [], cascada: null, ts: Date.now() } })
    return
  }
  if (tr?.tipo !== 'ingesta') return // al dormir o preguntar también cambia la memoria, pero no hay recorrido que seguir
  const copia = { ...tr, hechos: tr.hechos.map((h) => ({ ...h, pasos: { ...h.pasos } })) }
  const hecho = (id) => copia.hechos.find((h) => h.id === id)
  if (e.t === 'gota' && e.accion === 'dividir' && e.id === tr.id) {
    copia.hechos = e.hijos.map((h) => ({ id: h.id, texto: h.texto, pasos: {}, actual: null, fin: null }))
  } else if (e.t === 'gota' && e.accion === 'mover' && e.id === tr.id) {
    copia.actual = e.organo // el mensaje entero, antes de separarse
  } else if (e.t === 'gota' && e.accion === 'mover') {
    const h = hecho(e.id); if (!h) return
    h.actual = e.organo
  } else if (e.t === 'traza') {
    const h = hecho(e.gota); if (!h) return
    h.pasos[e.organo] = { resultado: e.resultado, texto: e.texto }
  } else if (e.t === 'gota' && e.accion === 'fin') {
    const h = hecho(e.id); if (!h) return
    h.fin = e.resultado
    h.actual = null
  } else if (e.t === 'cascada') {
    copia.cascada = { origen: e.origen, contagiados: 0 }
  } else if (e.t === 'memoria' && e.contagio && copia.cascada) {
    copia.cascada = { ...copia.cascada, contagiados: copia.cascada.contagiados + 1 }
  } else return
  set({ traza: copia })
}

export const useStore = create((set, get) => ({
  ...inicial,

  // inicio | organismo  (se puede abrir directamente con ?vista=organismo)
  vista: new URLSearchParams(location.search).get('vista') || 'inicio',
  setVista: (v) => set({ vista: v, seleccion: null }),
  seleccionar: (s) => set({ seleccion: s }),
  setCamara: (c) => set({ camara: c, foco: null }),
  setCamaraAuto: (v) => set({ camaraAuto: v }),
  setVerBenchmark: (v) => set({ verBenchmark: v }),
  setBenchmark: (b) => set({ benchmark: b }),
  setEscenarioCorriendo: (id) => set({ escenarioCorriendo: id }),

  quitarGota: (id) => set((s) => {
    const g = { ...s.gotas }
    delete g[id]
    return { gotas: g }
  }),

  procesar: (e) => {
    const t = ahora()
    if (['gota', 'traza', 'cascada', 'memoria'].includes(e.t)) actualizarTraza(e, get(), set)
    if (e.t === 'consulta') {
      const tr = get().traza
      if (e.accion === 'inicio') set({ traza: { tipo: 'pregunta', texto: e.pregunta, usados: [], respuesta: null, ts: Date.now() } })
      else if (tr?.tipo === 'pregunta' && e.accion === 'recuperados') {
        const rs = get().recuerdos
        // solo los recuerdos realmente relevantes (mismo umbral que usa el agente para responder)
        const relevantes = e.ids.filter((id) => (e.puntajes?.[id] ?? 0) >= 0.3)
        set({ traza: { ...tr, usados: [...relevantes, ...(e.historicos || [])].map((id) => rs[id]).filter(Boolean) } })
        if (e.activacion) set({ activacion: { energia: e.activacion, asociados: e.asociados || [], ts: Date.now() } })
      } else if (tr?.tipo === 'pregunta') set({ traza: { ...tr, respuesta: e.respuesta, comprometida: e.comprometida } })
    }
    if (e.t === 'sueno') {
      set({ traza: e.accion === 'inicio' ? { tipo: 'sueno', fase: 'inicio', ts: Date.now() } : { ...e, tipo: 'sueno', fase: 'fin' } })
    }
    if (e.t === 'traza') {
      set({ veredictos: [...get().veredictos.filter((v) => t - v.t < 8), { ...e, t }] })
    }
    if (e.t === 'velocidad') set({ paso: e.paso })
    const s = get()
    switch (e.t) {
      case 'estado_completo': {
        const recuerdos = {}
        for (const r of e.recuerdos) recuerdos[r.id] = r
        const organos = {}
        for (const o of e.organos) organos[o.id] = o
        set({
          modoLlm: e.modo_llm, modelos: e.modelos, sangre: e.sangre, metricas: e.metricas,
          organos, recuerdos, anticuerpos: e.anticuerpos, logs: e.log.slice(-MAX_LOG), dias: e.dias, paso: e.paso ?? 1.6,
        })
        break
      }
      case 'gota': return procesarGota(e, s, set, t)
      case 'organo': {
        const organos = { ...s.organos }
        if (organos[e.organo] && (e.estado === 'apagado' || e.estado === 'ok')) {
          organos[e.organo] = { ...organos[e.organo], activo: e.estado !== 'apagado' }
        }
        set({ organoEstado: { ...s.organoEstado, [e.organo]: { estado: e.estado, mensaje: e.mensaje, t } }, organos })
        break
      }
      case 'log': {
        const logs = [...s.logs, e].slice(-MAX_LOG)
        set({ logs, narrador: { ...e, tLocal: t } })
        break
      }
      case 'memoria': {
        if (e.accion === 'rayo') {
          set({ rayos: [...s.rayos.filter((r) => t - r.t < 4), { a: e.a, b: e.b, t }] })
          break
        }
        const r = e.recuerdo
        const recuerdos = { ...s.recuerdos }
        if (r.estado === 'eliminado') delete recuerdos[r.id]
        else recuerdos[r.id] = r
        const destellos = { ...s.destellos }
        if (e.destello || e.nuevo || e.contagio || e.caducado) {
          destellos[r.id] = { t, tipo: e.contagio ? 'contagio' : e.caducado ? 'caducado' : e.nuevo ? 'nuevo' : 'destello' }
        }
        set({ recuerdos, destellos })
        break
      }
      case 'hormonas': {
        const { metricas, ts, t: _t, organos: listaOrganos, dias, ...sangre } = e
        const historia = [...s.historia, { t, inf: sangre.inflamacion, pre: sangre.presion, fat: sangre.fatiga, salud: metricas.salud }].slice(-MAX_HIST)
        const organos = { ...s.organos }
        for (const o of listaOrganos ?? []) organos[o.id] = o
        set({ sangre, metricas, historia, organos, dias: dias ?? s.dias })
        break
      }
      case 'cascada':
        set({ ondas: [...s.ondas.filter((o) => t - o.t < 4), { ...e, t }] })
        break
      case 'anticuerpo': {
        const lista = s.anticuerpos.filter((a) => a.id !== e.anticuerpo.id)
        set({ anticuerpos: [...lista, e.anticuerpo], ultimoAnticuerpo: { ...e, t } })
        break
      }
      case 'consulta':
        if (e.accion === 'inicio') set({ consulta: { fase: 'inicio', pregunta: e.pregunta, ids: [], t }, foco: 'cerebro' })
        else if (e.accion === 'recuperados') set({ consulta: { ...s.consulta, fase: 'recuperados', ids: e.ids, historicos: e.historicos, puntajes: e.puntajes, t } })
        else set({ consulta: { ...s.consulta, fase: 'fin', respuesta: e.respuesta, comprometida: e.comprometida, t } })
        break
      case 'sueno':
        set({ sueno: e.accion === 'inicio' ? { fase: 'inicio', t, tokens: e.tokens } : { ...e, fase: 'fin', t }, foco: 'cerebro' })
        break
      case 'chat':
        set({ chat: [...s.chat, { ...e, tLocal: t }].slice(-60) })
        break
      case 'escenario':
        if (e.accion === 'inicio') set({ escenario: { ...e, t }, foco: e.foco })
        else set({ escenarioCorriendo: null, hechosEscenarios: { ...s.hechosEscenarios, [e.id]: true } })
        break
      case 'reinicio':
        set({ gotas: {}, recuerdos: {}, anticuerpos: [], logs: [], chat: [], rayos: [], ondas: [], destellos: {},
              consulta: null, sueno: null, escenario: null, narrador: null, historia: [], hechosEscenarios: {},
              organoEstado: {}, seleccion: null, traza: null, veredictos: [] })
        break
      default:
    }
  },
}))

function procesarGota(e, s, set, t) {
  const gotas = { ...s.gotas }
  const pulsos = { ...s.pulsos, [e.organo]: t }
  if (e.accion === 'crear') {
    gotas[e.id] = { id: e.id, texto: e.texto, fuente: e.fuente, organo: 'boca', desde: null, t0: t, estado: 'normal' }
    set({ gotas, pulsos })
    return
  }
  if (e.accion === 'dividir') {
    const padre = gotas[e.id]
    delete gotas[e.id]
    e.hijos.forEach((h, i) => {
      gotas[h.id] = { id: h.id, texto: h.texto, fuente: padre?.fuente, organo: 'estomago', desde: null, t0: t,
                      estado: 'normal', offset: i, total: e.hijos.length }
    })
    set({ gotas, pulsos })
    return
  }
  const g = gotas[e.id]
  if (!g) return
  if (e.accion === 'mover') {
    gotas[e.id] = { ...g, desde: g.organo, organo: e.organo, t0: t, estado: e.estado || g.estado }
    set({ gotas, pulsos })
  } else if (e.accion === 'fin') {
    gotas[e.id] = { ...g, fin: e.resultado, tFin: t, recuerdo: e.recuerdo }
    set({ gotas, pulsos })
    setTimeout(() => useStore.getState().quitarGota(e.id), 1000 + useStore.getState().paso * 1800)
  }
}
