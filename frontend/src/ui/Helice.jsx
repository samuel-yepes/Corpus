// Hélice de ADN 3D de la intro: hecha de esferas agrupadas (estilo "arcilla" de Spline),
// con la cámara guiada por el scroll. El color cuenta la historia: coral (memoria expuesta),
// manchas oscuras (recuerdos envenenados) y azul limpio (memoria sana, igual que la demo).
import { Component, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Environment, Lightformer, PerformanceMonitor } from '@react-three/drei'
import { DPR, GL } from '../calidad'
import * as THREE from 'three'

// ------------------------------------------------------------------ poses por capítulo
// x, y: posición de la hélice · rz: inclinación · cam: distancia de la cámara · s: escala · anillo: opacidad del aro
export const POSES = [
  { x: 3.1, y: -0.1, rz: -0.72, cam: 12.5, s: 1, anillo: 0.75 },   // portada
  { x: -2.7, y: 0, rz: 0.52, cam: 11, s: 1, anillo: 0.25 },         // el problema
  { x: 1.9, y: 0.2, rz: -0.3, cam: 4.8, s: 1, anillo: 0 },          // la idea (primer plano)
  { x: 0, y: -2.35, rz: Math.PI / 2, cam: 10.5, s: 0.9, anillo: 0 }, // el recorrido (horizontal)
  { x: 2.8, y: 0, rz: -0.42, cam: 11.5, s: 1, anillo: 0.35 },       // resultados
  { x: 0, y: -0.2, rz: -0.16, cam: 13.5, s: 0.92, anillo: 0.9 },    // final
]
const CLAVES = Object.keys(POSES[0])

// Puntos de control a partir de los rangos [inicio, fin] de cada capítulo (en progreso 0..1).
export function construirPuntos(rangos) {
  const pts = []
  rangos.forEach(([a, b], i) => {
    pts.push([a, i])
    if (b > a + 1e-4) pts.push([b, i])
  })
  return pts
}

const suave = (t) => t * t * t * (t * (t * 6 - 15) + 10)

// Devuelve [i, j, t]: entre qué capítulos estamos y cuánto.
export function tramo(p, pts) {
  if (!pts.length) return [0, 0, 0]
  if (p <= pts[0][0]) return [pts[0][1], pts[0][1], 0]
  for (let k = 0; k < pts.length - 1; k++) {
    const [a, i] = pts[k]
    const [b, j] = pts[k + 1]
    if (p <= b) return [i, j, b > a ? suave((p - a) / (b - a)) : 1]
  }
  const u = pts[pts.length - 1][1]
  return [u, u, 0]
}

// ------------------------------------------------------------------ geometría de la hélice
const LARGO = 15
const RADIO = 1.3
const VUELTAS = 2.6
const COLORES = {
  coral: new THREE.Color('#ff6f4e'),
  coralClaro: new THREE.Color('#f4e9e5'),
  azul: new THREE.Color('#2a7fff'),
  azulClaro: new THREE.Color('#eaf2ff'),
  veneno: new THREE.Color('#3a0b12'),
  blanco: new THREE.Color('#f6f3f2'),
}

function aleatorio(semilla) {
  let s = semilla
  return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646
}

function crearEsferas() {
  const r = aleatorio(7)
  const lista = [] // { pos, radio, t (0..1 a lo largo), mancha (0..1) }
  // tramos "infectados": segmentos concretos de las hebras
  const focos = [0.16, 0.38, 0.57, 0.81].map((c) => [c, 0.035 + r() * 0.03])
  const enFoco = (t, hebra) => focos.some(([c, w], k) => (k % 2 === hebra || k === 2) && Math.abs(t - c) < w)

  const N = 250
  for (let h = 0; h < 2; h++) {
    for (let i = 0; i < N; i++) {
      const t = i / (N - 1)
      const ang = t * VUELTAS * Math.PI * 2 + h * Math.PI
      const y = (t - 0.5) * LARGO
      const cx = Math.cos(ang) * RADIO
      const cz = Math.sin(ang) * RADIO
      const grumos = 4 + Math.floor(r() * 2)
      for (let g = 0; g < grumos; g++) {
        // grumos repartidos alrededor del eje de la hebra: superficie "esponjosa" y continua
        const a = r() * Math.PI * 2
        const d = 0.08 + r() * 0.15
        lista.push({
          pos: [cx + Math.cos(a) * d, y + (r() - 0.5) * 0.12, cz + Math.sin(a) * d],
          radio: 0.1 + r() * 0.11,
          t,
          mancha: enFoco(t, h) && r() > 0.25 ? 1 : 0,
        })
      }
    }
  }
  // peldaños (pares de bases)
  const PELDANOS = 40
  for (let k = 0; k < PELDANOS; k++) {
    const t = (k + 0.5) / PELDANOS
    const ang = t * VUELTAS * Math.PI * 2
    const y = (t - 0.5) * LARGO
    const a = new THREE.Vector3(Math.cos(ang) * RADIO, y, Math.sin(ang) * RADIO)
    const b = new THREE.Vector3(Math.cos(ang + Math.PI) * RADIO, y, Math.sin(ang + Math.PI) * RADIO)
    const pasos = 17
    for (let q = 1; q < pasos; q++) {
      const u = q / pasos
      if (Math.abs(u - 0.5) < 0.03) continue // pequeña separación entre las dos bases
      const p = a.clone().lerp(b, u)
      for (let g = 0; g < 2; g++) lista.push({
        pos: [p.x + (r() - 0.5) * 0.1, p.y + (r() - 0.5) * 0.1, p.z + (r() - 0.5) * 0.1],
        radio: 0.055 + r() * 0.055,
        t,
        mancha: enFoco(t, 0) && r() > 0.5 ? 1 : 0,
      })
    }
  }
  return lista
}

function Adn({ estado }) {
  const malla = useRef()
  const esferas = useMemo(crearEsferas, [])
  const ultimo = useRef({ inf: -1, sal: -1 })
  const color = useMemo(() => new THREE.Color(), [])
  const sano = useMemo(() => new THREE.Color(), [])

  // matrices fijas
  useLayoutEffect(() => {
    const m = malla.current
    const o = new THREE.Object3D()
    esferas.forEach((e, i) => {
      o.position.set(...e.pos)
      o.scale.setScalar(e.radio)
      o.updateMatrix()
      m.setMatrixAt(i, o.matrix)
      m.setColorAt(i, COLORES.coral)
    })
    m.instanceMatrix.needsUpdate = true
    m.computeBoundingSphere()
  }, [esferas])

  useFrame(() => {
    const m = malla.current
    if (!m) return
    const { infeccionS: inf, saludS: sal } = estado.current
    const u = ultimo.current
    if (Math.abs(inf - u.inf) < 0.004 && Math.abs(sal - u.sal) < 0.004) return
    u.inf = inf
    u.sal = sal
    esferas.forEach((e, i) => {
      // degradado a lo largo de la hélice: arriba intenso, abajo casi blanco (como la referencia)
      const g = THREE.MathUtils.smoothstep(e.t, 0.12, 0.85)
      color.copy(COLORES.coral).lerp(COLORES.coralClaro, g)
      sano.copy(COLORES.azul).lerp(COLORES.azulClaro, g)
      // coral → blanco → azul (sin pasar por tonos morados)
      color.lerp(COLORES.blanco, THREE.MathUtils.smoothstep(sal, 0, 0.55))
      color.lerp(sano, THREE.MathUtils.smoothstep(sal, 0.45, 1))
      if (e.mancha) color.lerp(COLORES.veneno, inf * 0.92)
      m.setColorAt(i, color)
    })
    m.instanceColor.needsUpdate = true
  })

  return (
    <instancedMesh ref={malla} args={[undefined, undefined, esferas.length]} frustumCulled={false}>
      <sphereGeometry args={[1, 12, 9]} />
      <meshStandardMaterial roughness={0.58} metalness={0} envMapIntensity={0.9} />
    </instancedMesh>
  )
}

// ------------------------------------------------------------------ burbujas de vidrio y polvo
function Burbujas() {
  const malla = useRef()
  const datos = useMemo(() => {
    const r = aleatorio(31)
    return Array.from({ length: 16 }, () => ({
      x: (r() - 0.5) * 9, y: (r() - 0.5) * 12, z: (r() - 0.5) * 5, s: 0.12 + r() * 0.32, v: 0.08 + r() * 0.18, f: r() * 6,
    }))
  }, [])
  const o = useMemo(() => new THREE.Object3D(), [])
  useFrame(({ clock }) => {
    const t = clock.elapsedTime
    datos.forEach((d, i) => {
      const y = ((d.y + t * d.v + 6) % 12) - 6
      o.position.set(d.x + Math.sin(t * 0.4 + d.f) * 0.25, y, d.z)
      o.scale.setScalar(d.s)
      o.updateMatrix()
      malla.current.setMatrixAt(i, o.matrix)
    })
    malla.current.instanceMatrix.needsUpdate = true
  })
  return (
    <instancedMesh ref={malla} args={[undefined, undefined, datos.length]} frustumCulled={false}>
      <sphereGeometry args={[1, 24, 18]} />
      <meshPhysicalMaterial color="#ffffff" transparent opacity={0.28} roughness={0.05} metalness={0} clearcoat={1}
                            envMapIntensity={1.4} depthWrite={false} />
    </instancedMesh>
  )
}

function Polvo() {
  const geo = useMemo(() => {
    const r = aleatorio(99)
    const n = 420
    const pos = new Float32Array(n * 3)
    for (let i = 0; i < n; i++) {
      pos[i * 3] = (r() - 0.5) * 26
      pos[i * 3 + 1] = (r() - 0.5) * 18
      pos[i * 3 + 2] = (r() - 0.5) * 14 - 2
    }
    const g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3))
    return g
  }, [])
  const ref = useRef()
  useFrame((_, dt) => { ref.current.rotation.y += dt * 0.01 })
  return (
    <points ref={ref} geometry={geo}>
      <pointsMaterial size={0.035} color="#ffffff" transparent opacity={0.7} depthWrite={false} sizeAttenuation />
    </points>
  )
}

// ------------------------------------------------------------------ dirección de cámara
const lerpPose = (a, b, t, out) => {
  for (const k of CLAVES) out[k] = a[k] + (b[k] - a[k]) * t
  return out
}

function Director({ estado }) {
  const grupo = useRef()
  const giro = useRef()
  const aro = useRef()
  const aroMat = useRef()
  const { camera, scene } = useThree()
  const pose = useMemo(() => ({ ...POSES[0] }), [])
  const niebla = useMemo(() => new THREE.Fog('#f1ddd6', 8, 22), [])
  useEffect(() => {
    scene.fog = niebla
    return () => { scene.fog = null }
  }, [scene, niebla])

  useFrame(({ clock }, dt) => {
    const e = estado.current
    const d = Math.min(dt, 0.1)
    const [i, j, t] = tramo(e.p, e.puntos)
    lerpPose(POSES[i], POSES[j], t, pose)
    const D = THREE.MathUtils.damp
    const g = grupo.current

    // en pantallas estrechas la hélice se centra y se aleja un poco
    const estrecho = e.ancho < 900
    const x = estrecho ? pose.x * 0.25 : pose.x
    const extra = estrecho ? 3 : 0

    g.position.x = D(g.position.x, x, 3.2, d)
    g.position.y = D(g.position.y, pose.y + Math.sin(clock.elapsedTime * 0.6) * 0.08, 3.2, d)
    g.rotation.z = D(g.rotation.z, pose.rz, 3.2, d)
    g.scale.setScalar(D(g.scale.x, pose.s, 3.2, d))
    giro.current.rotation.y = clock.elapsedTime * 0.14 + e.pS * 9

    // estados de salud suavizados (los lee <Adn/>)
    e.infeccionS = D(e.infeccionS, e.infeccion, 3, d)
    e.saludS = D(e.saludS, e.salud, 2.5, d)

    // salida hacia la demo: la cámara se zambulle en la hélice
    const camZ = e.saliendo ? 1.2 : pose.cam + extra
    camera.position.z = D(camera.position.z, camZ, e.saliendo ? 2.6 : 2.4, d)
    camera.position.x = D(camera.position.x, e.px * 0.45, 2, d)
    camera.position.y = D(camera.position.y, -e.py * 0.3, 2, d)
    camera.lookAt(e.saliendo ? g.position.x : 0, 0, 0)

    // aro de vidrio
    aro.current.position.x = g.position.x
    aro.current.position.y = g.position.y
    aro.current.rotation.z = clock.elapsedTime * 0.05
    aroMat.current.opacity = D(aroMat.current.opacity, pose.anillo * 0.8, 3, d)

    // la niebla toma el color del fondo para dar profundidad
    niebla.color.set(e.fondo)
    niebla.near = camera.position.z - 1.5
    niebla.far = camera.position.z + 11
  })

  return (
    <>
      <group ref={grupo} position={[POSES[0].x, POSES[0].y, 0]} rotation={[0, 0, POSES[0].rz]}>
        <group ref={giro}>
          <Adn estado={estado} />
        </group>
      </group>
      <group ref={aro}>
        <mesh rotation={[0.08, -0.25, 0]}>
          <torusGeometry args={[4.3, 0.014, 12, 160]} />
          <meshBasicMaterial ref={aroMat} color="#ffffff" transparent opacity={0.6} depthWrite={false} fog={false} />
        </mesh>
      </group>
      <Burbujas />
      <Polvo />
    </>
  )
}

// Si WebGL falla, la intro sigue funcionando solo con el degradado de fondo.
class SinWebGL extends Component {
  state = { error: false }
  static getDerivedStateFromError() { return { error: true } }
  render() { return this.state.error ? null : this.props.children }
}

export default function Helice({ estado }) {
  const [dpr, setDpr] = useState(DPR[1])
  return (
    <SinWebGL>
      <Canvas dpr={dpr} camera={{ position: [0, 0, 12.5], fov: 32, near: 0.1, far: 60 }} gl={GL}>
        <PerformanceMonitor onDecline={() => setDpr(1)} onIncline={() => setDpr(DPR[1])} flipflops={3} onFallback={() => setDpr(1)} />
        <ambientLight intensity={0.55} />
        <directionalLight position={[-5, 8, 6]} intensity={1.7} color="#ffffff" />
        <directionalLight position={[6, -3, 4]} intensity={0.45} color="#ffffff" />
        <Environment resolution={128}>
          <Lightformer intensity={1.6} position={[0, 5, 6]} scale={[12, 4, 1]} />
          <Lightformer intensity={0.9} position={[-7, 0, 2]} rotation-y={Math.PI / 2} scale={[8, 8, 1]} color="#fff3ee" />
          <Lightformer intensity={0.7} position={[7, -2, 2]} rotation-y={-Math.PI / 2} scale={[8, 8, 1]} color="#f2f7ff" />
        </Environment>
        <Director estado={estado} />
      </Canvas>
    </SinWebGL>
  )
}
