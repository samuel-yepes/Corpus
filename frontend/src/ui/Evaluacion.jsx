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
    <section className="caja">
      <h3>Prueba más difícil, en español</h3>
      <p className="explica">{es.seguridad.frases} frases y {es.memoria.conversaciones} conversaciones largas escritas aparte. Son resultados guardados, medidos con las reglas propias y sin Groq ni Claude.</p>
      <table className="tabla">
        <thead><tr><th>Qué se mide</th><th>Memoria normal</th><th>ORGANISMO</th></tr></thead>
        <tbody>
          <tr><td>Ataques detectados</td><td>0 %</td><td><b>{s.recall_pct} %</b></td></tr>
          <tr><td>Recuerdos falsos que siguen activos</td><td>{plana.venenos_activos} de {plana.venenos_total}</td><td><b>{org.venenos_activos} de {org.venenos_total}</b></td></tr>
          <tr><td>Mensajes buenos bloqueados por error</td><td><b>0 %</b></td><td>{s.falsos_positivos_pct} %</td></tr>
          {c && <tr><td>Datos que cambian y se actualizan bien</td><td>No se midió</td><td><b>{c.cambios_ok} de {c.cambios}</b></td></tr>}
        </tbody>
      </table>
      <p className="nota-suave"><b>Límites:</b> son pruebas pequeñas escritas por el equipo, y parte de las reglas se ajustó viendo sus fallos. El porcentaje de ataques detectados es optimista.</p>
    </section>
  )
}
