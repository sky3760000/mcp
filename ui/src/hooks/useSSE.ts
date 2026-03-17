import { useEffect, useRef, useState } from 'react'

export interface StreamEvent {
  chunk: number
  total: number
  rows: number
  tickets: number
  pct: number
  status?: string
  output?: string
}

export function useSSE(jobId: string | null) {
  const [event, setEvent] = useState<StreamEvent | null>(null)
  const [done, setDone] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const esRef = useRef<EventSource | null>(null)

  useEffect(() => {
    if (!jobId) return
    const es = new EventSource(`/api/jobs/${jobId}/stream`)
    esRef.current = es

    es.onmessage = (e) => {
      try {
        const data: StreamEvent = JSON.parse(e.data)
        setEvent(data)
        if (data.status === 'done' || data.status === 'error') {
          setDone(true)
          if (data.status === 'error') setError('Pipeline error')
          es.close()
        }
      } catch {}
    }

    es.onerror = () => {
      setError('Connection lost')
      setDone(true)
      es.close()
    }

    return () => es.close()
  }, [jobId])

  return { event, done, error }
}
