// Landing page: fills every [data-l] in the chosen language. The choice is the
// same one the app reads (localStorage "khata.lang"), so it carries into /app.
import { LANGS, lang, setLang, tr } from './i18n.js';
import * as idle from './idle.js';
import TEXT from './landing-text.js';

const $ = (id) => document.getElementById(id);
const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function render() {
  const t = TEXT[lang] || TEXT.hi;
  document.querySelectorAll('[data-l]').forEach((el) => { el.innerHTML = t[el.dataset.l] ?? TEXT.en[el.dataset.l]; });
  $('l-says').innerHTML = t.says.map((s) => `<span class="chip">${esc(s)}</span>`).join('');
  $('l-name').textContent = t === TEXT.en ? 'Bolo Khata' : document.querySelector('[data-l="foot1"]').textContent.split(' · ')[0];
  if (loggedIn) document.querySelectorAll('[data-start] [data-l], [data-l][data-start]').forEach((el) => { el.textContent = t.open_mine; });
  $('lang-select').value = lang;
  $('lang-short').textContent = LANGS.find((l) => l.code === lang).short;
}

// Already logged in on this phone: the buttons open the khata instead.
let loggedIn = false;
(idle.stale() || idle.freshOpen() ? idle.signOut() : Promise.resolve())       // opened again, or quiet for 3 minutes: logged out
  .then(() => fetch('/api/auth/me')).then((r) => { loggedIn = r.ok; if (loggedIn) render(); }).catch(() => {});

$('lang-select').innerHTML = LANGS.map((l) => `<option value="${l.code}" lang="${l.code}">${l.name}</option>`).join('');
$('lang-select').onchange = (e) => { setLang(e.target.value); render(); };
setLang(lang);
render();

// Sent here by the 3-minute sign-out: say why.
if (new URLSearchParams(location.search).has('timeout')) {
  history.replaceState(null, '', '/');
  const note = document.createElement('div');
  note.className = 'toast';
  note.setAttribute('role', 'status');
  note.textContent = tr('idle_out');
  document.body.append(note);
  setTimeout(() => note.remove(), 6000);
}
