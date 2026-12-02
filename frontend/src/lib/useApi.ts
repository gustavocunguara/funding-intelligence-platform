import { useCallback, useEffect, useState } from 'react'
import { api } from './api'

interface Result<T> {
  path: string
  key: unknown
  tick: number
  data: T | null
  error: string | null
}

/** Fetch `path` on mount and whenever `path` or `key` changes. */
export function useApi<T>(path: string | null, key: unknown = null) {
  const [tick, setTick] = useState(0)
  const [result, setResult] = useState<Result<T> | null>(null)

  useEffect(() => {
    if (path === null) return
    let alive = true
    api<T>(path)
      .then((data) => {
        if (alive) setResult({ path, key, tick, data, error: null })
      })
      .catch((e: Error) => {
        if (alive)
          setResult((prev) => ({
            path,
            key,
            tick,
            data: prev?.data ?? null,
            error: e.message,
          }))
      })
    return () => {
      alive = false
    }
  }, [path, key, tick])

  const fresh =
    result !== null &&
    result.path === path &&
    Object.is(result.key, key) &&
    result.tick === tick
  const loading = path !== null && !fresh
  /** Replace the loaded data locally (e.g. after a successful save). */
  const setData = useCallback((data: T) => {
    setResult((r) => (r === null ? r : { ...r, data, error: null }))
  }, [])

  const reload = useCallback(() => setTick((t) => t + 1), [])
  return {
    data: result?.data ?? null,
    error: result?.error ?? null,
    loading,
    reload,
    setData,
  }
}
