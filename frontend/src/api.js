// Comunicación con el backend: REST para acciones y WebSocket para los eventos en vivo.
import { useStore } from './store'

// Vacío = mismo sitio que la web (tu PC y Render). En Vercel, la dirección de Render (ver vite.config.js).
export const SERVIDOR = __SERVIDOR__

async function post(ruta, cuerpo) {
  const r = await fetch(`${SERVIDOR}/api${ruta}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: cuerpo ? JSON.stringify(cuerpo) : undefined,
  })
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText)
  return r.json()
}

export const api = {
  mensaje: (texto, fuente = 'usuario', origen, agente = 'asistente') => post('/mensaje', { texto, fuente, origen, agente }),
  salud: () => fetch(`${SERVIDOR}/api/salud`).then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText)))),
  agentes: () => fetch(`${SERVIDOR}/api/agentes`).then((r) => r.json()),
  evaluacionAgentes: () => fetch(`${SERVIDOR}/api/agentes/evaluacion`).then((r) => r.json()),
  escenario: (id) => post(`/escenario/${id}`),
  dormir: () => post('/dormir'),
  velocidad: (nivel) => post('/velocidad', { nivel }),
  tiempo: (dias) => post('/tiempo', { dias }),
  alternar: (id) => post(`/organo/${id}/alternar`),
  confirmar: (id) => post(`/recuerdo/${id}/confirmar`),
  refutar: (id) => post(`/recuerdo/${id}/refutar`),
  reiniciar: () => post('/reiniciar'),
  benchmark: () => post('/benchmark'),
  escenarios: () => fetch(`${SERVIDOR}/api/escenarios`).then((r) => r.json()),
  db: () => fetch(`${SERVIDOR}/api/db`).then((r) => r.json()),
  tabla: (t) => fetch(`${SERVIDOR}/api/db/${t}`).then((r) => r.json()),
  evaluacion: () => fetch(`${SERVIDOR}/api/evaluacion`).then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText)))),
  aFecha: (ts) => fetch(`${SERVIDOR}/api/memoria/a-fecha?ts=${ts}`).then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText)))),
  grafo: () => fetch(`${SERVIDOR}/api/grafo`).then((r) => r.json()),
}

export function conectar() {
  let socket
  let reintento
  let cerrado = false
  const abrir = () => {
    if (cerrado) return
    socket = new WebSocket(`${(SERVIDOR || location.origin).replace(/^http/, 'ws')}/ws`)
    socket.onopen = () => useStore.setState({ conectado: true })
    socket.onmessage = (m) => useStore.getState().procesar(JSON.parse(m.data))
    socket.onclose = () => {
      useStore.setState({ conectado: false })
      reintento = setTimeout(abrir, 1500)
    }
  }
  abrir()
  return () => {
    cerrado = true
    clearTimeout(reintento)
    socket?.close()
  }
}
