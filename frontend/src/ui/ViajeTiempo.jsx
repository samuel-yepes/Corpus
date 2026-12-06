// Memoria bitemporal en vivo: mueve la barra y mira qué sabía el agente en cada momento.
import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'
import { ListaRecuerdos } from './Memoria'

const hora = (ts) => new Date(ts * 1000).toLocaleString('es', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit', second: '2-digit' })

export default function ViajeTiempo() {
  const recuerdos = useStore((s) => s.recuerdos)
  const [paso, setPaso] = useState(null) // null = ahora (sigue a los datos nuevos)
  const [pasado, setPasado] = useState([])
  const [error, setError] = useState(false)

  // un punto de la barra por cada recuerdo que entró, y uno más al final: «Ahora»
  const instantes = useMemo(() => [...new Set(Object.values(recuerdos).map((r) => r.creado))].sort((a, b) => a - b), [recuerdos])
  const fin = instantes.length
  const i = paso == null ? fin : Math.min(paso, fin)
  const esAhora = i === fin
  const t = instantes[i]
  const siguiente = instantes[i + 1]
  // justo después de guardarse el dato (el viejo se retira un instante más tarde), sin llegar al siguiente
  const ts = esAhora ? null : siguiente == null ? t + 0.5 : Math.min(t + 0.5, (t + siguiente) / 2)

  useEffect(() => {
    if (ts == null) return undefined
    let vigente = true
    const id = setTimeout(() => api.aFecha(ts)
      .then((r) => { if (vigente) { setPasado(r.recuerdos); setError(false) } })
      .catch(() => vigente && setError(true)), 120)
    return () => { vigente = false; clearTimeout(id) }
  }, [ts])

  if (!fin) return <p className="explica">Cuando el agente recuerde algo, aquí podrás volver atrás en el tiempo.</p>
  const lista = esAhora ? Object.values(recuerdos).filter((r) => r.estado === 'sano').sort((a, b) => a.creado - b.creado) : pasado
  return (
    <div className="viaje">
      <label>
        <span>{esAhora ? <>Lo que sabe <b>ahora</b></> : <>Lo que sabía el <b>{hora(t)}</b></>}</span>
        <input type="range" min={0} max={fin} value={i} aria-valuetext={esAhora ? 'Ahora' : hora(t)}
               onChange={(e) => setPaso(Number(e.target.value) === fin ? null : Number(e.target.value))} />
        <span className="viaje-ext"><small>Primer recuerdo</small><small>Ahora</small></span>
      </label>
      {error && !esAhora && <p className="rojo">No se pudo consultar la memoria.</p>}
      <ListaRecuerdos lista={lista} nota={(r) => {
        const hoy = recuerdos[r.id]?.estado ?? r.estado
        return hoy !== 'sano' && <em className="eti t-neutro">{{ historico: 'luego cambió', consolidado: 'luego se resumió' }[hoy] ?? 'luego se retiró'}</em>
      }} />
      {!lista.length && !error && <p className="explica">En ese momento no tenía recuerdos activos.</p>}
    </div>
  )
}
