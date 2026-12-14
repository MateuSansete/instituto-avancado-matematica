declare global {
  interface ImportMetaEnv {
    readonly VITE_API_BASE_URL?: string
  }

  interface ImportMeta {
    readonly env: ImportMetaEnv
  }
}

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1')
  .replace(/\/+$/, '')

type ApiRequestOptions = RequestInit & { token?: string }
export const AUTH_TOKEN_KEY = 'iam_access_token'

export class ApiError extends Error {
  constructor(message: string, public readonly status: number) {
    super(message)
    this.name = 'ApiError'
  }
}

function getErrorMessage(payload: unknown): string {
  if (typeof payload === 'object' && payload !== null && 'detail' in payload) {
    const detail = payload.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) return 'Verifique os dados informados e tente novamente.'
  }
  return 'Não foi possível concluir a solicitação. Tente novamente.'
}

export async function apiRequest<T>(
  path: string,
  { token, ...options }: ApiRequestOptions = {},
): Promise<T> {
  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')
  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  const storedToken = typeof window === 'undefined'
    ? null
    : window.sessionStorage.getItem(AUTH_TOKEN_KEY)
  const authToken = token || storedToken
  if (authToken) headers.set('Authorization', `Bearer ${authToken}`)

  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers })
  } catch {
    throw new ApiError('Não foi possível conectar à API. Verifique sua conexão e tente novamente.', 0)
  }

  if (!response.ok) {
    if (response.status === 401 && typeof window !== 'undefined') {
      window.sessionStorage.removeItem(AUTH_TOKEN_KEY)
      window.dispatchEvent(new Event('iam:auth-expired'))
    }
    let payload: unknown
    try {
      payload = await response.json()
    } catch {
      throw new ApiError('A API retornou uma resposta inválida. Tente novamente.', response.status)
    }
    throw new ApiError(getErrorMessage(payload), response.status)
  }

  return response.json() as Promise<T>
}
