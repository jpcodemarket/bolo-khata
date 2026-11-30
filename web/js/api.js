// Small fetch helpers. Every call returns parsed JSON or throws an Error with
// .offline = true when the network (not the server) failed. API calls carry the
// page language, so names, dates and messages come back in that language.
import { lang } from './i18n.js';

export async function api(path, { method = 'GET', body, raw = false } = {}) {
  let res;
  if (path.startsWith('/api/') && !/[?&]lang=/.test(path)) path += (path.includes('?') ? '&' : '?') + 'lang=' + lang;
  try {
    res = await fetch(path, {
      method,
      headers: body && !(body instanceof FormData) ? { 'Content-Type': 'application/json' } : undefined,
      body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
    });
  } catch (err) {
    const e = new Error('offline');
    e.offline = true;
    throw e;
  }
  if (res.status === 401 && !path.startsWith('/api/auth/')) {
    window.dispatchEvent(new Event('khata-logout'));     // the login ended (logged out elsewhere, expired)
  }
  if (!res.ok) {
    const e = new Error((await res.text()) || res.statusText);
    e.status = res.status;
    throw e;
  }
  return raw ? res : res.json();
}

export const rupees = (x) => {
  const n = Math.round(Math.abs(x || 0));
  const s = n.toLocaleString('en-IN');
  return (x < 0 ? '-' : '') + s;
};

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

export const time = (iso) => {
  const d = new Date(iso);
  return d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: false });
};

export const day = (iso, l = lang) => {
  const d = new Date(iso);
  return d.toLocaleDateString(`${l}-IN`, { day: 'numeric', month: 'short' });
};
