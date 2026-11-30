// Get started: step 1 mobile number, step 2 PIN. A known number enters its PIN;
// a new number creates one and gets an empty khata of its own. One flow, no
// separate "sign up" to find. The demo shop stays one tap away.
import { api, esc } from './api.js';
import { lang, tr } from './i18n.js';

let step = 'phone', phone = '', known = false;

const ARROW = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
const pretty = (p) => `+91 ${p.slice(0, 5)} ${p.slice(5)}`;
const errorText = (ex) => {
  let code = 'wrong_login', wait = 0;
  try { ({ code, wait } = JSON.parse(ex.message).detail); } catch { /* not JSON */ }
  return tr(`err_${code}`, { m: Math.max(1, Math.ceil(wait / 60)) });
};

export function showLogin({ onIn }) {
  const root = document.getElementById('view-login');
  const again = () => showLogin({ onIn });
  root.innerHTML = step === 'phone' ? phoneStep() : pinStep();
  const form = root.querySelector('form');
  const err = (msg) => { const e = root.querySelector('#login-err'); e.textContent = msg; e.hidden = false; };
  root.querySelectorAll('input').forEach((i) => { i.oninput = () => { root.querySelector('#login-err').hidden = true; }; });
  root.querySelector('#login-demo').onclick = async () => { await api('/api/auth/demo', { method: 'POST' }); onIn(); };

  if (step === 'phone') {
    form.onsubmit = async (e) => {
      e.preventDefault();
      const p = form.phone.value.replace(/\D/g, '').replace(/^(91|0)(?=\d{10}$)/, '');
      if (!/^[6-9]\d{9}$/.test(p)) return err(tr('err_bad_phone'));
      busy(form, true);
      try {
        known = (await api('/api/auth/check', { method: 'POST', body: { phone: p } })).exists;
        phone = p;
        step = 'pin';
        again();
      } catch (ex) { busy(form, false); err(errorText(ex)); }
    };
    form.phone.value = phone ? pretty(phone).slice(4) : '';
    form.phone.focus();
    return;
  }

  root.querySelector('#login-change').onclick = () => { step = 'phone'; again(); };
  form.onsubmit = async (e) => {
    e.preventDefault();
    const pin = form.pin.value;
    if (!/^\d{4}$/.test(pin)) return err(tr('err_bad_pin'));
    if (!known && pin !== form.pin2.value) return err(tr('err_pin_match'));
    busy(form, true);
    try {
      await api(`/api/auth/${known ? 'login' : 'signup'}`, { method: 'POST', body: { phone, pin, lang } });
      step = 'phone';
      onIn();
    } catch (ex) {
      busy(form, false);
      err(errorText(ex));
      form.pin.value = '';
      form.pin.focus();
    }
  };
  // Four digits typed: go on by itself (a known number), or move to "PIN again".
  form.pin.addEventListener('input', () => {
    if (form.pin.value.length !== 4) return;
    if (known) form.requestSubmit(); else form.pin2.focus();
  });
  if (!known) form.pin2.addEventListener('input', () => { if (form.pin2.value.length === 4) form.requestSubmit(); });
  form.pin.focus();
}

function busy(form, on) { form.querySelectorAll('button, input').forEach((el) => { el.disabled = on; }); }

const steps = (n) => `<div class="login-steps" aria-hidden="true"><span class="${n >= 1 ? 'on' : ''}">1</span><i></i><span class="${n >= 2 ? 'on' : ''}">2</span></div>`;

const demo = () => `<div class="or"><span>${tr('or_')}</span></div>
  <button class="link-btn demo-link" id="login-demo" type="button">${tr('demo_btn')} · <small>${tr('demo_sub')}</small></button>`;

function phoneStep() {
  return `<div class="login">
    ${steps(1)}
    <h2 class="hd">${tr('phone_title')}</h2>
    <p class="muted">${tr('phone_sub')}</p>
    <form class="card form" novalidate>
      <label>${tr('phone_label')}
        <span class="phone-row"><span class="cc">+91</span><input name="phone" type="tel" inputmode="numeric"
          autocomplete="tel-national" maxlength="14" placeholder="98260 12345" required></span></label>
      <p class="login-err" id="login-err" role="alert" hidden></p>
      <button class="btn saffron wide go-btn" type="submit"><span>${tr('continue_btn')}</span>${ARROW}</button>
    </form>
    <p class="muted small center">🔒 ${tr('phone_private')}</p>
    ${demo()}
  </div>`;
}

function pinStep() {
  return `<div class="login">
    ${steps(2)}
    <h2 class="hd">${tr(known ? 'pin_enter_title' : 'pin_new_title')}</h2>
    <p class="who-row"><b>${esc(pretty(phone))}</b> <button class="link-btn inline" id="login-change" type="button">${tr('change_number')}</button></p>
    ${known ? '' : `<p class="note new-note">✨ ${tr('new_number_note')}</p>`}
    <form class="card form" novalidate>
      <input type="hidden" name="username" autocomplete="username" value="${esc(phone)}">
      <label>${tr('pin_label')}
        <input name="pin" class="pin" type="password" inputmode="numeric" pattern="\\d{4}" maxlength="4"
          autocomplete="${known ? 'current-password' : 'new-password'}" placeholder="••••" required></label>
      ${known ? '' : `<label>${tr('pin_again')}<input name="pin2" class="pin" type="password" inputmode="numeric"
          pattern="\\d{4}" maxlength="4" autocomplete="new-password" placeholder="••••" required></label>
        <p class="muted small">🔒 ${tr('pin_note')}</p>`}
      <p class="login-err" id="login-err" role="alert" hidden></p>
      <button class="btn dark wide go-btn" type="submit"><span>${tr(known ? 'login_btn' : 'signup_btn')}</span>${ARROW}</button>
    </form>
    ${demo()}
  </div>`;
}

export const accountCard = (me) => `<div class="card form account"><b class="hd">${tr('account')}</b>
  <span>${me.demo ? tr('demo_shop') : tr('logged_in_as', { phone: esc(me.phone) })}</span>
  <button class="btn" type="button" data-logout>${tr('logout')}</button></div>`;
