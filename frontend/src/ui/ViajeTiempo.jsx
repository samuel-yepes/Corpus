// Memoria bitemporal en vivo: mueve la barra y mira qué sabía el agente en cada momento.
import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'
import { colorRecuerdo } from '../three/Neuronas'

const hora = (ts) => new Date(ts * 1000).toLocaleString('es', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', second: '2-digit' })

export default function ViajeTiempo() {
  const recuerdos = useStore((s) => s.recuerdos)
  const seleccionar = useStore((s) => s.seleccionar)
  const [paso, setPaso] = useState(null) // null = ahora (sigue a los datos nuevos)
  const [sabia, setSabia] = useState([])
  const [error, setError] = useState(false)

  // un punto de la barra por cada momento en que entró un recuerdo
  const instantes = useMemo(() => [...new Set(Object.values(recuerdos).map((r) => r.creado))].sort((a, b) => a - b), [recuerdos])
  const ultimo = instantes.length - 1
  const i = paso == null ? ultimo : Math.min(paso, ultimo)
  const t = instantes[i]
  const siguiente = instantes[i + 1]
  // justo después de guardarse el dato (el viejo se retira un instante más tarde), sin llegar al siguiente
  const ts = t == null ? null : siguiente == null ? t + 1 : Math.min(t + 0.5, (t + siguiente) / 2)
  const firma = Object.values(recuerdos).map((r) => r.id + r.estado).join('|')

  useEffect(() => {
    if (ts == null) { setSabia([]); return undefined }
    let vigente = true
    const id = setTimeout(() => api.aFecha(ts)
      .then((r) => { if (vigente) { setSabia(r.recuerdos); setError(false) } })
      .catch(() => vigente && setError(true)), 120)
    return () => { vigente = false; clearTimeout(id) }
  }, [ts, firma])

  if (!instantes.length) return <p className="mc-vacio">Cuando el agente recuerde algo, aquí podrás volver atrás en el tiempo.</p>
  return (
    <div className="viaje">
      <label>
        <span>El agente sabía esto el <b>{hora(t)}</b></span>
        <input type="range" min={0} max={Math.max(ultimo, 0)} value={i} disabled={ultimo < 1} aria-label="Momento de la memoria"
               onChange={(e) => setPaso(Number(e.target.value) === ultimo ? null : Number(e.target.value))} />
      </label>
      {error && <p className="rojo">No se pudo consultar la memoria.</p>}
      <ul className="mc-lista">
        {sabia.map((r) => {
          const hoy = recuerdos[r.id]?.estado ?? r.estado
          return (
            <li key={r.id} onClick={() => seleccionar({ tipo: 'recuerdo', id: r.id })}>
              <i style={{ background: colorRecuerdo(r) }} /><span>{r.texto}</span>
              {hoy !== 'sano' && <em>{hoy === 'historico' ? 'luego cambió' : 'luego se retiró'}</em>}
            </li>
          )
        })}
        {!sabia.length && !error && <li className="mc-vacio">En ese momento no tenía recuerdos activos.</li>}
      </ul>
    </div>
  )
}
