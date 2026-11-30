// Start-up and the two tabs: Counter (today, the big stamp, last 5 entries)
// and Khata book (customers by amount due or by age). Settings and the first-run
// setup live in settings.js; one customer's page in customer.js.
import { api, esc, rupees } from './api.js';
import { LANGS, applyStatic, demo, lang, setLang, showLogo, tr } from './i18n.js';
import * as voice from './voice.js';
import * as talk from './talk.js';
import { dayWord, entryRow } from './screens.js';
import { showCustomer } from './customer.js';
import { showSettings } from './settings.js';
import { showLogin } from './login.js';
import * as idle from './idle.js';

const $ = (id) => document.getElementById(id);
let cfg = null, ltab = 'open', sort = 'due', searchTimer = null;
let current = 'counter', customerId = null, me = null;

export function toast(msg) {
  const t = $('toast');
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.hidden = true; }, 3200);
}

function view(name) {
  current = name;
  for (const v of ['login', 'counter', 'txn', 'ledger', 'customer', 'settings']) $(`view-${v}`).hidden = v !== name;
  document.querySelectorAll('.tab').forEach((b) => b.classList.toggle('on', b.dataset.view === name ||
    (name === 'customer' && b.dataset.view === 'ledger')));
  window.scrollTo(0, 0);
  if (name === 'counter') refreshCounter();
  handsFree($('chk-handsfree').checked);       // listens only on the Counter
  if (name === 'ledger') refreshLedger();
  if (name === 'txn') loadTxn(true);
}

async function refreshCounter() {
  try {
    const d = await api('/api/today');
    $('st-credit').textContent = '₹' + rupees(d.stats.credit);
    $('st-paid').textContent = '₹' + rupees(d.stats.payment);
    $('st-total').textContent = '₹' + rupees(d.stats.outstanding);
    $('st-owe').hidden = !d.stats.payable;
    $('st-owe').textContent = tr('you_owe', { x: rupees(d.stats.payable || 0) });
    $('shop-line').textContent = `${d.shop.name}${d.shop.city ? ' · ' + d.shop.city : ''}`;
    $('recent').innerHTML = d.recent.map(entryRow).join('') || `<div class="row muted">${tr('none_yet')}</div>`;
    askBox(d);
  } catch { /* offline: keep what is shown */ }
  renderPending();
}

// "30 days left", "today", "2 days late"
const leftText = (n) => (n === 0 ? tr('rem_today') : n > 0 ? tr(n === 1 ? 'rem_left1' : 'rem_left', { n }) : tr(n === -1 ? 'rem_late1' : 'rem_late', { n: -n }));

// ---- the question box: greets, says what is due, reminds of loans, asks what to write
let spokenFor = '';
function askBox(d) {
  const get = d.stats.outstanding, give = d.stats.payable;
  const say = `${tr('greet_hi')} ${tr('greet_get', { x: rupees(get) })}${give ? ', ' + tr('greet_give', { x: rupees(give) }) : ''}. ${tr('greet_q')}`;
  const rems = (d.reminders || []).map((e) => {
    const who = e.customer_name + (e.customer_tag ? ' · ' + e.customer_tag : '');
    const loan = ['credit', 'lent', 'borrowed'].includes(e.type);
    const line = loan ? tr(e.type === 'borrowed' ? 'rem_me' : 'rem_them', { who: esc(who), amt: rupees(e.left), date: esc(e.due_label) })
      : `${esc(who)}: “${esc(e.note || '')}” · ${esc(e.due_label)}`;
    const when = leftText(e.days_left);
    return `<div class="rem ${e.days_left < 0 ? 'late' : ''}"><span>${line}</span><small>${when}</small></div>`;
  }).join('');
  $('ask-box').innerHTML = `<button class="speaker" id="ask-speak" aria-label="${tr('speak')}">🔊</button>
    <p class="say">${esc(say).replace(/₹[\d,]+/, (m) => `<b>${m}</b>`)}</p>
    ${rems ? `<div class="rems"><b>⏳ ${tr('rem_head')}</b>${rems}</div>` : ''}
    <div class="acts"><button class="btn saffron hd" id="ask-voice">🎤 ${tr('ask_voice')}</button>
      <button class="btn hd" id="ask-type">⌨ ${tr('ask_type')}</button></div>`;
  const remSay = (d.reminders || []).map((e) => (['credit', 'lent', 'borrowed'].includes(e.type)
    ? tr(e.type === 'borrowed' ? 'rem_me' : 'rem_them', { who: e.customer_name, amt: rupees(e.left), date: e.due_label })
    : `${e.customer_name}: ${e.note || ''}, ${e.due_label}`)).join('. ');
  const full = say.replace(tr('greet_q'), '') + (remSay ? remSay + '. ' : '') + tr('greet_q');
  $('ask-speak').onclick = () => voice.speak(full);
  $('ask-voice').onclick = () => $('counter-act').click();
  $('ask-type').onclick = () => $('counter-box').focus();
  // Ask out loud once each time the Counter is opened (phones allow it only after a first tap).
  const key = `${current}:${lang}:${get}:${give}:${(d.reminders || []).length}`;
  if (spokenFor !== key && navigator.userActivation?.hasBeenActive && $('talk').hidden && !voice.handsFreeOn()) {
    spokenFor = key;
    voice.speak(full);
  }
}

// ---- all transactions, newest first, by day, 40 at a time ----------------------------
let txnKind = '', txnLast = null, txnDay = '';
async function loadTxn(fresh) {
  if (fresh) {
    txnLast = null; txnDay = '';
    $('txn-list').innerHTML = '';
    const kinds = ['', 'credit', 'payment', 'lent', 'repaid_to_me', 'borrowed', 'paid', 'repaid_by_me'];
    $('txn-kinds').innerHTML = kinds.map((k) => `<button class="chip ${k === txnKind ? 'on' : ''}" data-kind="${k}">${k ? tr(k) : tr('all_kinds')}</button>`).join('');
  }
  const d = await api(`/api/entries?limit=40${txnLast ? '&before=' + txnLast : ''}${txnKind ? '&kind=' + txnKind : ''}`);
  let html = '';
  for (const e of d.entries) {
    const dw = dayWord(e.created_at);
    if (dw !== txnDay) {
      if (txnDay) html += '</div>';
      html += `<h3 class="day-head">${esc(dw)}</h3><div class="card list-card">`;
      txnDay = dw;
    } else if (!html) html += '<div class="card list-card">';   // a page that continues the same day
    html += entryRow(e);
  }
  if (html) html += '</div>';
  $('txn-list').insertAdjacentHTML('beforeend', html || (fresh ? `<div class="row muted">${tr('none_yet')}</div>` : ''));
  txnLast = d.entries.length ? d.entries[d.entries.length - 1].id : txnLast;
  $('txn-more').hidden = !d.more;
}

async function refreshLedger() {
  const q = $('search').value.trim();
  const d = await api(`/api/customers?sort=${sort}&q=${encodeURIComponent(q)}&lang=${lang}`);
  $('ledger-meta').textContent = `${d.count} ${tr('customers')} · ₹${rupees(d.total)} ${tr('to_get')}`
    + (d.payable ? ` · ₹${rupees(d.payable)} ${tr('to_give')}` : '');
  const open = d.customers.filter((c) => c.status === 'open'), late = d.customers.filter((c) => c.status === 'late');
  $('n-open').textContent = open.length; $('n-late').textContent = late.length; $('n-all').textContent = d.customers.length;
  const tab = q ? 'all' : ltab;                           // a search looks in every tab
  document.querySelectorAll('#ltabs button').forEach((b) => {
    b.classList.toggle('on', b.dataset.ltab === tab);
    b.setAttribute('aria-selected', b.dataset.ltab === tab);
  });
  const list = tab === 'all' ? d.customers : tab === 'late' ? late : open;
  const days = (c) => (c.status === 'settled' ? '' : c.days_left != null ? `${leftText(c.days_left)}<small>${esc(c.due_label)}</small>`
    : c.status === 'late' ? tr('old_days', { n: c.days }) : `<i>${tr('no_date')}</i>`);
  $('ledger-table').innerHTML = `<div class="thead"><span>${tr('th_customer')}</span><span>${tr('th_days')}</span><span>${tr('th_due')}</span></div>`
    + (list.map((c) => `<div class="trow ${c.status === 'late' ? 'old' : ''}" data-id="${c.id}" role="button" tabindex="0">
      <span>${esc(c.name)}${c.tag ? ' · ' + esc(c.tag) : ''}</span><span class="d">${days(c)}</span>
      <span class="b ${c.balance < 0 ? 'owe' : c.balance === 0 ? 'zero' : ''}">${c.balance < 0 ? `<small>${tr('to_give')}</small>` : ''}${rupees(Math.abs(c.balance))}</span></div>`).join('')
      || `<div class="row muted">${tr(tab === 'late' ? 'lt_none_late' : tab === 'open' ? 'lt_none_open' : 'none_yet')}</div>`);
}

// ---- drafts kept when offline or parked with "ruko" -----------------------------
const pending = () => JSON.parse(localStorage.getItem('khata.pending') || '[]');
function park(text) {
  const list = pending().filter((p) => p.text !== text);
  list.unshift({ text, at: Date.now() });
  localStorage.setItem('khata.pending', JSON.stringify(list.slice(0, 5)));
  renderPending();
}
function renderPending() {
  $('pending').innerHTML = pending().map((p, i) => `<div class="pending"><span class="tag">${tr('pending')}</span>
    <span class="small">${esc(p.text)}</span><button class="go" data-pending="${i}">${tr('finish')}</button></div>`).join('');
}
$('pending').addEventListener('click', (e) => {
  const b = e.target.closest('[data-pending]');
  if (!b) return;
  const list = pending();
  const [item] = list.splice(Number(b.dataset.pending), 1);
  localStorage.setItem('khata.pending', JSON.stringify(list));
  talk.setMode('tap');
  talk.send(item.text);
});

// ---- wiring ----------------------------------------------------------------------
function bind() {
  document.querySelectorAll('.tab').forEach((b) => { b.onclick = () => view(b.dataset.view); });
  $('see-all').onclick = () => view('txn');
  $('txn-more').onclick = () => loadTxn(false);
  $('txn-kinds').onclick = (e) => {
    const b = e.target.closest('[data-kind]');
    if (b) { txnKind = b.dataset.kind; loadTxn(true); }
  };
  // The Counter's one line at the bottom: type and send, or tap its mic. Nothing
  // turns the mic on by itself (except hands-free, if the shopkeeper switched it on).
  talk.composer($('counter-form'), {
    onSend: (text) => { voice.stopHandsFree(); talk.setMode('tap'); talk.send(text); },
    onMic: async () => {
      voice.stopHandsFree();
      const opened = await talk.listenIn($('counter-form'));     // listens right here in the bar
      if (!opened) handsFree($('chk-handsfree').checked);        // nothing said: hands-free (if on) resumes
    },
  });
  $('btn-settings').onclick = () => { view('settings'); showSettings(cfg, { onSaved: start, toast, view, me }); };
  $('ltabs').onclick = (e) => {
    const b = e.target.closest('[data-ltab]');
    if (b) { ltab = b.dataset.ltab; $('search').value = ''; refreshLedger(); }
  };
  $('sort').onclick = (e) => {
    const b = e.target.closest('[data-sort]');
    if (!b) return;
    sort = b.dataset.sort;
    document.querySelectorAll('#sort .chip').forEach((c) => c.classList.toggle('on', c === b));
    refreshLedger();
  };
  $('search').oninput = () => { clearTimeout(searchTimer); searchTimer = setTimeout(refreshLedger, 200); };
  $('btn-search-mic').onclick = async () => {
    $('btn-search-mic').classList.add('listening');
    try { const r = await voice.capture({ onInterim: (t) => { $('search').value = t; } }); $('search').value = r.text; } catch { toast(tr('no_mic')); }
    $('btn-search-mic').classList.remove('listening');
    refreshLedger();
  };
  const openRow = (e) => { const r = e.target.closest('.trow'); if (r) openCustomer(r.dataset.id); };
  $('ledger-table').onclick = openRow;
  $('ledger-table').onkeydown = (e) => { if (e.key === 'Enter') openRow(e); };
  $('chk-handsfree').onchange = (e) => handsFree(e.target.checked);
  $('lang-select').innerHTML = LANGS.map((l) => `<option value="${l.code}" lang="${l.code}">${l.name}</option>`).join('');
  $('lang-select').onchange = (e) => { if (e.target.value !== lang) switchLang(e.target.value); };
  window.addEventListener('khata-lang', showLang);     // changed from Settings
  $('try-chips').onclick = (e) => {
    const b = e.target.closest('[data-demo]');
    if (b) { talk.setMode('tap'); talk.send(b.dataset.demo); }
  };
  talk.init({
    onClose: () => { refreshCounter(); if ($('chk-handsfree').checked) handsFree(true); },
    onChange: () => { refreshCounter(); if (!$('view-ledger').hidden) refreshLedger(); },
    openCustomer, park, toast,
  });
}

// Hands-free: no tap at all. The mic listens on the Counter (VAD in voice.js);
// a khata command opens the conversation, which then goes on by voice. It pauses
// while the conversation runs or another screen is open, and resumes after.
function handsFree(on) {
  localStorage.setItem('khata.handsfree', on ? '1' : '0');
  $('counter-act').classList.toggle('wake', on);
  $('counter-box').placeholder = tr(on ? 'hf_listening' : 'compose_ph') + (on ? '…' : '');
  if (!on || current !== 'counter' || !$('talk').hidden || !me) {
    voice.stopHandsFree();
    $('counter-act').style.setProperty('--hf', 0);
    if (!on) $('counter-box').placeholder = tr('compose_ph');
    return;
  }
  const ok = voice.startHandsFree({
    onLevel: (v) => $('counter-act').style.setProperty('--hf', v.toFixed(3)),
    onUtterance: async (u) => {
      voice.stopHandsFree();                         // the conversation takes the mic
      if (!(await talk.heard(u))) handsFree(true);    // not a command: keep listening
    },
  });
  if (!ok) { toast(tr('no_mic')); $('chk-handsfree').checked = false; $('counter-act').classList.remove('wake'); }
}

// Language picker: labels, names, dates, the assistant's replies, the voice and
// the demo sentences all follow it. Kept on this phone.
function showLang() {
  showLogo();
  $('lang-select').value = lang;
  $('lang-short').textContent = LANGS.find((l) => l.code === lang).short;
  $('try-chips').innerHTML = demo().map((s) => `<button class="chip" data-demo="${esc(s)}">${esc(s)}</button>`).join('');
}

function switchLang(l) {
  setLang(l);
  voice.stopHandsFree();
  talk.resetSession();             // the next conversation starts in the new language
  showLang();
  if (current === 'customer' && customerId) openCustomer(customerId);
  else if (current === 'settings') showSettings(cfg, { onSaved: start, toast, view, me });
  else if (current === 'login') showLogin({ onIn: loggedIn });
  else view(current);
  if (current === 'counter' && $('chk-handsfree').checked) handsFree(true);
}

function openCustomer(id) {
  customerId = id;
  view('customer');
  showCustomer(id, { back: () => view('ledger'), say: (t) => { talk.setMode('tap'); talk.send(t); }, toast });
}

// Who is logged in decides whose khata this is. Logged out: the login screen
// (with the one-tap demo shop). /app?demo goes straight into the demo shop.
async function start() {
  if (idle.freshOpen()) await idle.signOut();        // opened again: never still logged in
  try {
    const who = await api('/api/auth/me');
    if (idle.stale()) return idleOut();               // left open or closed for more than 3 minutes
    me = who;
    idle.touch();
  } catch (err) {
    if (err.status !== 401) throw err;
    if (new URLSearchParams(location.search).has('demo')) {
      await api('/api/auth/demo', { method: 'POST' });
      return loggedIn();
    }
    return loggedOut();
  }
  document.body.classList.remove('logged-out');
  cfg = await api('/api/config');
  $('shop-line').textContent = [cfg.shop.name, cfg.shop.city].filter(Boolean).join(' · ');
  document.body.classList.toggle('setting-up', !cfg.shop.setup_done);
  voice.configure(cfg);
  if (!localStorage.getItem('khata.lang')) setLang(cfg.shop.language || 'hi'); else setLang(lang);
  talk.resetSession();
  applyStatic();
  showLang();
  localStorage.setItem('khata.visited', '1');
  if (!cfg.shop.setup_done) {
    view('settings');
    showSettings(cfg, { onSaved: start, toast, view, setup: true, me });
    return;
  }
  view('counter');
}

function loggedIn() {
  idle.entered();
  history.replaceState(null, '', '/app');
  start();
}

function loggedOut() {
  if (document.body.classList.contains('logged-out') && current === 'login') return;   // already here
  document.body.classList.add('logged-out');
  current = 'login';
  me = null;
  voice.stopHandsFree();
  if (!$('talk').hidden) talk.close();
  talk.resetSession();
  applyStatic();
  showLang();
  view('login');
  showLogin({ onIn: loggedIn });
}
window.addEventListener('khata-logout', loggedOut);

// ---- signed out after 3 minutes without use: back to the home page -----------------------
// Touch, typing or a conversation counts as use. A half-finished entry is dropped, never saved.
let leaving = false;
async function idleOut() {
  if (leaving) return;
  leaving = true;
  document.body.style.visibility = 'hidden';         // nothing to read or tap while leaving
  voice.stopHandsFree();
  voice.stopSpeaking();
  await idle.signOut();
  location.replace('/?timeout');
}
const used = () => { if (me && idle.stale()) idleOut(); else if (me && !leaving) idle.touch(); };
for (const ev of ['pointerdown', 'keydown', 'touchstart', 'wheel']) window.addEventListener(ev, used, { passive: true, capture: true });
window.addEventListener('khata-activity', used);
const checkIdle = () => { if (me && idle.stale()) idleOut(); };
setInterval(checkIdle, 5000);
document.addEventListener('visibilitychange', checkIdle);   // the phone woke up
window.addEventListener('pageshow', checkIdle);

bind();
start().catch((err) => toast('Server: ' + err.message));
$('chk-handsfree').checked = localStorage.getItem('khata.handsfree') === '1';
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
