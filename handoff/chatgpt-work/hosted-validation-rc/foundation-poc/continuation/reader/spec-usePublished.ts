import { useEffect, useState } from 'react'

// Fetch one published JSON file. Fails closed: data only when the response is JSON and passes `accept`;
// otherwise [null, true] so callers can show their own unavailable message.
export function usePublished<T>(file: string, accept: (value: T) => boolean = () => true): [T | null, boolean] {
  const [state, setState] = useState<[T | null, boolean]>([null, false])
  useEffect(() => {
    let active = true
    fetch(import.meta.env.BASE_URL + file, { cache: 'no-store' })
      .then(r => { if (!r.ok || !r.headers.get('content-type')?.includes('json')) throw Error(file); return r.json() })
      .then((value: T) => { if (active) setState(accept(value) ? [value, false] : [null, true]) })
      .catch(() => { if (active) setState([null, true]) })
    return () => { active = false }
  }, [file])
  return state
}

