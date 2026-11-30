// Listening and speaking.
// - With no keys: the browser's own recogniser (hi-IN / en-IN, up to 3
//   alternatives, which the server compares as a second reading of the amount)
//   and the phone's own voice.
// - With WISPR_API_KEY or SARVAM_API_KEY on the server: we record 16 kHz WAV,
//   end the turn after ~1.2 s of quiet, and the server transcribes it.
// - Either way the recording is uploaded once as proof for the entry.
import { api } from './api.js';
import { lang, speechCode } from './i18n.js';

const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let engines = { wispr: {}, sarvam: {} };
let current = null;          // { stop() } of the running capture
// Android Chrome's recogniser gives up silently when a recorder holds the mic too,
// so there the recogniser listens alone (proof is recorded with a cloud key).
let recordOK = !/Android/i.test(navigator.userAgent);
let audioEl = null;

export function configure(cfg) { engines = cfg.engines || engines; }
export const canListen = () => Boolean(SR) || cloudListen();
const cloudListen = () => Boolean(engines.wispr?.listen || engines.sarvam?.listen) && Boolean(navigator.mediaDevices);
const code = speechCode;
const RUPEES = { hi: 'रुपये', en: 'rupees', mr: 'रुपये', gu: 'રૂપિયા', bn: 'টাকা', kn: 'ರೂಪಾಯಿ' };

export function stop() {
  if (current) current.stop();
  current = null;
  stopSpeaking();
}

// ---- capture one utterance ----------------------------------------------------
// onLevel(0..1) is called about 30 times a second with how loud the voice is,
// so the listening screen can show the shopkeeper that the phone hears him.
export async function capture({ onInterim = () => {}, onLevel = () => {}, timeoutMs = 8000 } = {}) {
  stopSpeaking();
  if (cloudListen()) {
    try { return await captureCloud({ onInterim, onLevel, timeoutMs }); } catch (err) { console.warn('cloud listening failed', err); }
  }
  if (!SR) throw Object.assign(new Error('no-recogniser'), { code: 'no_mic' });
  return captureBrowser({ onInterim, onLevel, timeoutMs });
}

// A loudness meter on a mic stream; returns a function that stops it.
function meter(stream, onLevel) {
  try {
    const ctx = new AudioContext();
    const an = ctx.createAnalyser();
    an.fftSize = 512;
    ctx.createMediaStreamSource(stream).connect(an);
    const buf = new Float32Array(an.fftSize);
    let raf = 0, level = 0;
    const tick = () => {
      an.getFloatTimeDomainData(buf);
      const rms = Math.sqrt(buf.reduce((s, v) => s + v * v, 0) / buf.length);
      level = Math.max(Math.min(1, rms * 8), level * 0.85);   // quick to rise, slow to fall
      onLevel(level);
      raf = requestAnimationFrame(tick);
    };
    tick();
    return () => { cancelAnimationFrame(raf); onLevel(0); ctx.close().catch(() => {}); };
  } catch { return () => {}; }
}

// Fast path: the recogniser starts at once (the recorder starts beside it, not
// before it), the turn ends ~0.8 s after the last word, and the recording is
// handed back as a promise that uploads while the app is already answering.
function captureBrowser({ onInterim, onLevel, timeoutMs }) {
  return new Promise((resolve, reject) => {
    const recording = recordOK;
    const recP = recording ? startRecorder(onLevel).catch(() => null) : Promise.resolve(null);
    const r = new SR();
    r.lang = code();
    r.interimResults = true;
    r.maxAlternatives = 3;
    r.continuous = false;
    let finalText = '', alts = [], heardAny = false, done = false, lastResult = 0, shown = '';
    const timer = setTimeout(() => { if (!heardAny) r.abort(); }, timeoutMs);
    // Don't wait for the recogniser's own long silence timeout: once words have
    // stopped changing for 0.8 s, the sentence is over.
    const quiet = setInterval(() => {
      if (shown && performance.now() - lastResult > 800) { try { r.stop(); } catch { /* stopped */ } }
    }, 150);
    const finish = (err) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      clearInterval(quiet);
      const text = (finalText || shown).trim();
      const audio = recP.then((rec) => (rec ? rec.finish(Boolean(text)) : null)).catch(() => null);
      if (!text && recording) recordOK = false;     // nothing came back while recording too: listen alone from now on
      if (err && !text) { audio.then(() => {}); return reject(err); }
      resolve({ text, alternatives: alts, audio, heardAny });
    };
    r.onresult = (ev) => {
      heardAny = true;
      // Rebuilt from all results every time: Android Chrome re-sends earlier
      // results (sometimes the whole sentence again), and appending them
      // turned one entry into two.
      const finals = [], interims = [];
      for (const res of ev.results) {
        (res.isFinal ? finals : interims).push(res[0].transcript);
        if (res.isFinal) alts = Array.from(res).slice(1).map((a) => a.transcript);
      }
      finalText = undouble(mergeResults(finals));
      shown = undouble(mergeResults([...finals, ...interims]));
      lastResult = performance.now();
      onInterim(shown);
    };
    r.onerror = (ev) => {
      if (ev.error === 'audio-capture') recordOK = false;          // recorder and recogniser fought over the mic
      if (ev.error === 'no-speech' || ev.error === 'aborted') return finish();
      finish(Object.assign(new Error(ev.error), { code: ev.error === 'not-allowed' ? 'mic_denied' : ev.error }));
    };
    r.onend = () => finish();
    current = { stop: () => { try { r.stop(); } catch { /* already stopped */ } } };
    try { r.start(); } catch (err) { finish(err); }
  });
}

// MediaRecorder alongside the recogniser: the voice kept as proof.
async function startRecorder(onLevel = () => {}) {
  if (!window.MediaRecorder || !navigator.mediaDevices) return null;
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { noiseSuppression: true, echoCancellation: true } });
  const stopMeter = meter(stream, onLevel);
  const mr = new MediaRecorder(stream);
  const chunks = [];
  mr.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  mr.start();
  return {
    finish: (keep) => new Promise((resolve) => {
      mr.onstop = async () => {
        stopMeter();
        stream.getTracks().forEach((t) => t.stop());
        if (!keep || !chunks.length) return resolve(null);
        resolve(await upload(new Blob(chunks, { type: mr.mimeType || 'audio/webm' })));
      };
      try { mr.stop(); } catch { resolve(null); }
    }),
  };
}

async function upload(blob) {
  try {
    const fd = new FormData();
    fd.append('file', blob, 'proof.webm');
    return (await api('/api/audio', { method: 'POST', body: fd })).id;
  } catch { return null; }
}

// ---- cloud listening: record, stop on quiet, send WAV to the server -------------
async function captureCloud({ onInterim, onLevel, timeoutMs }) {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { noiseSuppression: true, echoCancellation: true, channelCount: 1 } });
  const ctx = new AudioContext();
  const src = ctx.createMediaStreamSource(stream);
  const proc = ctx.createScriptProcessor(4096, 1, 1);
  const samples = [];
  let spoke = false, quietSince = performance.now(), started = performance.now(), stopped = false, floor = 0.01;
  await new Promise((resolve) => {
    proc.onaudioprocess = (e) => {
      if (stopped) return;
      const data = e.inputBuffer.getChannelData(0);
      samples.push(new Float32Array(data));
      const rms = Math.sqrt(data.reduce((s, v) => s + v * v, 0) / data.length);
      const now = performance.now();
      onLevel(Math.min(1, rms * 8));
      if (rms > Math.max(0.02, floor * 3)) { spoke = true; quietSince = now; onInterim('…'); }
      else if (!spoke) floor = Math.max(0.004, floor * 0.95 + rms * 0.05);    // the shop's own noise level
      if (!spoke && samples.length > 8) samples.shift();                       // keep ~0.7 s before the first word
      if ((spoke && now - quietSince > 1200) || (!spoke && now - started > timeoutMs) || now - started > 20000) {
        stopped = true; resolve();
      }
    };
    current = { stop: () => { stopped = true; resolve(); } };
    src.connect(proc); proc.connect(ctx.destination);
  });
  onLevel(0);
  proc.disconnect(); src.disconnect(); stream.getTracks().forEach((t) => t.stop());
  const rate = ctx.sampleRate;
  await ctx.close();
  if (!spoke) return { text: '', alternatives: [], audio: Promise.resolve(null) };
  const wav = toWav16k(samples, rate);
  const fd = new FormData();
  fd.append('file', wav, 'speech.wav');
  const res = await api(`/api/stt?lang=${lang}`, { method: 'POST', body: fd });
  return { text: res.text || '', alternatives: [], audio: res.text ? upload(wav) : Promise.resolve(null), engine: res.engine };
}

function toWav16k(chunks, rate) {
  const all = new Float32Array(chunks.reduce((n, c) => n + c.length, 0));
  let off = 0;
  for (const c of chunks) { all.set(c, off); off += c.length; }
  const ratio = rate / 16000, len = Math.floor(all.length / ratio);
  const buf = new DataView(new ArrayBuffer(44 + len * 2));
  const w = (o, s) => [...s].forEach((ch, i) => buf.setUint8(o + i, ch.charCodeAt(0)));
  w(0, 'RIFF'); buf.setUint32(4, 36 + len * 2, true); w(8, 'WAVE'); w(12, 'fmt ');
  buf.setUint32(16, 16, true); buf.setUint16(20, 1, true); buf.setUint16(22, 1, true);
  buf.setUint32(24, 16000, true); buf.setUint32(28, 32000, true); buf.setUint16(32, 2, true); buf.setUint16(34, 16, true);
  w(36, 'data'); buf.setUint32(40, len * 2, true);
  for (let i = 0; i < len; i++) {
    const v = Math.max(-1, Math.min(1, all[Math.floor(i * ratio)]));
    buf.setInt16(44 + i * 2, v < 0 ? v * 0x8000 : v * 0x7fff, true);
  }
  return new Blob([buf], { type: 'audio/wav' });
}

// ---- speaking -----------------------------------------------------------------------
// Only the newest sentence may sound. Sarvam's audio arrives after a network wait: a
// sentence that was replaced (or stopped) during that wait must stay silent, or two
// voices play over each other.
let speakNo = 0, endSpeech = null;

export async function speak(text) {
  stopSpeaking();
  const my = ++speakNo;
  lastSaid = text;
  const spoken = text.replace(/₹\s?([\d,.-]+)/g, `$1 ${RUPEES[lang]}`);
  if (engines.sarvam?.speak) {
    try {
      const res = await api(`/api/tts?lang=${lang}`, { method: 'POST', body: { text: spoken }, raw: true });
      const blob = await res.blob();
      if (my !== speakNo) return;              // a newer sentence (or stop) came while this one downloaded
      const el = audioEl = new Audio(URL.createObjectURL(blob));
      await new Promise((resolve) => {
        endSpeech = resolve;                   // stopSpeaking() ends the wait too
        el.onended = resolve; el.onerror = resolve; el.play().catch(resolve);
      });
      URL.revokeObjectURL(el.src);
      if (my === speakNo) await pause(200);
      return;
    } catch { /* fall back to the phone's voice */ }
    if (my !== speakNo) return;
  }
  if (!window.speechSynthesis) return;
  if (speechSynthesis.speaking || speechSynthesis.pending) await pause(120);   // let cancel() settle
  await new Promise((resolve) => {
    const u = new SpeechSynthesisUtterance(spoken);
    u.lang = code();
    const voice = speechSynthesis.getVoices().find((v) => v.lang === code()) ||
      speechSynthesis.getVoices().find((v) => v.lang.startsWith(lang));
    if (voice) u.voice = voice;
    u.rate = 1.12;                             // shop pace: quick but clear
    const started = performance.now();
    const expected = Math.min(12000, 600 + spoken.length * 58);   // a rough length of this sentence
    let begun = false, done = false;
    const finish = () => { if (!done) { done = true; resolve(); } };
    u.onstart = () => { begun = true; };
    // Some phones fire "end" at once (before any sound) after a cancel(): don't
    // believe an end that came before "start", wait for the sentence instead.
    u.onend = () => (begun ? finish() : setTimeout(finish, Math.max(0, expected - (performance.now() - started))));
    u.onerror = finish;
    setTimeout(finish, expected + 4000);   // never hang the conversation on a silent voice
    speechSynthesis.speak(u);
  });
  await pause(200);                        // the speaker's last syllable, before the mic opens
}

export function stopSpeaking() {
  if (window.speechSynthesis && (speechSynthesis.speaking || speechSynthesis.pending)) speechSynthesis.cancel();
  if (audioEl) { audioEl.pause(); audioEl = null; }
  speakNo++;                                   // a sentence still downloading will not play
  if (endSpeech) { endSpeech(); endSpeech = null; }
}

const pause = (ms) => new Promise((r) => setTimeout(r, ms));

// ---- one sentence, once ---------------------------------------------------------------
let lastSaid = '';
const norm = (s) => s.toLowerCase().replace(/[^\p{L}\p{M}\p{N}\s]/gu, ' ').split(/\s+/).filter(Boolean);

// Recogniser results: drop a result that repeats (or is contained in) an earlier one.
export function mergeResults(parts) {
  const out = [];
  for (const p of parts.map((x) => x.trim()).filter(Boolean)) {
    const prev = out[out.length - 1];
    if (prev && norm(prev).join(' ').includes(norm(p).join(' '))) continue;      // repeated piece
    if (prev && norm(p).join(' ').startsWith(norm(prev).join(' '))) { out[out.length - 1] = p; continue; }   // grew
    out.push(p);
  }
  return out.join(' ');
}

// "sharma ji 340 udhaar sharma ji 340 udhaar" -> once.
export function undouble(text) {
  const w = text.trim().split(/\s+/);
  if (w.length >= 2 && w.length % 2 === 0) {
    const half = w.length / 2;
    if (norm(w.slice(0, half).join(' ')).join(' ') === norm(w.slice(half).join(' ')).join(' ')) return w.slice(0, half).join(' ');
  }
  return text.trim();
}

// Did the mic just hear the app's own voice? Only a long stretch of the app's
// own sentence counts: a short real answer like "गली 4 वाले" is in the question too.
export function isEcho(heard) {
  const h = norm(heard).join(' '), said = norm(lastSaid);
  const n = norm(heard).length;
  return n >= Math.max(5, Math.ceil(said.length / 2)) && said.join(' ').includes(h);
}

// ---- hands-free: no tap, voice activity detection (VAD) -------------------------------
// The mic stays open while the Counter is shown. A small VAD learns the shop's
// background level and only counts sound well above it as speech; a sentence is
// passed on only if the VAD heard speech while it was said. With a cloud key the
// VAD itself cuts the sentence (1.2 s of quiet) from a recording that started
// before the first word; without one the phone's recogniser cuts it and we keep
// a recording from the moment speech began, as proof. "Khata…" at the start is
// allowed but not needed.
const WAKE = /^(?:khata|khaata|खाता|ખાતા|খাতা|ಖಾತಾ|ಖಾತೆ)[\s,.]*/i;
let hf = null;

function vad(stream, onLevel) {
  const ctx = new AudioContext();
  const an = ctx.createAnalyser();
  an.fftSize = 512;
  ctx.createMediaStreamSource(stream).connect(an);
  const buf = new Float32Array(an.fftSize);
  const st = { floor: 0.01, above: 0, lastVoice: 0, speaking: false, onStart: () => {}, raf: 0 };
  let prev = performance.now();
  const tick = () => {
    an.getFloatTimeDomainData(buf);
    const rms = Math.sqrt(buf.reduce((s, v) => s + v * v, 0) / buf.length);
    const now = performance.now(), dt = now - prev;
    prev = now;
    const threshold = Math.max(0.015, st.floor * 3);
    if (rms > threshold) {
      st.above += dt;
      st.lastVoice = now;
      if (!st.speaking && st.above > 150) { st.speaking = true; st.onStart(); }   // 150 ms of voice = speech
    } else {
      st.above = 0;
      if (st.speaking && now - st.lastVoice > 900) st.speaking = false;
      st.floor = Math.max(0.004, st.floor * 0.98 + rms * 0.02);                  // learn the shop's noise
    }
    onLevel(Math.min(1, rms * 8));
    st.raf = requestAnimationFrame(tick);
  };
  tick();
  return {
    state: st,
    heardSpeech: (ms) => performance.now() - st.lastVoice < ms,
    stop: () => { cancelAnimationFrame(st.raf); onLevel(0); ctx.close().catch(() => {}); },
  };
}

export function startHandsFree({ onUtterance, onLevel = () => {} }) {
  if (hf) return true;
  if (cloudListen()) { hf = { on: true }; cloudLoop(hf, onUtterance, onLevel); return true; }
  if (!SR) return false;
  hf = { on: true };
  browserLoop(hf, onUtterance, onLevel);
  return true;
}

export function stopHandsFree() {
  const h = hf;
  hf = null;
  if (!h) return;
  h.on = false;
  try { h.rec?.abort(); } catch { /* not running */ }
  h.vad?.stop();
  try { if (h.mr?.state === 'recording') h.mr.stop(); } catch { /* stopped */ }
  h.stream?.getTracks().forEach((t) => t.stop());
  if (h.cloud) current?.stop();
}
export const stopWake = stopHandsFree;
export const handsFreeOn = () => Boolean(hf);

async function browserLoop(h, onUtterance, onLevel) {
  if (recordOK && navigator.mediaDevices) {
    try {
      h.stream = await navigator.mediaDevices.getUserMedia({ audio: { noiseSuppression: true, echoCancellation: true } });
      h.vad = vad(h.stream, onLevel);
      h.vad.state.onStart = () => startProof(h);
    } catch { /* recogniser alone */ }
  }
  if (!h.on) return stopHandsFree();
  const r = new SR();
  r.lang = code(); r.continuous = true; r.interimResults = true; r.maxAlternatives = 3;
  r.onresult = async (ev) => {
    const res = ev.results[ev.results.length - 1];
    if (!res.isFinal) return;
    const text = undouble(res[0].transcript).replace(WAKE, '').trim();
    const alternatives = Array.from(res).slice(1).map((a) => a.transcript.replace(WAKE, ''));
    if (!text || (h.vad && !h.vad.heardSpeech(5000))) return;        // no real speech: a TV, a far voice
    if (isEcho(text)) return;
    if (h.on) onUtterance({ text, alternatives, audio: endProof(h) });
  };
  r.onerror = (ev) => {
    if (ev.error === 'audio-capture' && h.stream) {                     // phone can't share the mic: recogniser only
      recordOK = false;
      h.vad?.stop(); h.vad = null;
      h.stream.getTracks().forEach((t) => t.stop()); h.stream = null;
    }
    if (ev.error === 'not-allowed') stopHandsFree();
  };
  r.onend = () => { if (h.on && hf === h) setTimeout(() => { if (h.on) try { r.start(); } catch { /* running */ } }, 250); };
  h.rec = r;
  try { r.start(); } catch { /* already running */ }
}

function startProof(h) {
  if (!h.stream || !window.MediaRecorder || h.mr?.state === 'recording') return;
  h.chunks = [];
  h.mr = new MediaRecorder(h.stream);
  h.mr.ondataavailable = (e) => e.data.size && h.chunks.push(e.data);
  h.mr.start();
  clearTimeout(h.proofTimer);
  h.proofTimer = setTimeout(() => { try { h.mr.stop(); } catch { /* stopped */ } }, 20000);   // nothing came of it
}

function endProof(h) {
  const mr = h.mr;
  if (!mr || mr.state !== 'recording') return Promise.resolve(null);
  clearTimeout(h.proofTimer);
  return new Promise((resolve) => {
    mr.onstop = async () => resolve(h.chunks.length ? await upload(new Blob(h.chunks, { type: mr.mimeType || 'audio/webm' })) : null);
    try { mr.stop(); } catch { resolve(null); }
  });
}

async function cloudLoop(h, onUtterance, onLevel) {
  h.cloud = true;
  while (h.on && hf === h) {
    try {
      const r = await captureCloud({ onInterim: () => {}, onLevel, timeoutMs: 60000 });
      if (h.on && r.text && !isEcho(r.text)) onUtterance({ ...r, text: r.text.replace(WAKE, '').trim() });
      if (r.text) return;                       // the conversation takes the mic; hands-free restarts after it
    } catch { stopHandsFree(); return; }
  }
}
