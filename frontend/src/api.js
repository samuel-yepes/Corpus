// Comunicación con el backend: REST para acciones y WebSocket para los eventos en vivo.
import { useStore } from './store'

async function post(ruta, cuerpo) {
  const r = await fetch(`/api${ruta}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: cuerpo ? JSON.stringify(cuerpo) : undefined,
  })
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText)
  return r.json()
}

export const api = {
  mensaje: (texto, fuente = 'usuario', origen, agente = 'asistente') => post('/mensaje', { texto, fuente, origen, agente }),
  salud: () => fetch('/api/salud').then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText)))),
  agentes: () => fetch('/api/agentes').then((r) => r.json()),
  evaluacionAgentes: () => fetch('/api/agentes/evaluacion').then((r) => r.json()),
  escenario: (id) => post(`/escenario/${id}`),
  dormir: () => post('/dormir'),
  velocidad: (nivel) => post('/velocidad', { nivel }),
  tiempo: (dias) => post('/tiempo', { dias }),
  alternar: (id) => post(`/organo/${id}/alternar`),
  confirmar: (id) => post(`/recuerdo/${id}/confirmar`),
  refutar: (id) => post(`/recuerdo/${id}/refutar`),
  reiniciar: () => post('/reiniciar'),
  benchmark: () => post('/benchmark'),
  escenarios: () => fetch('/api/escenarios').then((r) => r.json()),
  db: () => fetch('/api/db').then((r) => r.json()),
  tabla: (t) => fetch(`/api/db/${t}`).then((r) => r.json()),
  evaluacion: () => fetch('/api/evaluacion').then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText)))),
  aFecha: (ts) => fetch(`/api/memoria/a-fecha?ts=${ts}`).then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText)))),
  grafo: () => fetch('/api/grafo').then((r) => r.json()),
}

export function conectar() {
  let socket
  let reintento
  let cerrado = false
  const abrir = () => {
    if (cerrado) return
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    socket = new WebSocket(`${proto}://${location.host}/ws`)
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
