// Página de la demo. Se carga aparte (import dinámico) para que la intro no descargue el cuerpo 3D.
import { lazy, Suspense } from 'react'
import Sidebar from './Sidebar'
import Ficha from './Fichas'
import AgentesCard from './AgentesCard'
import { Cabecera, DatoClave, GrafoCard, MemoriaCard, QuePasa, RecorridoMini } from './PanelesDemo'
import '../demo2.css'

const Cuerpo3D = lazy(() => import('./Cuerpo3D'))
const CuerpoImagen = lazy(() => import('./CuerpoImagen'))

// Cuerpo 3D de Blender por defecto; ?2d muestra el cuerpo ilustrado en capas y ?3d el cuerpo procedural antiguo
const params = new URLSearchParams(location.search)
export const USAR_3D = params.has('3d')
const USAR_2D = params.has('2d')

export default function Demo() {
  return (
    <div className="demo2">
      <Sidebar />
      <div className="principal">
        <Cabecera />
        <div className="escenario-demo">
          <main className="zona-cuerpo">
            <div className="halo" />
            {!USAR_3D && (
              <Suspense fallback={<div className="cargando3d cargando-centro">Cargando cuerpo 3D…</div>}>
                {USAR_2D ? <CuerpoImagen /> : <Cuerpo3D />}
              </Suspense>
            )}
            <DatoClave />
            <GrafoCard />
            <Ficha />
          </main>
          <aside className="col-info">
            <QuePasa />
            <RecorridoMini />
            <AgentesCard />
            <MemoriaCard />
          </aside>
        </div>
      </div>
    </div>
  )
}
