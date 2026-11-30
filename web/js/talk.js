// The conversation loop: listen -> send to the server -> show the screen ->
// speak the reply -> listen again when a question is open. Started by voice,
// it stays hands-free until the entry is done; started by tapping or typing,
// it waits for the next tap (no surprise microphone).
import { api } from './api.js';
import { lang, tr } from './i18n.js';
import * as voice from './voice.js';
import { batchBar, heardHtml, listening, render } from './screens.js';

const $ = (id) => document.getElementById(id);
let session = null, last = null, mode = 'tap', hooks = {}, undoTimer = null, closeTimer = null, turnNo = 0, echoes = 0;

export function init(h) {
  hooks = h;
  $('btn-close').onclick = close;
  composer($('type-form'), {
    onSend: (text) => { mode = 'tap'; send(text); },
    onMic: () => {
      if ($('btn-talk-mic').classList.contains('listening')) return stopListening();   // tap again: stop
      mode = 'voice';
      listen();
    },
  });
  $('screen').addEventListener('click', onClick);
  // Tapping into the typing box means "I'll type": the mic stops at once.
  $('type-box').addEventListener('focus', () => {
    if (!$('btn-talk-mic').classList.contains('listening')) return;
    stopListening();
    if ($('screen').querySelector('.live-mic')) $('screen').innerHTML = `<h2 class="ask hd">${tr('type_now')}</h2>`;
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('talk').hidden) close(); });
}

const isOpen = () => !$('talk').hidden;
function open() {
  clearTimeout(closeTimer);
  $('talk').hidden = false;
  document.body.style.overflow = 'hidden';
}

export function close() {
  ++turnNo;                          // a reply or a listen still on its way must not reopen the screen
  voice.stop();
  $('btn-talk-mic').classList.remove('listening');
  clearInterval(undoTimer); clearTimeout(closeTimer);
  $('talk').hidden = true;
  document.body.style.overflow = '';
  if (last && last.stage !== 'idle') session = null;   // a half-finished entry is dropped, never saved
  last = null;
  hooks.onClose?.();
}

async function ensureSession() {
  if (!session) session = (await api('/api/session', { method: 'POST', body: { lang } })).id;
}

// What went wrong with the mic, in the shopkeeper's language (with the phone's own error name).
function micError(err) {
  if (err.code === 'mic_denied') return tr('mic_denied');
  if (err.code === 'no-recogniser' || err.code === 'no_mic') return tr('no_mic');
  return tr('mic_error', { code: err.code || err.message || '?' });
}

function stopListening() {
  ++turnNo;                          // whatever the mic was hearing is dropped
  voice.stop();
  mode = 'tap';
  $('btn-talk-mic').classList.remove('listening');
  $('type-box').placeholder = tr('compose_ph');
}

// The first turn shows the big listening screen. After the app has asked a
// question, the question stays on screen (its buttons still work) and the mic
// listens in the bottom bar, with the words appearing in the typing box's place.
export async function listen() {
  open();
  const mic = $('btn-talk-mic');
  const asking = last && last.stage !== 'idle' && last.expect !== 'none';
  if (!asking) $('screen').innerHTML = listening();
  mic.classList.add('listening');
  const my = ++turnNo;
  try {
    const live = $('screen').querySelector('.live-mic');
    const heard = await voice.capture({
      onInterim: (t) => {
        if (my !== turnNo) return;
        if ($('heard')) $('heard').innerHTML = heardHtml(t);
        else $('type-box').placeholder = t ? `🎤 ${t}` : tr('listening');
      },
      onLevel: (v) => {
        mic.style.setProperty('--lv', v.toFixed(3));
        if (my !== turnNo || !live) return;
        if (v > 0.02) live.classList.remove('quiet');      // real levels arrived: stop the placeholder wave
        live.style.setProperty('--l', v.toFixed(3));
      },
    });
    mic.classList.remove('listening');
    $('type-box').placeholder = tr('compose_ph');
    if (my !== turnNo) return;
    if (!heard.text) {                       // silence: nothing to answer
      hooks.toast?.(tr('not_heard'));
      if (!last) close();                     // first turn: just close
      else mode = 'tap';                      // a question is open: leave it (and its buttons) on screen
      return;
    }
    if (voice.isEcho(heard.text) && echoes++ < 1) return listen();   // it heard its own question: listen again
    echoes = 0;
    await send(heard.text, { alternatives: heard.alternatives, audio: heard.audio, fromVoice: true });
  } catch (err) {
    mic.classList.remove('listening');
    $('type-box').placeholder = tr('compose_ph');
    mode = 'tap';
    const msg = micError(err);
    if (asking) hooks.toast?.(msg);           // keep the question and its buttons
    else $('screen').innerHTML = `<h2 class="ask hd">${msg}</h2>`;
    flashType();
  }
}

// Hands-free: a sentence heard without a tap. Opens the conversation only if it
// is a khata command; anything else (chatter, a customer talking) is ignored quietly.
export async function heard({ text, alternatives = [], audio = null }) {
  if (isOpen() || !text) return false;
  try {
    await ensureSession();
    const reply = await api(`/api/session/${session}/turn`, { method: 'POST', body: { text, alternatives, passive: true } });
    if (reply.ignored) return false;
    attachProof(audio);
    mode = 'voice';
    open();
    ++turnNo;
    await show(reply);
    return true;
  } catch (err) {
    if (err.status === 404) session = null;
    return false;
  }
}

// The recording of a turn uploads while the app is already answering; it is
// attached to the entry when it arrives (POST /proof), so nobody waits for it.
function attachProof(audio) {
  const sid = session;
  if (!audio || !sid) return;
  audio.then((id) => id && api(`/api/session/${sid}/proof`, { method: 'POST', body: { audio_id: id } })).catch(() => {});
}

export async function send(text, { alternatives = [], audio = null, choice = null, fromVoice = false } = {}) {
  window.dispatchEvent(new Event('khata-activity'));     // a conversation is use: no sign-out mid-entry
  open();
  const my = ++turnNo;
  if (text) $('screen').innerHTML = listening(text, false);
  let reply;
  try {
    await ensureSession();
    reply = await api(`/api/session/${session}/turn`, { method: 'POST', body: { text, alternatives, choice } });
    attachProof(audio);
  } catch (err) {
    if (err.status === 404) { session = null; last = null; return send(text, { alternatives, audio, choice, fromVoice }); }
    if (err.offline && text && (!last || last.stage === 'idle')) {
      hooks.park?.(text);
      hooks.toast?.(tr('offline_saved'));
      close();
      return;
    }
    hooks.toast?.(err.offline ? tr('offline_saved') : 'Error: ' + err.message.slice(0, 80));
    return;
  }
  if (my !== turnNo) return;
  await show(reply);
}

async function show(reply) {
  last = reply;
  $('batch').innerHTML = batchBar(reply.batch);
  $('screen').innerHTML = render(reply);
  $('talk').scrollTop = 0;
  if (reply.data?.parked) hooks.park?.(reply.data.parked);
  if (reply.data?.fallback) { flashType(); mode = 'tap'; }   // three misses: hand over to typing and buttons
  if (reply.action?.open) window.open(reply.action.open, '_blank', 'noopener');
  if (reply.screen === 'saved') startUndo();
  if (reply.stage === 'idle') hooks.onChange?.();
  const my = turnNo;
  await voice.speak(reply.say);
  if (my !== turnNo || last !== reply) return;          // the user moved on meanwhile
  if (reply.expect !== 'none' && mode === 'voice' && voice.canListen()) return listen();
  if (reply.stage === 'idle' && ['saved', 'counter', 'error'].includes(reply.screen) && !reply.data?.fallback) {
    closeTimer = setTimeout(() => { if (last === reply) close(); }, reply.screen === 'saved' ? 6000 : 1800);
  }
}

function onClick(e) {
  if (e.target.closest('[data-stop]')) { voice.stop(); return; }   // "done talking": stop early
  if (e.target.closest('[data-show-all]')) {                        // the side was wrong: show every kind
    $('screen').innerHTML = render({ ...last, data: { ...last.data, side: null } });
    return;
  }
  const el = e.target.closest('[data-choice],[data-undo],[data-say],[data-open-customer]');
  if (!el) return;
  clearTimeout(closeTimer);
  if ($('btn-talk-mic').classList.contains('listening')) stopListening();   // a tap answers; the mic stops
  // One tap per screen: a double tap at a busy counter must not answer twice.
  $('screen').querySelectorAll('button').forEach((b) => { b.disabled = true; });
  if (el.dataset.choice) { send('', { choice: el.dataset.choice }); return; }
  if (el.dataset.say) { send(el.dataset.say); return; }
  if (el.dataset.openCustomer) { const id = el.dataset.openCustomer; close(); hooks.openCustomer?.(id); return; }
  if (el.dataset.undo) undo(el);
}

function startUndo() {
  clearInterval(undoTimer);
  let left = 10;
  undoTimer = setInterval(() => {
    left -= 1;
    const span = document.getElementById('undo-left');
    if (span) span.textContent = left;
    if (left <= 0) {
      clearInterval(undoTimer);
      document.querySelector('[data-undo]')?.setAttribute('hidden', '');
    }
  }, 1000);
}

async function undo(el) {
  el.disabled = true;
  try {
    await api(`/api/entries/${el.dataset.undo}/reverse`, { method: 'POST', body: { reason: 'undo button (10 s)' } });
    hooks.toast?.(tr('undone'));
    hooks.onChange?.();
    close();
  } catch (err) { hooks.toast?.(err.message.slice(0, 80)); }
}

function flashType() {
  const f = $('type-form');
  f.classList.add('flash');
  $('type-box').focus();
  setTimeout(() => f.classList.remove('flash'), 2500);
}

// Listening from the Counter's bar: no new page while listening. The mic button
// turns red with a ring that follows the voice, the words appear in the box, and
// tapping the mic again stops. Only once there are words does the reply screen
// open (to ask "which Sharma ji?" or read the amount back for "haan").
export async function listenIn(form) {
  const box = form.querySelector('input'), act = form.querySelector('.composer-act');
  if (act.classList.contains('listening')) { ++turnNo; voice.stop(); return false; }   // second tap: stop
  const my = ++turnNo;
  const placeholder = box.placeholder;
  const typed = box.value;
  act.classList.add('listening');
  form.classList.add('is-listening');
  box.placeholder = tr('listening');
  box.readOnly = true;
  const stopOnTyping = () => { if (act.classList.contains('listening')) { ++turnNo; voice.stop(); } };
  box.addEventListener('pointerdown', stopOnTyping, { once: true });
  let opened = false;
  try {
    const heard = await voice.capture({
      onInterim: (t) => { if (my === turnNo) box.value = t; },
      onLevel: (v) => act.style.setProperty('--lv', v.toFixed(3)),
    });
    if (my === turnNo && heard.text && !voice.isEcho(heard.text)) {
      reset();
      mode = 'voice';
      opened = true;
      send(heard.text, { alternatives: heard.alternatives, audio: heard.audio, fromVoice: true });
    } else if (my === turnNo) {
      hooks.toast?.(tr('not_heard'));                // never end silently
    }
  } catch (err) {
    if (my === turnNo) hooks.toast?.(micError(err));
  }
  reset();
  return opened;

  function reset() {
    act.classList.remove('listening');
    act.style.setProperty('--lv', 0);
    form.classList.remove('is-listening');
    box.readOnly = false;
    box.value = typed;
    box.placeholder = placeholder;
    box.removeEventListener('pointerdown', stopOnTyping);
  }
}

// The one-line bar (Counter and conversation): a text box and one round button.
// Empty box: the button is the mic. Some text: it becomes "send" (Enter works too).
export function composer(form, { onSend, onMic }) {
  const box = form.querySelector('input'), act = form.querySelector('.composer-act');
  const sync = () => {
    const has = Boolean(box.value.trim());
    form.classList.toggle('has-text', has);
    act.setAttribute('aria-label', tr(has ? 'send' : 'mic'));
  };
  const submit = () => {
    const text = box.value.trim();
    if (!text) return;
    box.value = '';
    sync();
    onSend(text);
  };
  box.addEventListener('input', sync);
  form.onsubmit = (e) => { e.preventDefault(); submit(); };
  act.onclick = () => (box.value.trim() ? submit() : onMic());
  sync();
}

export function setMode(m) { mode = m; }
export function resetSession() { session = null; }
