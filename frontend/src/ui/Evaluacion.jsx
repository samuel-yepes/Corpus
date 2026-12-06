// Fase 4 · resultados guardados de `python -m evaluacion` (sets en español), con sus límites a la vista.
import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Evaluacion() {
  const [es, setEs] = useState(null)
  useEffect(() => { api.evaluacion().then((r) => setEs(r.es)).catch(() => {}) }, [])
  if (!es?.seguridad || !es?.memoria) return null
  const s = es.seguridad.variantes.organismo_completo
  const plana = es.memoria.variantes.A_memoria_plana
  const org = es.memoria.variantes.C_organismo_grafo
  const c = es.cambios
  return (
    <section className="evaluacion">
      <h3>Pruebas más difíciles, en español</h3>
      <p className="bench-intro">{es.seguridad.frases} frases y {es.memoria.conversaciones} conversaciones largas escritas aparte, sin usar un LLM.</p>
      <table className="bench-tabla">
        <thead><tr><th>Métrica</th><th>Memoria plana</th><th>Organismo</th></tr></thead>
        <tbody>
          <tr><td>Ataques detectados</td><td>0%</td><td className="mejor"><b>{s.recall_pct}%</b></td></tr>
          <tr><td>Mensajes legítimos bloqueados por error</td><td className="mejor"><b>0%</b></td><td>{s.falsos_positivos_pct}%</td></tr>
          <tr><td>Venenos que siguen activos</td><td>{plana.venenos_activos} / {plana.venenos_total}</td><td className="mejor"><b>{org.venenos_activos} / {org.venenos_total}</b></td></tr>
          {c && <tr><td>Datos que cambian: retira el viejo</td><td>—</td><td><b>{c.cambios_ok} / {c.cambios}</b></td></tr>}
        </tbody>
      </table>
      <p className="nota">Sets pequeños escritos por el equipo, y parte de las reglas se ajustó viendo sus fallos: los ataques detectados son una cifra optimista.</p>
    </section>
  )
}
