// Vaciar la memoria pide confirmación en el propio botón, sin ventanas emergentes.
import { useState } from 'react'
import { RotateCcw } from 'lucide-react'
import { api } from '../api'
import { useStore } from '../store'

export default function BotonReinicio({ texto = 'Vaciar la memoria', alTerminar, className = 'bt' }) {
  const [fase, setFase] = useState('')
  const n = useStore((s) => Object.keys(s.recuerdos).length)
  const corriendo = useStore((s) => !!s.escenarioCorriendo)
  const vaciar = async () => {
    try {
      useStore.getState().procesar({ t: 'estado_completo', ...(await api.reiniciar()) })
      setFase('')
      alTerminar?.()
    } catch { setFase('error') }
  }
  if (fase === 'seguro') {
    return (
      <div className="confirma" role="group" aria-label="Confirmar">
        <p>Se {n === 1 ? "borrará 1 recuerdo" : `borrarán ${n} recuerdos`} y lo aprendido de los ataques. No se puede deshacer.</p>
        <button className="bt bt-peligro" onClick={vaciar}>Sí, borrar todo</button>
        <button className="bt" autoFocus onClick={() => setFase('')}>Cancelar</button>
      </div>
    )
  }
  return (
    <>
      <button className={className} disabled={corriendo} onClick={() => (n ? setFase('seguro') : vaciar())}><RotateCcw size={16} /> {texto}</button>
      {fase === 'error' && <p className="rojo">No se pudo vaciar. Comprueba que el servidor está encendido.</p>}
    </>
  )
}
