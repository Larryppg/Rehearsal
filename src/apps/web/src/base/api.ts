export class ApiError extends Error {
  constructor(public readonly code: string, message: string) {
    super(message);
  }
}

export async function api<T>(
  path: string,
  token?: string,
  body?: unknown,
  method: 'GET' | 'POST' | 'PATCH' | 'DELETE' = body === undefined ? 'GET' : 'POST',
): Promise<T> {
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = 'Bearer ' + token;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  let response: Response;
  try {
    response = await fetch('/api/v1' + path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body),
      cache: 'no-store',
    });
  } catch {
    throw new ApiError('OFFLINE', '无法连接服务器，请检查网络。');
  }
  const value = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(value?.code ?? 'INTERNAL', value?.message ?? '请求失败，请重试。');
  return value as T;
}

export const uid = () => Array.from(crypto.getRandomValues(new Uint8Array(16)),
  value => value.toString(16).padStart(2, '0')).join('');

export function formatClock(ms: number) {
  const seconds = Math.max(0, Math.floor(ms / 1000));
  const mins = Math.floor(seconds / 60);
  const pad = (number: number) => String(number).padStart(2, '0');
  return mins < 60 ? pad(mins) + ':' + pad(seconds % 60) :
    pad(Math.floor(mins / 60)) + ':' + pad(mins % 60) + ':' + pad(seconds % 60);
}

export function message(error: unknown) {
  return error instanceof Error ? error.message : '请求失败，请重试。';
}
