// Mientras la persona lee la intro, se adelanta en segundo plano la descarga de la demo y del modelo 3D,
// así al entrar ya está en caché y aparece sin esperas.
let hecho = false
export function precargarDemo() {
  if (hecho) return
  hecho = true
  const ir = () => { import('./ui/Demo'); import('./ui/Cuerpo3D') }
  if ('requestIdleCallback' in window) requestIdleCallback(ir, { timeout: 4000 })
  else setTimeout(ir, 2500)
}
