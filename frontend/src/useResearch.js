import { useCallback, useRef, useState } from 'react'
import { AGENTS, API } from './constants'
import { runMock } from './mock'

const initial = {
  status: 'idle', // idle | running | done | error
  runId: 0,
  topic: '',
  active: null,
  done: [],
  log: [],
  result: null,
  error: null,
}

export function useResearch() {
  const [state, setState] = useState(initial)
  const stop = useRef(null)

  const handle = useCallback((ev) => {
    setState((s) => {
      if (ev.type === 'progress') {
        const agent = ev.agent || s.active
        const log = [...s.log, { agent, label: ev.label, t: Date.now() }]
        if (!ev.agent) return { ...s, log }
        const done =
          s.active && s.active !== ev.agent && !s.done.includes(s.active)
            ? [...s.done, s.active]
            : s.done
        return { ...s, log, active: ev.agent, done }
      }
      if (ev.type === 'result') {
        return { ...s, status: 'done', active: null, done: AGENTS.map((a) => a.id), result: ev }
      }
      if (ev.type === 'error') {
        return { ...s, status: 'error', active: null, error: ev.message }
      }
      return s
    })
  }, [])

  const start = useCallback(
    (topic, demo, code = '') => {
      stop.current?.()
      setState({ ...initial, status: 'running', topic, runId: Date.now() })

      if (demo) {
        stop.current = runMock(handle)
        return
      }

      const es = new EventSource(`${API}/research?topic=${encodeURIComponent(topic)}&code=${encodeURIComponent(code)}`)
      es.onmessage = (m) => {
        const ev = JSON.parse(m.data)
        handle(ev)
        // Close on the final event, or EventSource would reconnect and rerun the pipeline.
        if (ev.type !== 'progress') es.close()
      }
      es.onerror = () => {
        es.close()
        setState((s) =>
          s.status === 'running'
            ? { ...s, status: 'error', error: 'Lost connection. Is uvicorn running on port 8000?' }
            : s,
        )
      }
      stop.current = () => es.close()
    },
    [handle],
  )

  return { state, start }
}
