// An export the server refuses tells the reader why, in the page's language: download() reads the JSON detail the
// server wrote (a demo refusal past its spread limit, a 429), as send() does, and falls back to the status text only
// when the answer holds none. Over HTTP/2 the status text is empty, so the detail is all the reader would see.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, download } from '@/api'

const refusal = (status: number, body: string, statusText = '') =>
  vi.fn(async () => new Response(body, { status, statusText, headers: { 'Content-Type': 'application/json' } }))

afterEach(() => vi.unstubAllGlobals())

describe('download()', () => {
  it('throws the server\'s translated detail on a refusal', async () => {
    const detail = 'Este cálculo tiene más de 2,000 tendidos'
    vi.stubGlobal('fetch', refusal(422, JSON.stringify({ detail })))
    await expect(download(1, 'pdf', 'es')).rejects.toEqual(new ApiError(422, detail))
    vi.stubGlobal('fetch', refusal(429, JSON.stringify({ detail: 'Demasiadas solicitudes' }), 'Too Many Requests'))
    await expect(download(1, 'xlsx', 'es')).rejects.toMatchObject({ status: 429, message: 'Demasiadas solicitudes' })
  })

  it('falls back to the status text when the answer holds no detail', async () => {
    vi.stubGlobal('fetch', refusal(502, '<html>Bad gateway</html>', 'Bad Gateway'))
    await expect(download(1, 'csv')).rejects.toMatchObject({ status: 502, message: 'Bad Gateway' })
  })
})
