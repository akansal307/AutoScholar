import { useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import Scene from './Scene'
import Typewriter from './Typewriter'
import { AGENTS, DEFAULT_DEMO, EXAMPLES } from './constants'
import { useResearch } from './useResearch'
import './index.css'

const colorOf = (id) => AGENTS.find((a) => a.id === id)?.color || '#8b6cff'

function safeUrl(url) {
  try {
    const u = new URL(url)
    return u.protocol === 'http:' || u.protocol === 'https:' ? u.href : null
  } catch {
    return null
  }
}

function statusClass(status) {
  const s = String(status).toLowerCase()
  if (s === 'supported') return 'ok'
  if (s.includes('partial') || s.includes('unclear')) return 'mid'
  return 'bad'
}

export default function App() {
  const { state, start } = useResearch()
  const [topic, setTopic] = useState('')
  const [demo, setDemo] = useState(DEFAULT_DEMO)
  const [code, setCode] = useState('')
  const running = state.status === 'running'
  const idle = state.status === 'idle'

  const run = (text) => {
    const q = (text ?? topic).trim()
    if (!q || running) return
    setTopic(q)
    start(q, demo, code)
  }

  const result = state.result
  const critique = result?.critique || []
  const sources = result?.sources || []
  const ranking = result?.ranking || []
  const urlByTitle = Object.fromEntries(ranking.map((p) => [p.title, safeUrl(p.url)]))
  const verified = critique.filter((c) => String(c.status).toLowerCase() === 'supported').length

  return (
    <>
      <div className="stage">
        <Scene state={state} />
      </div>

      <div className="ui">
        <header className="top">
          <div className="brand">
            <span className="logo">A</span>
            <div>
              <b>AutoScholar</b>
              <small>Mission control</small>
            </div>
          </div>
          <div className="topright">
            {!demo && (
              <input
                className="code"
                type="text"
                autoComplete="off"
                name="access-code"
                style={{ WebkitTextSecurity: 'disc' }}
                placeholder="Access code"
                value={code}
                onChange={(e) => setCode(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur() }}
              />
            )}
            <label className="demo">
              <input type="checkbox" checked={demo} onChange={(e) => setDemo(e.target.checked)} />
              Demo mode
            </label>
          </div>
        </header>

        {!idle && (
        <aside className="panel left">
          <h3>Pipeline</h3>
          {AGENTS.map((a) => {
            const st = state.active === a.id ? 'running' : state.done.includes(a.id) ? 'done' : 'waiting'
            return (
              <div key={a.id} className={`row ${st}`} style={{ '--c': a.color }}>
                <span className="dot" />
                <div>
                  <b>{a.name}</b>
                  <small>{a.blurb}</small>
                </div>
              </div>
            )
          })}
          <h3>Live feed</h3>
          <div className="feed">
            {state.log.length === 0 && <small className="muted">Waiting for a topic…</small>}
            {state.log.slice(-7).map((l, i) => (
              <div key={l.t + '-' + i} className="line" style={{ '--c': colorOf(l.agent) }}>
                {l.label}
              </div>
            ))}
          </div>
        </aside>
        )}

        <AnimatePresence>
          {result && (
            <motion.aside
              className="panel right"
              initial={{ opacity: 0, x: 40 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 40 }}
            >
              <div className="stats">
                <div><b>{result.ranking?.length || 0}</b><small>papers</small></div>
                <div><b>{sources.length}</b><small>sources</small></div>
                <div>
                  <b>{critique.length ? Math.round((100 * verified) / critique.length) + '%' : '—'}</b>
                  <small>verified</small>
                </div>
              </div>
              {ranking.length > 0 && (
                <>
                  <h3>Recommended papers</h3>
                  {ranking.map((p, i) => {
                    const url = safeUrl(p.url)
                    return url ? (
                      <a key={i} className="paper-link" href={url} target="_blank" rel="noopener noreferrer">{p.title} ↗</a>
                    ) : (
                      <div key={i} className="src">{p.title}</div>
                    )
                  })}
                </>
              )}
              <h3>Literature review</h3>
              <Typewriter text={result.review} />
              {critique.length > 0 && (
                <>
                  <h3>Critic's verdict</h3>
                  {critique.map((c, i) => (
                    <div key={i} className="claim">
                      <span className={`badge ${statusClass(c.status)}`}>
                        {String(c.status).replace(/_/g, ' ')}
                      </span>
                      <p>{c.claim}</p>
                      <small>{c.reason}</small>
                    </div>
                  ))}
                </>
              )}
              {sources.length > 0 && (
                <>
                  <h3>Sources</h3>
                  {sources.map((s, i) => (
                    <div key={i} className="src">
                      <b>[{s.ref}]</b>{' '}
                      {urlByTitle[s.paper_title] ? (
                        <a className="inline-link" href={urlByTitle[s.paper_title]} target="_blank" rel="noopener noreferrer">{s.paper_title}</a>
                      ) : s.paper_title}
                      {s.page != null ? ` — p.${s.page}` : ''}
                    </div>
                  ))}
                </>
              )}
            </motion.aside>
          )}
        </AnimatePresence>

        <AnimatePresence>
          {idle && (
            <motion.div
              className="hero"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
            >
              <h1>
                What should we <em>research</em>?
              </h1>
              <p>Six agents. One question. Watch them work.</p>
            </motion.div>
          )}
        </AnimatePresence>

        {state.status === 'error' && <div className="toast">{state.error}</div>}

        <div className="bar-wrap">
          {idle && (
            <div className="chips">
              {EXAMPLES.map((e) => (
                <button key={e} onClick={() => run(e)}>{e}</button>
              ))}
            </div>
          )}
          <form
            className="bar"
            onSubmit={(e) => {
              e.preventDefault()
              run()
            }}
          >
            <input
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="Enter a research topic…"
              disabled={running}
            />
            <button type="submit" disabled={running}>
              {running ? 'Researching…' : 'Start research'}
            </button>
          </form>
          <small className="hint">Drag to rotate · scroll to zoom · click a star to open the paper</small>
        </div>
      </div>
    </>
  )
}
