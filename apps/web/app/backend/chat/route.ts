import { NextResponse } from 'next/server';
import { accessToken, apiFetch, refreshTokens, setTokens } from '../../../lib/session';

export async function GET() {
  const access = accessToken();
  if (!access) return NextResponse.json({detail: 'Sesión requerida'}, {status: 401});
  let response = await apiFetch('/api/chat', access);
  let tokens = null;
  if (response.status === 401) {
    tokens = await refreshTokens();
    if (tokens) response = await apiFetch('/api/chat', tokens.access_token);
  }
  const result = NextResponse.json(response.ok ? await response.json() : {detail: 'No se pudo actualizar el chat'}, {status: response.status});
  result.headers.set('Cache-Control', 'no-store');
  if (tokens) setTokens(result, tokens);
  return result;
}
