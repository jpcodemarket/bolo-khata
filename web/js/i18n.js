// Page language. Six to start (India has 22 scheduled languages; adding one is
// a new file in ./lang plus its words on the server, see khata/langs.py).
// The assistant's own sentences come from the server; these are the page's labels.
import hi from './lang/hi.js';
import en from './lang/en.js';
import mr from './lang/mr.js';
import gu from './lang/gu.js';
import bn from './lang/bn.js';
import kn from './lang/kn.js';

const S = { hi, en, mr, gu, bn, kn };

// Shown in the picker in each language's own script. `logo` is the khata's
// "kha" in that script: the logo and the browser-tab icon follow the language.
export const LANGS = [
  { code: 'hi', name: 'हिन्दी', short: 'हिं', speech: 'hi-IN', logo: 'ख' },
  { code: 'en', name: 'English', short: 'EN', speech: 'en-IN', logo: 'K' },
  { code: 'mr', name: 'मराठी', short: 'मरा', speech: 'mr-IN', logo: 'ख' },
  { code: 'gu', name: 'ગુજરાતી', short: 'ગુ', speech: 'gu-IN', logo: 'ખ' },
  { code: 'bn', name: 'বাংলা', short: 'বাং', speech: 'bn-IN', logo: 'খ' },
  { code: 'kn', name: 'ಕನ್ನಡ', short: 'ಕ', speech: 'kn-IN', logo: 'ಖ' },
];
const known = (l) => (S[l] ? l : 'hi');

export let lang = known(localStorage.getItem('khata.lang'));

export function setLang(l) {
  lang = known(l);
  localStorage.setItem('khata.lang', lang);
  document.documentElement.lang = lang;
  applyStatic();
  showLogo();
}

// The logo letter, on the page and in the browser tab.
export function showLogo() {
  const letter = LANGS.find((x) => x.code === lang).logo;
  document.querySelectorAll('.logo').forEach((el) => { el.textContent = letter; el.classList.toggle('latin', lang === 'en'); });
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="6" y="6" width="52" height="52" rx="12" fill="#1B2A4A"/>`
    + `<rect x="2" y="2" width="52" height="52" rx="12" fill="#F59E0B" stroke="#1B2A4A" stroke-width="3"/>`
    + `<text x="28" y="${lang === 'en' ? 39 : 40}" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="30" fill="#1B2A4A">${letter}</text></svg>`;
  const icon = document.querySelector('link[rel=icon]');
  if (icon) icon.href = 'data:image/svg+xml,' + encodeURIComponent(svg);
}

export const speechCode = () => LANGS.find((x) => x.code === lang).speech;   // also the date locale

export function tr(key, vars = {}) {
  let s = S[lang][key] ?? S.en[key] ?? key;
  for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
  return s;
}

// Grocery words as the ledger stores them (Hinglish) -> the page's language.
export const item = (name) => S[lang].item_names?.[String(name).toLowerCase()] || name;

// The "try it" sentences, written the way a shopkeeper says them in this language.
export const demo = () => S[lang].demo;

export function applyStatic(root = document) {
  root.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = tr(el.dataset.i18n); });
  root.querySelectorAll('[data-i18n-ph]').forEach((el) => { el.placeholder = tr(el.dataset.i18nPh); });
  root.querySelectorAll('[data-i18n-label]').forEach((el) => { el.setAttribute('aria-label', tr(el.dataset.i18nLabel)); });
}
