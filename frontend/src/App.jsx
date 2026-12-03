import { lazy, Suspense, useEffect, useState } from 'react'
import { conectar } from './api'
import { useStore } from './store'
import Benchmark from './ui/Benchmark'
import './inicio.css'

// Cada pantalla es su propio paquete: la intro no descarga la demo (ni el cuerpo 3D) y viceversa.
const Inicio = lazy(() => import('./ui/Inicio'))
const Demo = lazy(() => import('./ui/Demo'))
const VistaDatos = lazy(() => import('./ui/VistaDatos'))
const Escena = lazy(() => import('./three/Escena'))
const USAR_3D = new URLSearchParams(location.search).has('3d')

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

const Cargando = () => <div className="pantalla-carga"><span /></div>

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
        <Suspense fallback={<Cargando />}><VistaDatos /></Suspense>
      </div>
    )
  }

  return (
    <div className={`app ${inflamado ? 'inflamado' : ''} ${durmiendo ? 'durmiendo' : ''} vista-${vista}`}>
      <Suspense fallback={<Cargando />}>
        {USAR_3D && <Escena />}
        {vista === 'inicio' ? <Inicio /> : <Demo />}
      </Suspense>
      <Benchmark />
    </div>
  )
}
