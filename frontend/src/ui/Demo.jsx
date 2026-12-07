// La demo en una sola pantalla: historia a la izquierda, cuerpo en el centro, qué pasa y chat a la derecha.
// Lo secundario (memoria, agentes, resultados, ajustes, ayuda) se abre en ventanas.
import { lazy, Suspense, useState } from 'react'
import { SERVIDOR } from '../api'
import { useStore } from '../store'
import Agentes from './Agentes'
import Ajustes from './Ajustes'
import Ayuda from './Ayuda'
import Conversacion from './Conversacion'
import Ficha from './Fichas'
import Memoria from './Memoria'
import Resultados from './Benchmark'
import Ventana from './Ventana'
import { Cabecera, Explicacion, Fases, Guion, MemoriaResumen, useGuion } from './Principal'
import { QuePasa } from './Seguimiento'
import '../demo2.css'
import '../app.css'

const Cuerpo3D = lazy(() => import('./Cuerpo3D'))
const CuerpoImagen = lazy(() => import('./CuerpoImagen'))

// Cuerpo 3D de Blender por defecto; ?2d muestra el cuerpo ilustrado en capas y ?3d el cuerpo procedural antiguo
const params = new URLSearchParams(location.search)
const USAR_3D = params.has('3d')
const USAR_2D = params.has('2d')
const CONTENIDO = { memoria: Memoria, agentes: Agentes, resultados: Resultados, ajustes: Ajustes, ayuda: Ayuda }

export default function Demo() {
  const [ventana, setVentana] = useState(null)
  const conectado = useStore((s) => s.conectado)
  const guion = useGuion()
  const abrir = (id) => { useStore.getState().seleccionar(null); setVentana(id) }
  const Contenido = CONTENIDO[ventana]
  return (
    <div className="demo2">
      <Guion guion={guion} />
      <div className="principal">
        {!conectado && <p className="sin-conexion" role="status">{SERVIDOR ? 'Conectando con el servidor. Si estaba dormido, puede tardar un minuto…' : 'Sin conexión con el servidor. Reintentando…'}</p>}
        <Cabecera abrir={abrir} />
        <div className="escenario-demo">
          <main className="centro">
            <Explicacion guion={guion} className="arriba" />
            <div className="zona-cuerpo">
              <div className="halo" />
              {!USAR_3D && (
                <Suspense fallback={<div className="cargando3d cargando-centro">Cargando cuerpo 3D…</div>}>
                  {USAR_2D ? <CuerpoImagen /> : <Cuerpo3D />}
                </Suspense>
              )}
              <Fases />
            </div>
          </main>
          <aside className="col-info">
            <QuePasa />
            <MemoriaResumen abrir={abrir} />
            <Conversacion />
          </aside>
        </div>
      </div>
      {Contenido
        ? <Ventana key={ventana} id={ventana} cerrar={() => abrir(null)}><Contenido ir={abrir} /></Ventana>
        : <Ficha />}
    </div>
  )
}
