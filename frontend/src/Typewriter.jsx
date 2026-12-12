import { useEffect, useState } from 'react'

export default function Typewriter({ text }) {
  const [n, setN] = useState(0)

  useEffect(() => {
    setN(0)
    if (!text) return
    const id = setInterval(() => {
      setN((v) => {
        if (v >= text.length) {
          clearInterval(id)
          return v
        }
        return v + 5
      })
    }, 16)
    return () => clearInterval(id)
  }, [text])

  return (
    <div className="review">
      {(text || '').slice(0, n)}
      <span className="caret" />
    </div>
  )
}
