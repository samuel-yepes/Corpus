import { useEffect, useState } from 'react'
import { conectar } from './api'
import Escena from './three/Escena'
import Guion from './ui/Guion'
import Chat from './ui/Chat'
import FlujoLineal from './ui/Linea'
import PanelPestanas from './ui/PanelPestanas'
import Ficha from './ui/Fichas'
import Benchmark from './ui/Benchmark'
import VistaDatos from './ui/VistaDatos'
import { useStore } from './store'
import CuerpoImagen from './ui/CuerpoImagen'
import Cuerpo3D from './ui/Cuerpo3D'
import Sidebar from './ui/Sidebar'
import { Cabecera, DatoClave, GrafoCard, MemoriaCard, QuePasa, RecorridoMini } from './ui/PanelesDemo'
import AgentesCard from './ui/AgentesCard'
import './demo2.css'
import './inicio.css'
import Inicio from './ui/Inicio'

// Cuerpo 3D de Blender por defecto; ?2d muestra el cuerpo ilustrado en capas y ?3d el cuerpo procedural antiguo
const USAR_3D = new URLSearchParams(location.search).has('3d')
const USAR_2D = new URLSearchParams(location.search).has('2d')

// La base de datos se muestra aparte, en su propia pestaña del navegador: http://localhost:8000/#datos
function useRuta() {
  const [ruta, setRuta] = useState(location.hash)
  useEffect(() => {
    const f = () => setRuta(location.hash)
    addEventListener('hashchange', f)
    return () => removeEventListener('hashchange', f)
  }, [])
  return ruta
}

export default function App() {
  const ruta = useRuta()
  useEffect(() => (ruta === '#datos' ? undefined : conectar()), [ruta])
  const inflamado = useStore((s) => s.sangre.inflamacion > 0.35)
  const durmiendo = useStore((s) => s.sangre.durmiendo)
  const vista = useStore((s) => s.vista)

  if (ruta === '#datos') {
    return (
      <div className="app app-datos">
        <header className="barra"><div className="marca"><div className="logo"><span /></div><h1>Organismo · Base de datos</h1></div></header>
        <VistaDatos />
      </div>
    )
  }

  return (
    <div className={`app ${inflamado ? 'inflamado' : ''} ${durmiendo ? 'durmiendo' : ''} vista-${vista}`}>
      {USAR_3D && <Escena />}
      {vista === 'inicio' ? <Inicio /> : (
        <div className="demo2">
          <Sidebar />
          <div className="principal">
            <Cabecera />
            <div className="escenario-demo">
              <main className="zona-cuerpo">
                <div className="halo" />
                {!USAR_3D && (USAR_2D ? <CuerpoImagen /> : <Cuerpo3D />)}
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
      )}
      <Benchmark />
    </div>
  )
}
