// Ventana para lo secundario. La ficha de un recuerdo se abre dentro para quedar por encima.
import { useEffect, useRef } from 'react'
import { X } from 'lucide-react'
import { VENTANAS } from '../textos'
import Ficha from './Fichas'

export default function Ventana({ id, cerrar, children }) {
  const d = useRef()
  const { pregunta, desc } = VENTANAS.find((v) => v.id === id)
  useEffect(() => { d.current.showModal() }, [])
  return (
    <dialog ref={d} className="ventana" onClose={cerrar} onClick={(e) => e.target === d.current && d.current.close()} aria-labelledby="ventana-t">
      <header>
        <div><h2 id="ventana-t">{pregunta}</h2><p>{desc}</p></div>
        <button className="bt bt-icono" aria-label="Cerrar ventana" onClick={() => d.current.close()}><X size={19} /></button>
      </header>
      <div className="ventana-cuerpo">{children}</div>
      <Ficha />
    </dialog>
  )
}
