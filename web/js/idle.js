// Signed out after 3 minutes without use. A shop phone lies on the counter; anyone could pick it up.
// The last use is kept on the phone, so a closed tab or a sleeping phone counts as quiet time too,
// and use in another tab counts as use. Opening the app again always starts logged out: the login
// belongs to this tab (sessionStorage), and only a refresh of the same tab keeps it.
const IDLE_MS = 3 * 60 * 1000;
const KEY = 'khata.lastUse';

export const touch = () => localStorage.setItem(KEY, Date.now());
export const entered = () => { sessionStorage.setItem('khata.in', '1'); touch(); };     // just logged in here
export const freshOpen = () => !sessionStorage.getItem('khata.in');
export const forget = () => { localStorage.removeItem(KEY); sessionStorage.removeItem('khata.in'); };
export function stale() {
  const at = Number(localStorage.getItem(KEY));
  return at > 0 && Date.now() - at >= IDLE_MS;
}
export async function signOut() {
  forget();                               // even offline: the next open signs out on the server again
  try { await fetch('/api/auth/logout', { method: 'POST' }); } catch { /* offline */ }
}
