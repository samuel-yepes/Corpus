// Lo que recuerda el agente: ahora, en otro momento y cómo se conecta.
import { useState } from 'react'
import { useStore } from '../store'
import { ESTADOS, deQuien } from '../textos'
import { colorRecuerdo } from '../three/Neuronas'
import GrafoMemoria from './GrafoMemoria'
import ViajeTiempo from './ViajeTiempo'

export function ListaRecuerdos({ lista, nota }) {
  const seleccionar = useStore((s) => s.seleccionar)
  const sel = useStore((s) => s.seleccion?.id)
  return (
    <ul className="rec-lista">
      {lista.map((r) => (
        <li key={r.id}><button className={sel === r.id ? 'on' : ''} onClick={() => seleccionar({ tipo: 'recuerdo', id: r.id })}>
          <i style={{ background: colorRecuerdo(r) }} /><span>{r.texto}</span>
          <small>{deQuien(r.origen, r.fuente)}</small>{nota?.(r)}
        </button></li>
      ))}
    </ul>
  )
}

function Ahora({ ir }) {
  const recuerdos = useStore((s) => s.recuerdos)
  const [filtro, setFiltro] = useState('sano')
  const todos = Object.values(recuerdos).sort((a, b) => b.creado - a.creado)
  const de = (e) => todos.filter((r) => r.estado === e)
  if (!todos.length) {
    return <div className="vacio"><h3>Todavía no recuerda nada</h3><p>Sigue la historia o cuéntale algo en el chat y aparecerá aquí.</p>
      <button className="bt bt-azul" onClick={() => ir(null)}>Volver a la historia</button></div>
  }
  const lista = de(filtro)
  return (
    <>
      <div className="filtros">
        {['sano', 'cuarentena', 'historico'].map((e) => (
          <button key={e} aria-pressed={filtro === e} className={`f-${e} ${filtro === e ? 'on' : ''}`} onClick={() => setFiltro(e)}><b>{de(e).length}</b>{ESTADOS[e].t}</button>
        ))}
      </div>
      <p className="explica">{ESTADOS[filtro].que}</p>
      {lista.length ? <ListaRecuerdos lista={lista} /> : <p className="explica">No hay ninguno.</p>}
    </>
  )
}

const TABS = [['ahora', 'Ahora'], ['antes', 'En otro momento'], ['red', 'Cómo se conecta']]
export default function Memoria({ ir }) {
  const [tab, setTab] = useState('ahora')
  return (
    <div className="hoja">
      <div className="pestanas-m" role="tablist">
        {TABS.map(([id, t]) => <button key={id} role="tab" aria-selected={tab === id} className={tab === id ? 'on' : ''} onClick={() => setTab(id)}>{t}</button>)}
      </div>
      <div className="caja" role="tabpanel">
        {tab === 'ahora' && <Ahora ir={ir} />}
        {tab === 'antes' && <ViajeTiempo />}
        {tab === 'red' && <><p className="explica">Cada punto es un recuerdo y cada línea, algo que tienen en común. Al preguntar, se iluminan los que ayudan a responder.</p><GrafoMemoria /></>}
      </div>
    </div>
  )
}
