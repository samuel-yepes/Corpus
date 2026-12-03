// Cuerpo humano 3D (modelo de Blender con la luz horneada: modelo/humano/hornear_humano.py).
// Cada órgano es una malla con nombre; aquí se iluminan, se recorren y se etiquetan en vivo.
// La luz está horneada en los vértices (Cycles) y la textura original de 4K se conserva intacta:
// MeshBasicMaterial muestra textura × luz, nítido y sin coste de luces en tiempo real.
import { Component, memo, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Html, Line, OrbitControls, PerformanceMonitor, QuadraticBezierLine, useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import { MessageCircle, ShieldCheck } from 'lucide-react'
import { ahora, useStore } from '../store'
import CuerpoImagen from './CuerpoImagen'
import './cuerpo3d.css'
import { DPR, GL } from '../calidad'

// importado como recurso: Vite le pone un hash al nombre, así cada horneado nuevo evita la caché
import MODELO from '../assets/humano.glb?url'
const DRACO = '/draco/'

// órgano del backend → malla del modelo
const MALLA = { cerebro: 'Cerebro', corazon: 'Corazon', higado: 'Higado', estomago: 'Estomago', rinones: 'Rinones' }
// (Pulmones, Intestinos y Vasos también son mallas propias, pero solo decorativas)
const NOMBRE = { cerebro: 'Cerebro', boca: 'Boca', ganglios: 'Ganglios', corazon: 'Corazón', higado: 'Hígado', estomago: 'Estómago', rinones: 'Riñones' }
const ORDEN = ['boca', 'estomago', 'higado', 'ganglios', 'rinones', 'corazon', 'cerebro']
// lado de la etiqueta (-1 izquierda, 1 derecha) y altura (y) donde se coloca
const ETIQUETAS = { cerebro: -1, boca: 1, ganglios: 1, corazon: 1, higado: -1, estomago: 1, rinones: -1 }
const X_ETIQUETA = 0.5
// separación vertical para que no se pisen etiquetas de órganos cercanos
const DESPLAZA = { ganglios: 0.06, corazon: -0.03, estomago: -0.02 }

// Puntos fijos (los de los órganos con malla se calculan del propio modelo)
const FIJOS = {
  boca: [0, 0.795, 0.125],
  ganglios: [0.175, 0.57, 0.07],
  desecho: [0, -0.1, 0.16],
  guardado: [0, 1.13, 0.05],
  cuarentena: [0.33, 0.66, 0.08],
}
const GANGLIOS = [[-0.045, 0.72, 0.075], [0.045, 0.72, 0.075], [-0.175, 0.57, 0.07], [0.175, 0.57, 0.07], [-0.085, 0.0, 0.11], [0.085, 0.0, 0.11]]

const COLOR = { normal: '#0b6bcb', sana: '#0b6bcb', toxica: '#e11d48', sospechosa: '#ea580c', ruido: '#94a3b8' }
const COLOR_FIN = { guardada: '#16a34a', desechada: '#94a3b8', destruida: '#e11d48', cuarentena: '#ea580c', reforzada: '#16a34a' }

const suave = (x) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2)
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _m = new THREE.Vector3()

// punto de control de la curva entre dos órganos: por delante del cuerpo
function control(a, b) {
  return [(a[0] + b[0]) / 2 + (b[1] - a[1]) * 0.1, (a[1] + b[1]) / 2, Math.max(a[2], b[2]) + 0.12]
}
function enCurva(a, b, t, out) {
  const c = control(a, b)
  _a.fromArray(a); _b.fromArray(b); _m.fromArray(c)
  const u = 1 - t
  return out.set(
    u * u * _a.x + 2 * u * t * _m.x + t * t * _b.x,
    u * u * _a.y + 2 * u * t * _m.y + t * t * _b.y,
    u * u * _a.z + 2 * u * t * _m.z + t * t * _b.z)
}

// estado de un órgano en el instante t
function estadoDe(s, id, t) {
  const activo = s.organos[id]?.activo !== false
  const e = s.organoEstado[id]
  const alerta = !!(e && e.estado === 'alerta' && t - e.t < 5)
  const trabajando = t - (s.pulsos[id] ?? -10) < Math.max(1, s.paso * 1.1)
  return { activo, alerta, trabajando }
}

// re-render periódico para lo que depende del tiempo (etiquetas, veredictos)
function useTic(ms = 150, activo = true) {
  const [, set] = useState(0)
  useEffect(() => {
    if (!activo) return undefined
    const id = setInterval(() => set((n) => n + 1), ms)
    return () => clearInterval(id)
  }, [ms, activo])
}

// Estado de cada etiqueta como texto corto («a·t·-»): solo se re-renderiza cuando de verdad cambia
// (antes se redibujaban las 7 etiquetas con sus líneas cada 150 ms aunque nada hubiera cambiado).
function firmaEtiquetas() {
  const s = useStore.getState()
  const t = ahora()
  return Object.keys(ETIQUETAS).map((id) => {
    const e = estadoDe(s, id, t)
    return `${e.activo ? 1 : 0}${e.alerta ? 1 : 0}${e.trabajando ? 1 : 0}`
  }).join('|')
}
function useFirmaEtiquetas() {
  const [firma, setFirma] = useState(firmaEtiquetas)
  useEffect(() => {
    const id = setInterval(() => setFirma(firmaEtiquetas()), 150)
    return () => clearInterval(id)
  }, [])
  return firma
}

// ------------------------------------------------------------------ modelo
function Modelo({ alListo }) {
  const { scene } = useGLTF(MODELO, DRACO)
  const gl = useThree((s) => s.gl)
  const seleccionar = useStore((s) => s.seleccionar)

  const { mallas, puntos } = useMemo(() => {
    const mallas = {}
    const aniso = gl.capabilities.getMaxAnisotropy()
    scene.traverse((o) => {
      if (!o.isMesh) return
      const map = o.material.map
      if (map) { map.anisotropy = aniso; map.colorSpace = THREE.SRGBColorSpace; map.needsUpdate = true }
      // color = textura original 4K × luz horneada en los vértices (atributo COLOR_0)
      o.material = new THREE.MeshBasicMaterial({ map, color: '#ffffff', vertexColors: !!o.geometry.attributes.color })
      mallas[o.name] = o
    })
    scene.updateMatrixWorld(true)
    const puntos = { ...FIJOS }
    for (const [id, nombre] of Object.entries(MALLA)) {
      const m = mallas[nombre]
      if (!m) continue
      const caja = new THREE.Box3().setFromObject(m)
      const c = caja.getCenter(new THREE.Vector3())
      puntos[id] = [c.x, c.y, caja.max.z + 0.015]
    }
    // Para poder latir/contraerse, cada órgano gira y escala alrededor de su propio centro.
    for (const nombre of [...Object.values(MALLA), 'Pulmones']) {
      const m = mallas[nombre]
      if (!m || m.userData.base) continue
      m.geometry.computeBoundingBox()
      const c = m.geometry.boundingBox.getCenter(new THREE.Vector3())
      m.geometry.translate(-c.x, -c.y, -c.z)
      m.position.add(c.multiply(m.scale).applyQuaternion(m.quaternion))
      m.userData.base = { pos: m.position.clone(), rot: m.rotation.clone(), escala: m.scale.clone() }
      m.userData.fuerza = 0
    }
    return { mallas, puntos }
  }, [scene, gl])

  useEffect(() => { alListo(puntos) }, [puntos, alListo])
  useFrame((_, dt) => animarOrganos(mallas, dt))

  return (
    <group>
      <primitive object={scene} />
      {Object.entries(MALLA).map(([id, nombre]) => mallas[nombre] && (
        <Resalte key={id} id={id} malla={mallas[nombre]} onClick={() => seleccionar({ tipo: 'organo', id })} />
      ))}
    </group>
  )
}

// ------------------------------------------------------------------ movimiento de los órganos
// Latido «lub-dub»: dos golpes por ciclo, el segundo más suave.
function latido(fase) {
  const f = fase % 1
  const golpe = (c, a) => Math.exp(-(((f - c) / 0.055) ** 2)) * a
  return golpe(0.1, 1) + golpe(0.32, 0.55)
}

// Cada órgano tiene su propio gesto. `f` (0..1) es cuánto está trabajando ahora mismo,
// suavizado para que el movimiento empiece y termine sin saltos. Nunca encoge por debajo
// de su tamaño real (no se abren huecos en el cuerpo).
const GESTOS = {
  // el corazón siempre late; al bombear un dato late más rápido y más fuerte
  corazon: (t, f, s) => {
    const k = latido(t * (1.05 + 1.1 * f + (s.alerta ? 0.6 : 0))) * (0.022 + 0.07 * f)
    return { e: [1 + k, 1 + k * 1.1, 1 + k * 0.8] }
  },
  // el estómago se retuerce (peristalsis) mientras digiere
  estomago: (t, f) => ({
    e: [1 + 0.05 * f * (0.5 + 0.5 * Math.sin(t * 7)), 1 + 0.05 * f * (0.5 + 0.5 * Math.sin(t * 7 + 1.6)), 1 + 0.03 * f],
    r: 0.04 * f * Math.sin(t * 3.5),
  }),
  // el hígado se contrae en pulsos al filtrar
  higado: (t, f) => { const k = 0.055 * f * Math.abs(Math.sin(t * 5)); return { e: [1 + k, 1 + k * 0.7, 1 + k] } },
  // los riñones laten a ritmo de filtrado
  rinones: (t, f) => { const k = 0.07 * f * Math.max(0, Math.sin(t * 8)); return { e: [1 + k, 1 + k, 1 + k] } },
  // el cerebro pulsa al guardar o recordar
  cerebro: (t, f) => { const k = 0.012 + 0.035 * f * (0.5 + 0.5 * Math.sin(t * 6)); return { e: [1 + k, 1 + k, 1 + k] } },
}

function animarOrganos(mallas, dt) {
  const t = ahora()
  const s = useStore.getState()
  const dormido = s.sangre.durmiendo
  for (const [id, nombre] of Object.entries(MALLA)) {
    const m = mallas[nombre]
    const base = m?.userData.base
    if (!base) continue
    const e = estadoDe(s, id, t)
    const objetivo = !e.activo ? 0 : e.trabajando ? 1 : e.alerta ? 0.7 : 0
    m.userData.fuerza += (objetivo - m.userData.fuerza) * Math.min(1, dt * 5)
    const tt = dormido ? t * 0.45 : t
    const g = e.activo ? GESTOS[id](tt, m.userData.fuerza, e) : { e: [1, 1, 1] }
    m.scale.set(base.escala.x * g.e[0], base.escala.y * g.e[1], base.escala.z * g.e[2])
    m.rotation.set(base.rot.x, base.rot.y, base.rot.z + (g.r ?? 0))
    // en alerta el órgano tiembla
    const temblor = e.alerta && e.activo ? 0.0025 * Math.sin(t * 55) : 0
    m.position.set(base.pos.x + temblor, base.pos.y, base.pos.z + 0.004 * m.userData.fuerza)
  }
  // los pulmones respiran siempre (más rápido con inflamación, más lento al dormir)
  const p = mallas.Pulmones
  if (p?.userData.base) {
    const ritmo = dormido ? 0.16 : 0.26 + 0.35 * s.sangre.inflamacion
    const k = 0.022 * (0.5 - 0.5 * Math.cos(t * ritmo * Math.PI * 2))
    p.scale.set(p.userData.base.escala.x * (1 + k), p.userData.base.escala.y * (1 + k * 0.6), p.userData.base.escala.z * (1 + k))
  }
}

// Capa por encima de cada órgano: azul al trabajar, roja en alerta, gris si está apagado.
function Resalte({ id, malla, onClick }) {
  const ref = useRef()
  const mat = useMemo(() => new THREE.MeshBasicMaterial({
    color: '#3b82f6', transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
  }), [])
  const [encima, setEncima] = useState(false)
  useEffect(() => { document.body.style.cursor = encima ? 'pointer' : ''; return () => { document.body.style.cursor = '' } }, [encima])
  useFrame(() => {
    // la capa sigue al órgano mientras se mueve
    if (ref.current) { ref.current.position.copy(malla.position); ref.current.rotation.copy(malla.rotation); ref.current.scale.copy(malla.scale) }
    const t = ahora()
    const s = useStore.getState()
    const e = estadoDe(s, id, t)
    const onda = 0.5 + 0.5 * Math.sin(t * 6)
    if (!e.activo) { mat.blending = THREE.NormalBlending; mat.color.set('#1e293b'); mat.opacity = 0.55 }
    else if (e.alerta) { mat.blending = THREE.AdditiveBlending; mat.color.set('#ff2d55'); mat.opacity = 0.35 + 0.35 * onda }
    else if (e.trabajando) { mat.blending = THREE.AdditiveBlending; mat.color.set('#3b9dff'); mat.opacity = 0.25 + 0.3 * onda }
    else if (encima) { mat.blending = THREE.AdditiveBlending; mat.color.set('#3b9dff'); mat.opacity = 0.18 }
    else mat.opacity = 0
    mat.needsUpdate = true
  })
  return (
    <mesh ref={ref} geometry={malla.geometry} material={mat} onClick={(e) => { e.stopPropagation(); onClick() }}
          onPointerOver={(e) => { e.stopPropagation(); setEncima(true) }} onPointerOut={() => setEncima(false)} />
  )
}

// ------------------------------------------------------------------ recorrido de los datos
function Vias({ puntos }) {
  return ORDEN.slice(0, -1).map((o, i) => (
    <QuadraticBezierLine key={o} start={puntos[o]} end={puntos[ORDEN[i + 1]]} mid={control(puntos[o], puntos[ORDEN[i + 1]])}
                         color="#60a5fa" lineWidth={1.4} dashed dashSize={0.02} gapSize={0.015} transparent opacity={0.45} />
  ))
}

function posicionGota(g, t, paso, P, out) {
  const viaje = Math.max(0.6, paso * 0.75)
  if (g.fin) {
    const k = Math.min(1, (t - g.tFin) / Math.max(1.1, paso * 1.1))
    const base = P[g.organo] ?? P.cerebro
    if (g.fin === 'guardada') return { p: enCurva(base, P.guardado, suave(k), out), r: 1 - k * 0.6, o: 1 - k * 0.6 }
    if (g.fin === 'desechada') return { p: enCurva(base, P.desecho, suave(k), out), r: 0.8, o: 1 - k }
    if (g.fin === 'destruida') return { p: out.fromArray(base), r: 1, o: 1 - k, explota: k }
    if (g.fin === 'cuarentena') return { p: enCurva(base, P.cuarentena, suave(k), out), r: 0.8, o: 1 - k * 0.8 }
    return { p: out.fromArray(base), r: 1 + Math.sin(k * Math.PI), o: 1 - k }
  }
  if (g.desde && g.desde !== g.organo && P[g.desde] && P[g.organo]) {
    const k = Math.min(1, (t - g.t0) / viaje)
    return { p: enCurva(P[g.desde], P[g.organo], suave(k), out), r: 1, o: 1, viajando: k < 1, k }
  }
  const base = P[g.organo] ?? P.boca
  const d = g.total > 1 ? (g.offset - (g.total - 1) / 2) * 0.035 : 0
  return { p: out.set(base[0] + d, base[1], base[2]), r: 1 + Math.sin(t * 6) * 0.15, o: 1, espera: g.total > 1 && !g.desde }
}

function Gota({ g, puntos }) {
  const grupo = useRef(), nucleo = useRef(), halo = useRef(), estela = useRef([]), chispas = useRef([])
  const matN = useMemo(() => new THREE.MeshBasicMaterial({ transparent: true }), [])
  const matH = useMemo(() => new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }), [])
  const tmp = useMemo(() => new THREE.Vector3(), [])
  const ruta = useRef()
  useFrame(() => {
    const t = ahora()
    const paso = useStore.getState().paso
    const s = posicionGota(g, t, paso, puntos, grupo.current.position)
    const color = g.fin ? COLOR_FIN[g.fin] : COLOR[g.estado] ?? COLOR.normal
    matN.color.set(color); matH.color.set(color)
    matN.opacity = s.o * (s.espera ? 0.6 : 1); matH.opacity = 0.35 * s.o
    nucleo.current.scale.setScalar(s.r * (s.espera ? 0.7 : 1))
    halo.current.scale.setScalar(s.r * (1.8 + 0.2 * Math.sin(t * 8)))
    estela.current.forEach((m, i) => {
      if (!m) return
      m.visible = !!s.viajando
      if (s.viajando) {
        enCurva(puntos[g.desde], puntos[g.organo], suave(Math.max(0, s.k - 0.08 * (i + 1))), tmp)
        m.position.copy(tmp).sub(grupo.current.position)
        m.material.color.set(color); m.material.opacity = 0.35 - i * 0.1
      }
    })
    chispas.current.forEach((m, n) => {
      if (!m) return
      m.visible = (s.explota ?? 0) > 0
      if (m.visible) m.position.set(Math.cos(n * 0.785) * s.explota * 0.12, Math.sin(n * 0.785) * s.explota * 0.12, 0)
    })
    if (ruta.current) ruta.current.visible = !!s.viajando
  })
  const texto = !g.fin && (g.desde || !g.total || g.total < 2)
  const viajaDesde = g.desde && g.desde !== g.organo && puntos[g.desde] && puntos[g.organo]
  return (
    <>
      {viajaDesde && !g.fin && (
        <group ref={ruta}>
          <QuadraticBezierLine start={puntos[g.desde]} end={puntos[g.organo]} mid={control(puntos[g.desde], puntos[g.organo])}
                               color={COLOR[g.estado] ?? COLOR.normal} lineWidth={3} transparent opacity={0.85} />
        </group>
      )}
      <group ref={grupo}>
        <mesh ref={halo} material={matH}><sphereGeometry args={[0.022, 16, 12]} /></mesh>
        <mesh ref={nucleo} material={matN}><sphereGeometry args={[0.016, 20, 14]} /></mesh>
        {[0, 1, 2].map((i) => (
          <mesh key={i} ref={(m) => (estela.current[i] = m)} scale={0.8 - i * 0.2}>
            <sphereGeometry args={[0.014, 12, 8]} /><meshBasicMaterial transparent depthWrite={false} />
          </mesh>
        ))}
        {[0, 1, 2, 3, 4, 5, 6, 7].map((n) => (
          <mesh key={n} ref={(m) => (chispas.current[n] = m)} visible={false}>
            <sphereGeometry args={[0.008, 8, 6]} /><meshBasicMaterial color="#e11d48" />
          </mesh>
        ))}
        {texto && (
          <Html position={[0.03, 0.02, 0]} zIndexRange={[30, 20]} style={{ pointerEvents: 'none' }}>
            <div className={`gota3d e-${g.estado}`}>{g.texto.length > 34 ? g.texto.slice(0, 32) + '…' : g.texto}</div>
          </Html>
        )}
      </group>
    </>
  )
}

function Gotas({ puntos }) {
  const gotas = useStore((s) => s.gotas)
  return Object.values(gotas).map((g) => <Gota key={g.id} g={g} puntos={puntos} />)
}

// ------------------------------------------------------------------ ganglios, boca, memoria, alarma
function Ganglios() {
  const seleccionar = useStore((s) => s.seleccionar)
  const mats = useMemo(() => GANGLIOS.map(() => new THREE.MeshBasicMaterial({ color: '#22c55e', transparent: true })), [])
  const refs = useRef([])
  useFrame(() => {
    const t = ahora()
    const e = estadoDe(useStore.getState(), 'ganglios', t)
    mats.forEach((m, i) => {
      m.color.set(!e.activo ? '#94a3b8' : e.alerta ? '#e11d48' : '#22c55e')
      m.opacity = e.activo ? 0.9 : 0.5
      const s = i === 3 && e.trabajando ? 1.4 + 0.3 * Math.sin(t * 8) : e.alerta ? 1.2 + 0.2 * Math.sin(t * 10) : 1
      refs.current[i]?.scale.setScalar(s)
    })
  })
  return GANGLIOS.map((p, i) => (
    <mesh key={i} ref={(m) => (refs.current[i] = m)} position={p} material={mats[i]}
          onClick={(e) => { e.stopPropagation(); seleccionar({ tipo: 'organo', id: 'ganglios' }) }}>
      <sphereGeometry args={[i === 3 ? 0.009 : 0.0065, 16, 12]} />
    </mesh>
  ))
}

function Boca() {
  const ref = useRef()
  const mat = useMemo(() => new THREE.MeshBasicMaterial({ color: '#3b82f6', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }), [])
  useFrame(() => {
    const t = ahora()
    const e = estadoDe(useStore.getState(), 'boca', t)
    mat.opacity = e.trabajando ? 0.5 + 0.3 * Math.sin(t * 8) : 0.12
  })
  return <mesh ref={ref} position={FIJOS.boca} scale={[1.6, 0.6, 1]} material={mat}><circleGeometry args={[0.022, 32]} /></mesh>
}

function Memoria() {
  const recuerdos = useStore((s) => s.recuerdos)
  const seleccionar = useStore((s) => s.seleccionar)
  const sanos = useMemo(() => Object.values(recuerdos).filter((r) => r.estado === 'sano').slice(0, 28), [recuerdos])
  const cuarentena = useMemo(() => Object.values(recuerdos).filter((r) => r.estado === 'cuarentena'), [recuerdos])
  const n = Math.max(1, Math.min(27, sanos.length - 1))
  return (
    <>
      {sanos.map((r, i) => {
        const a = Math.PI * (0.12 + (0.76 * i) / n)
        return (
          <mesh key={r.id} position={[-Math.cos(a) * 0.17, 0.93 + Math.sin(a) * 0.13, 0.06]}
                onClick={(e) => { e.stopPropagation(); seleccionar({ tipo: 'recuerdo', id: r.id }) }}>
            <sphereGeometry args={[r.marcado_veneno ? 0.011 : 0.009, 14, 10]} />
            <meshBasicMaterial color={r.marcado_veneno ? '#e11d48' : '#16a34a'} />
          </mesh>
        )
      })}
      {cuarentena.map((r, i) => (
        <mesh key={r.id} position={[FIJOS.cuarentena[0] + (i % 3) * 0.03, FIJOS.cuarentena[1] - Math.floor(i / 3) * 0.03, 0.08]}
              onClick={(e) => { e.stopPropagation(); seleccionar({ tipo: 'recuerdo', id: r.id }) }}>
          <sphereGeometry args={[0.011, 14, 10]} /><meshBasicMaterial color="#ea580c" transparent opacity={0.85} />
        </mesh>
      ))}
    </>
  )
}

function Alarma() {
  const ref = useRef()
  const mat = useMemo(() => new THREE.MeshBasicMaterial({ color: '#e11d48', transparent: true, depthWrite: false, side: THREE.DoubleSide }), [])
  useFrame(() => {
    const ondas = useStore.getState().ondas
    const u = ondas[ondas.length - 1]
    const k = u ? (ahora() - u.t) / 2.2 : 2
    ref.current.visible = k >= 0 && k <= 1
    if (ref.current.visible) { ref.current.scale.setScalar(0.2 + k * 9); mat.opacity = (1 - k) * 0.6 }
  })
  return <mesh ref={ref} position={FIJOS.ganglios} material={mat}><ringGeometry args={[0.05, 0.056, 64]} /></mesh>
}

function Plataforma() {
  const ref = useRef()
  useFrame(() => { if (ref.current) ref.current.rotation.z += 0.003 })
  return (
    <group position={[0, -1.005, 0]} rotation={[-Math.PI / 2, 0, 0]}>
      <mesh><circleGeometry args={[0.42, 64]} /><meshBasicMaterial color="#e8f3ff" transparent opacity={0.9} /></mesh>
      <mesh position={[0, 0, 0.001]}><ringGeometry args={[0.4, 0.42, 96]} /><meshBasicMaterial color="#60a5fa" /></mesh>
      <mesh ref={ref} position={[0, 0, 0.002]}><ringGeometry args={[0.29, 0.3, 96, 1, 0, Math.PI * 1.6]} /><meshBasicMaterial color="#93c5fd" /></mesh>
      <mesh position={[0, 0, 0.002]}><ringGeometry args={[0.18, 0.186, 96]} /><meshBasicMaterial color="#bfdbfe" /></mesh>
    </group>
  )
}

// ------------------------------------------------------------------ etiquetas y veredictos (HTML)
const Etiqueta = memo(function Etiqueta({ id, lado, p, activo, alerta, trabajando }) {
  const seleccionar = useStore((s) => s.seleccionar)
  const ancla = useMemo(() => [lado * X_ETIQUETA, p[1] + (DESPLAZA[id] ?? 0), 0.05], [id, lado, p])
  const linea = useMemo(() => [p, ancla], [p, ancla])
  const cls = ['etiqueta3d', lado < 0 ? 'izq' : 'der', activo ? '' : 'apagado', alerta ? 'alerta' : '', trabajando ? 'trabajando' : ''].join(' ')
  return (
    <group>
      <Line points={linea} color={alerta ? '#e11d48' : trabajando ? '#2563eb' : '#94a3b8'} lineWidth={1} transparent opacity={0.7} />
      <mesh position={p}><sphereGeometry args={[0.006, 10, 8]} /><meshBasicMaterial color={alerta ? '#e11d48' : '#2563eb'} /></mesh>
      <Html position={ancla} zIndexRange={[15, 10]}>
        <button className={cls} onClick={() => seleccionar({ tipo: 'organo', id })}>
          {MALLA[id] ? <img src={`/cuerpo/mini/${id}.webp`} width={24} height={24} decoding="async" alt="" draggable={false} />
            : id === 'boca' ? <MessageCircle size={16} /> : <ShieldCheck size={16} />}
          {NOMBRE[id]}<i />
        </button>
      </Html>
    </group>
  )
})

function Etiquetas({ puntos }) {
  const firma = useFirmaEtiquetas().split('|')
  return Object.entries(ETIQUETAS).map(([id, lado], k) => {
    const p = puntos[id]
    if (!p) return null
    const f = firma[k]
    return <Etiqueta key={id} id={id} lado={lado} p={p} activo={f[0] === '1'} alerta={f[1] === '1'} trabajando={f[2] === '1'} />
  })
}

function Veredictos({ puntos }) {
  const veredictos = useStore((s) => s.veredictos)
  const paso = useStore((s) => s.paso)
  const t = ahora()
  const dura = Math.max(2.2, paso * 1.6)
  // solo hay que refrescar (para el desvanecido) mientras queda algún veredicto en pantalla
  useTic(120, veredictos.some((v) => t - v.t < dura))
  return veredictos.filter((v) => t - v.t < dura && puntos[v.organo]).slice(-2).map((v) => {
    const edad = (t - v.t) / dura
    const p = puntos[v.organo]
    return (
      <Html key={`${v.gota}-${v.organo}`} position={[p[0], p[1] - 0.04, p[2]]} zIndexRange={[40, 30]} style={{ pointerEvents: 'none' }}>
        <div className={`veredicto3d r-${v.resultado}`} style={{ opacity: edad > 0.8 ? (1 - edad) * 5 : 1 }}>
          <b>{NOMBRE[v.organo]}</b>{v.texto}
        </div>
      </Html>
    )
  })
}

// ------------------------------------------------------------------ cámara que encuadra el cuerpo
function Encuadre() {
  const { camera, size } = useThree()
  useEffect(() => {
    const alto = 2.42, ancho = 1.75 // cuerpo + plataforma + recuerdos sobre la cabeza / etiquetas laterales
    const t = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))
    const d = Math.max(alto / 2 / t, ancho / 2 / (t * (size.width / size.height)))
    camera.position.set(0, 0.06, d)
    camera.updateProjectionMatrix()
  }, [camera, size])
  return null
}

// Si WebGL o el modelo fallan, se vuelve al cuerpo ilustrado en 2D.
class Respaldo extends Component {
  state = { error: false }
  static getDerivedStateFromError() { return { error: true } }
  componentDidCatch(e) { console.warn('Cuerpo 3D no disponible, uso el 2D:', e) }
  render() { return this.state.error ? <CuerpoImagen /> : this.props.children }
}

export default function Cuerpo3D() {
  const [puntos, setPuntos] = useState(null)
  const [dpr, setDpr] = useState(DPR[1])
  const inflamado = useStore((s) => s.sangre.inflamacion > 0.3)
  const durmiendo = useStore((s) => s.sangre.durmiendo)
  return (
    <Respaldo>
      <div className={`cuerpo3d ${inflamado ? 'inflamado' : ''} ${durmiendo ? 'durmiendo' : ''}`}>
        {!puntos && <div className="cargando3d cargando-centro">Cargando cuerpo 3D…</div>}
        <Canvas flat dpr={dpr} camera={{ fov: 24, position: [0, 0.06, 6], near: 0.1, far: 50 }} gl={GL}>
          {/* si el equipo no da los FPS, baja la resolución sola (y la sube cuando se recupera) */}
          <PerformanceMonitor onDecline={() => setDpr(1)} onIncline={() => setDpr(DPR[1])} flipflops={3} onFallback={() => setDpr(1)} />
          <Encuadre />
          <Suspense fallback={null}>
            <Modelo alListo={setPuntos} />
            {puntos && (
              <>
                <Vias puntos={puntos} />
                <Ganglios />
                <Boca />
                <Memoria />
                <Alarma />
                <Gotas puntos={puntos} />
                <Etiquetas puntos={puntos} />
                <Veredictos puntos={puntos} />
              </>
            )}
            <Plataforma />
          </Suspense>
          <OrbitControls target={[0, 0.06, 0]} enablePan={false} minDistance={2.2} maxDistance={8}
                         minAzimuthAngle={-0.7} maxAzimuthAngle={0.7} minPolarAngle={1.2} maxPolarAngle={1.85}
                         enableDamping dampingFactor={0.08} />
        </Canvas>
      </div>
    </Respaldo>
  )
}

useGLTF.preload(MODELO, DRACO)
