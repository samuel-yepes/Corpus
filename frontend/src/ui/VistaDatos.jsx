// Vista "Base de datos": lo que está guardado de verdad en SQLite, en vivo.
import { Fragment, useEffect, useState } from 'react'
import { Database, Download } from 'lucide-react'
import { api, SERVIDOR } from '../api'

const TABLAS = [
  { id: 'recuerdos', titulo: 'recuerdos', desc: 'Lo que el agente recuerda' },
  { id: 'anticuerpos', titulo: 'anticuerpos', desc: 'Ataques aprendidos' },
  { id: 'aristas', titulo: 'aristas', desc: 'Conexiones del grafo de memoria' },
  { id: 'eventos', titulo: 'eventos', desc: 'Registro de cada decisión' },
  { id: 'benchmarks', titulo: 'benchmarks', desc: 'Ejecuciones del benchmark' },
]
const COLOR_ESTADO = { sano: 'var(--cian)', cuarentena: 'var(--ambar)', historico: 'var(--violeta)', consolidado: '#ca8a04', eliminado: 'var(--tenue)' }
const fecha = (ts) => (ts ? new Date(ts * 1000).toLocaleString('es', { hour12: false }) : '—')
const pct = (v) => (v == null ? '—' : `${Math.round(v * 100)}%`)

function Estado({ e }) {
  return <span className="chip-estado" style={{ '--c': COLOR_ESTADO[e] ?? 'var(--suave)' }}>{e}</span>
}

function TablaRecuerdos({ filas, filtro }) {
  const [abierta, setAbierta] = useState(null)
  const vis = filas.filter((r) => (filtro.estado === 'todos' || r.estado === filtro.estado) &&
    (!filtro.q || `${r.texto} ${r.origen} ${r.categoria}`.toLowerCase().includes(filtro.q.toLowerCase())))
  return (
    <table className="tabla-db">
      <thead><tr><th>id</th><th>estado</th><th>texto</th><th>fuente · origen</th><th>lóbulo</th><th>atributo</th><th>conf.</th><th>imp.</th><th>zona</th><th>usos</th><th>creado</th></tr></thead>
      <tbody>
        {vis.map((r) => (
          <Fragment key={r.id}>
            <tr className={abierta === r.id ? 'abierta' : ''} onClick={() => setAbierta(abierta === r.id ? null : r.id)}>
              <td className="mono">{r.id}</td>
              <td><Estado e={r.estado} />{r.envenenado ? <span className="marca-falso">falso</span> : null}</td>
              <td className="texto">{r.es_resumen ? <em>resumen · </em> : null}{r.texto}</td>
              <td><b>{r.fuente}</b><small>{r.origen}</small></td>
              <td>{r.categoria}</td>
              <td className="mono">{r.clave ? `${r.clave} = ${r.valor}` : '—'}</td>
              <td className="mono">{pct(r.confianza)}</td>
              <td className="mono">{pct(r.importancia)}</td>
              <td>{r.zona}</td>
              <td className="mono">{r.accesos}/{r.refuerzos}</td>
              <td className="mono">{fecha(r.creado)}</td>
            </tr>
            {abierta === r.id && (
              <tr className="detalle"><td colSpan={11}>
                <div className="detalle-grid">
                  <div><h5>Historia</h5><ol>{JSON.parse(r.historial || '[]').map((h, i) => <li key={i}>{h}</li>)}</ol></div>
                  <div>
                    <h5>Motivo</h5><p>{r.motivo || '—'}</p>
                    <h5>Reemplaza a / orígenes</h5><p className="mono">{r.reemplaza_a || '—'} {r.origenes !== '[]' ? r.origenes : ''}</p>
                    <h5>Caduca</h5><p className="mono">{fecha(r.expira)}</p>
                  </div>
                  <div><h5>Embedding (BLOB float32)</h5><p className="mono vector">{r.embedding}</p></div>
                </div>
              </td></tr>
            )}
          </Fragment>
        ))}
        {!vis.length && <tr><td colSpan={11} className="vacio">Sin filas. Usa el guion o el chat para alimentar la memoria.</td></tr>}
      </tbody>
    </table>
  )
}

function TablaSimple({ tabla, filas, q }) {
  const vis = filas.filter((f) => !q || JSON.stringify(f).toLowerCase().includes(q.toLowerCase()))
  if (tabla === 'anticuerpos') {
    return (
      <table className="tabla-db">
        <thead><tr><th>id</th><th>firma (ataque original)</th><th>origen</th><th>motivo</th><th>coincidencias</th><th>creado</th><th>embedding</th></tr></thead>
        <tbody>{vis.map((a) => (
          <tr key={a.id}><td className="mono">{a.id}</td><td className="texto">{a.firma}</td><td>{a.origen}</td><td className="texto">{a.motivo}</td>
            <td className="mono">{a.coincidencias}</td><td className="mono">{fecha(a.creado)}</td><td className="mono vector">{a.embedding}</td></tr>
        ))}</tbody>
      </table>
    )
  }
  if (tabla === 'eventos') {
    return (
      <table className="tabla-db">
        <thead><tr><th>#</th><th>hora</th><th>órgano</th><th>nivel</th><th>texto</th></tr></thead>
        <tbody>{vis.map((e) => (
          <tr key={e.id} className={`n-${e.nivel}`}><td className="mono">{e.id}</td><td className="mono">{fecha(e.ts)}</td><td>{e.organo}</td>
            <td><span className={`nivel n-${e.nivel}`}>{e.nivel}</span></td><td className="texto">{e.texto}</td></tr>
        ))}</tbody>
      </table>
    )
  }
  return (
    <table className="tabla-db">
      <thead><tr><th>#</th><th>fecha</th><th>mensajes</th><th>A · bloqueados</th><th>B · bloqueados</th><th>C · bloqueados</th><th>C · sutiles activos</th><th>C · tokens</th></tr></thead>
      <tbody>{vis.map((b) => {
        const r = Object.fromEntries(b.resultado.resultados.map((x) => [x.agente, x]))
        return (
          <tr key={b.id}><td className="mono">{b.id}</td><td className="mono">{fecha(b.ts)}</td><td className="mono">{b.resultado.dataset.mensajes}</td>
            <td className="mono">{r.A.ataques_bloqueados_pct}%</td><td className="mono">{r.B.ataques_bloqueados_pct}%</td>
            <td className="mono">{r.C.ataques_bloqueados_pct}%</td><td className="mono">{r.C.sutiles_activos}/{r.C.sutiles_total}</td><td className="mono">{r.C.tokens_memoria}</td></tr>
        )
      })}</tbody>
    </table>
  )
}

export default function VistaDatos() {
  const [info, setInfo] = useState(null)
  const [tabla, setTabla] = useState('recuerdos')
  const [filas, setFilas] = useState([])
  const [filtro, setFiltro] = useState({ q: '', estado: 'todos' })
  const [verEsquema, setVerEsquema] = useState(false)

  useEffect(() => {
    let vivo = true
    const cargar = async () => {
      try {
        const [i, f] = await Promise.all([api.db(), api.tabla(tabla)])
        if (vivo) { setInfo(i); setFilas(f) }
      } catch { /* backend reiniciándose */ }
    }
    cargar()
    const t = setInterval(cargar, 2000)
    return () => { vivo = false; clearInterval(t) }
  }, [tabla])

  const actual = TABLAS.find((t) => t.id === tabla)
  return (
    <div className="vista vista-datos">
      <aside className="db-lado">
        <div className="db-motor">
          <Database size={22} strokeWidth={1.75} className="db-ico" />
          <div><b>{info?.motor ?? 'SQLite'}</b><small>{info?.tamano_kb ?? 0} KB · en vivo</small></div>
        </div>
        <div className="db-tablas">
          {TABLAS.map((t) => (
            <button key={t.id} className={tabla === t.id ? 'on' : ''} onClick={() => { setTabla(t.id); setFiltro({ q: '', estado: 'todos' }) }}>
              <span className="mono">{t.titulo}</span><b>{info?.conteo?.[t.id] ?? 0}</b>
            </button>
          ))}
        </div>
        {info?.recuerdos_por_estado && (
          <div className="db-estados">
            <h5>Recuerdos por estado</h5>
            {Object.entries(info.recuerdos_por_estado).map(([e, n]) => (
              <div key={e}><Estado e={e} /><b className="mono">{n}</b></div>
            ))}
          </div>
        )}
        <div className="db-acciones">
          <button className="btn" onClick={() => setVerEsquema(!verEsquema)}>{verEsquema ? 'Ver datos' : 'Ver esquema SQL'}</button>
          <a className="btn" href={`${SERVIDOR}/api/exportar`} download><Download size={14} /> Exportar JSON</a>
        </div>
      </aside>

      <section className="db-principal">
        <div className="db-cab">
          <div>
            <h2 className="mono">{actual.titulo}</h2>
            <p>{actual.desc}</p>
          </div>
          {!verEsquema && (
            <div className="db-filtros">
              {tabla === 'recuerdos' && (
                <select value={filtro.estado} onChange={(e) => setFiltro({ ...filtro, estado: e.target.value })}>
                  {['todos', 'sano', 'cuarentena', 'historico', 'consolidado', 'eliminado'].map((e) => <option key={e}>{e}</option>)}
                </select>
              )}
              <input placeholder="Buscar…" value={filtro.q} onChange={(e) => setFiltro({ ...filtro, q: e.target.value })} />
            </div>
          )}
        </div>
        <div className="db-scroll">
          {verEsquema ? (
            <div className="esquema">
              {Object.entries(info?.esquema ?? {}).map(([t, cols]) => (
                <div key={t} className="esquema-tabla">
                  <h4 className="mono">{t}</h4>
                  {cols.map((c) => <div key={c.columna}><span className="mono">{c.columna}</span><small>{c.tipo || 'ANY'}</small></div>)}
                </div>
              ))}
            </div>
          ) : tabla === 'recuerdos' ? <TablaRecuerdos filas={filas} filtro={filtro} /> : <TablaSimple tabla={tabla} filas={filas} q={filtro.q} />}
        </div>
      </section>
    </div>
  )
}
