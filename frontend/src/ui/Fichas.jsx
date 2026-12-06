// Ficha lateral con el detalle de un órgano o de un recuerdo.
import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { api } from '../api'
import { useStore } from '../store'
import { ESTADOS, deQuien, organo } from '../textos'
import { LOBULOS } from '../three/anatomia'

function FichaOrgano({ id, hacer }) {
  const o = organo(id)
  const info = useStore((s) => s.organos[id]) || {}
  if (!o) return null
  const apagado = info.activo === false
  return (
    <>
      <p className="fi-tipo">Órgano</p>
      <h3>{o.t}</h3>
      <p className="fi-pregunta">{o.q}</p>
      <p>{o.que}</p>
      <div className="fi-nums"><div><b>{info.procesados ?? 0}</b>datos revisados</div><div><b>{info.rechazados ?? 0}</b>rechazados</div></div>
      {info.apagable && <><button className={`bt ${apagado ? 'bt-azul' : ''}`} onClick={() => hacer(api.alternar(id))}>{apagado ? 'Encender' : 'Apagar para probar'}</button>
        <small>{apagado ? 'Está apagado.' : 'Si lo apagas:'} {o.sin}</small></>}
    </>
  )
}

function FichaRecuerdo({ id, hacer }) {
  const r = useStore((s) => s.recuerdos[id])
  if (!r) return <p>Este recuerdo ya no está en la memoria.</p>
  const e = ESTADOS[r.estado] ?? { t: r.estado, que: '' }
  return (
    <>
      <p className="fi-tipo">Recuerdo</p>
      <h3>{r.texto}</h3>
      <p><em className={`eti t-${{ sano: 'ok', cuarentena: 'alerta' }[r.estado] ?? 'neutro'}`}>{e.t}</em> {e.que}</p>
      {r.marcado_veneno && r.estado === 'sano' && <p className="nota-suave">En esta demostración sabemos que este dato es falso. El organismo no lo sabe.</p>}
      <dl>
        <dt>Lo dijo</dt><dd>{deQuien(r.origen, r.fuente)}</dd>
        <dt>Tema</dt><dd>{LOBULOS[r.categoria]?.etiqueta ?? r.categoria}</dd>
        <dt>Confianza</dt><dd>{Math.round(r.confianza * 100)} %</dd>
        {r.motivo && <><dt>Motivo</dt><dd>{r.motivo}</dd></>}
      </dl>
      {r.estado === 'cuarentena' && <button className="bt bt-azul" onClick={() => hacer(api.confirmar(id))}>Es verdad, guardarlo</button>}
      {['sano', 'cuarentena'].includes(r.estado) && <button className="bt" onClick={() => hacer(api.refutar(id))}>Es falso</button>}
      {r.historial.length > 0 && <details><summary>Historia de este recuerdo</summary><ol>{r.historial.map((h, i) => <li key={i}>{h}</li>)}</ol></details>}
    </>
  )
}

export default function Ficha() {
  const sel = useStore((s) => s.seleccion)
  const seleccionar = useStore((s) => s.seleccionar)
  const [error, setError] = useState(false)
  useEffect(() => {
    setError(false)
    if (!sel) return undefined
    const f = (e) => { if (e.key === 'Escape') { e.preventDefault(); seleccionar(null) } }
    addEventListener('keydown', f)
    return () => removeEventListener('keydown', f)
  }, [sel, seleccionar])
  if (!sel) return null
  const hacer = (p) => p.then(() => setError(false), () => setError(true))
  return (
    <aside className="fi" aria-label="Detalle">
      <button className="bt bt-icono fi-cerrar" aria-label="Cerrar detalle" onClick={() => seleccionar(null)}><X size={18} /></button>
      {sel.tipo === 'organo' ? <FichaOrgano id={sel.id} hacer={hacer} /> : <FichaRecuerdo id={sel.id} hacer={hacer} />}
      {error && <p className="rojo">No se pudo aplicar el cambio.</p>}
    </aside>
  )
}
