// First-run setup and Settings: language, shop name, UPI ID (for reminder links
// and the QR), the large-amount limit, which voice engines are live, and the
// shopkeeper's data rights (export, delete).
import { api, esc } from './api.js';
import { LANGS, lang, setLang, tr } from './i18n.js';
import * as voice from './voice.js';
import { accountCard } from './login.js';

export function showSettings(cfg, { onSaved, toast, view, setup = false, me = {} }) {
  const root = document.getElementById('view-settings');
  const s = cfg.shop;
  const engine = (name, on) => `<div class="engine"><span>${name}</span><span class="pill ${on ? '' : 'off'}">${on ? tr('on') : tr('key_not_set')}</span></div>`;
  root.innerHTML = `
    ${setup ? `<h2 class="hd" style="font-size:30px">${tr('setup_title')}</h2><p class="muted">${tr('setup_sub')}</p>`
      : `<div class="back-row"><button class="btn icon-btn" data-back aria-label="${tr('back')}">‹</button><h2 class="hd" style="font-size:28px">${tr('settings_title')}</h2></div>`}
    <form class="card form" id="shop-form">
      <label>1 · ${tr('language')}<select name="language">${LANGS.map((l) => `<option value="${l.code}">${l.name}</option>`).join('')}</select></label>
      <label>2 · ${tr('shop_name')}<span class="field-row"><input name="name" required maxlength="60" value="${esc(s.name)}">${mic('name')}</span></label>
      <label>${tr('owner')}<input name="owner" maxlength="60" value="${esc(s.owner || '')}"></label>
      <label>${tr('city')}<input name="city" maxlength="40" value="${esc(s.city || '')}"></label>
      <label>3 · ${tr('upi_id')}<span class="field-row"><input name="upi" maxlength="60" placeholder="naam@upi" value="${esc(s.upi || '')}" pattern="^$|^[\\w.\\-]{2,}@[\\w.\\-]{2,}$">${mic('upi')}</span></label>
      <label>4 · ${tr('large_limit')}<input name="large_limit" type="number" min="100" step="100" value="${s.large_limit || 2000}"></label>
      <button class="btn ${setup ? 'saffron wide' : 'dark'}" type="submit">${setup ? tr('start') : tr('save')}</button>
    </form>
    <div class="card form"><b class="hd">${tr('engines')}</b>
      ${engine(tr('phone_voice'), voice.canListen())}${engine('Wispr Flow', cfg.engines.wispr.listen)}${engine('Sarvam', cfg.engines.sarvam.listen)}${engine(tr('ai_understand'), cfg.engines.sarvam.understand)}
    </div>
    <p class="note">🔒 ${tr('privacy', { d: cfg.audio_days })}</p>
    ${accountCard(me)}
    <div class="two"><a class="btn center" href="/api/export.csv" download>${tr('export')}</a>
      ${me.demo ? `<button class="btn" data-reset>${tr('reset_demo')}</button>` : ''}</div>
    <button class="btn danger wide" style="margin-top:14px;font-size:17px" data-wipe>${tr('wipe')}</button>`;
  const form = root.querySelector('#shop-form');
  form.language.value = lang;
  form.language.onchange = () => {
    setLang(form.language.value);
    window.dispatchEvent(new Event('khata-lang'));
    showSettings(cfg, { onSaved, toast, view, setup, me });
  };
  form.onsubmit = async (e) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(form));
    try {
      await api('/api/shop', { method: 'POST', body: { ...f, large_limit: Number(f.large_limit), setup_done: 1 } });
      setLang(f.language);
      toast(tr('saved_ok'));
      onSaved();
    } catch (err) { toast(err.message.slice(0, 120)); }
  };
  root.querySelector('[data-back]')?.addEventListener('click', () => view('counter'));
  root.querySelector('[data-logout]').onclick = async () => {
    await api('/api/auth/logout', { method: 'POST' });
    window.dispatchEvent(new Event('khata-logout'));
  };
  if (root.querySelector('[data-reset]')) root.querySelector('[data-reset]').onclick = async () => {
    await api('/api/demo/reset', { method: 'POST' });
    toast(tr('saved_ok'));
    onSaved();
  };
  root.querySelector('[data-wipe]').onclick = async () => {
    if (!confirm(tr('wipe_q'))) return;
    await api('/api/data/wipe', { method: 'POST' });
    onSaved();
  };
  root.querySelectorAll('[data-mic]').forEach((b) => {
    b.onclick = async (e) => {
      e.preventDefault();
      const input = form[b.dataset.mic];
      b.classList.add('listening');
      try {
        const r = await voice.capture({ onInterim: (t) => { input.value = t; } });
        input.value = b.dataset.mic === 'upi' ? spokenUpi(r.text) : r.text;
      } catch { toast(tr('no_mic')); }
      b.classList.remove('listening');
    };
  });
}

const MIC_SVG = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><rect x="8.5" y="2.5" width="7" height="12" rx="3.5"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3.5"/></svg>';
const mic = (field) => `<button class="mini-stamp big" type="button" data-mic="${field}" aria-label="${tr('mic')}">${MIC_SVG}</button>`;

// "gupta kirana at the rate upi" -> "guptakirana@upi"
function spokenUpi(text) {
  return text.toLowerCase().replace(/\s*(at the rate|at|एट)\s*/g, '@').replace(/\s+/g, '').replace(/[^\w.@-]/g, '');
}
