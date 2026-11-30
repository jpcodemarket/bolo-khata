// One customer's page: what they owe, since when, and every entry with its voice
// (▶), the words heard, corrections made during the read-back, and reversals.
import { api, day, esc, rupees, time } from './api.js';
import { item, lang, tr } from './i18n.js';

let player = null;

export async function showCustomer(id, { back, say, toast }) {
  const root = document.getElementById('view-customer');
  root.innerHTML = '';
  const d = await api(`/api/customers/${id}?lang=${lang}`);
  const c = d.customer;
  const meta = [c.phone_masked, c.consent_at ? tr('msg_consent') : tr('msg_no')].filter(Boolean).join(' · ');
  root.innerHTML = `
    <div class="back-row"><button class="btn icon-btn" data-back aria-label="${tr('back')}">‹</button>
      <div><h2 class="hd" style="font-size:24px">${esc(c.name)}${c.tag ? ' · ' + esc(c.tag) : ''}</h2>
      <div class="muted small">${esc(meta)}</div></div></div>
    <div class="card bal-card"><div><div class="label">${tr(c.balance < 0 ? 'to_give' : 'due')}</div><div class="big ${c.balance < 0 ? 'owe' : ''}">₹${rupees(Math.abs(c.balance))}</div>
      ${d.due_label ? `<div class="small due-line ${d.days_left < 0 ? 'late' : ''}">⏳ ${esc(tr('due_chip', { date: d.due_label }))} · ${d.days_left === 0 ? tr('rem_today') : d.days_left > 0 ? tr(d.days_left === 1 ? 'rem_left1' : 'rem_left', { n: d.days_left }) : tr(d.days_left === -1 ? 'rem_late1' : 'rem_late', { n: -d.days_left })}</div>` : ''}
      ${d.oldest_label ? `<div class="muted small">${tr('oldest')}: ${esc(d.oldest_label)}</div>` : ''}</div>
      <div class="acts"><button class="btn saffron" data-remind>${tr('remind')}</button>
      <button class="btn" data-statement>${tr('full')}</button></div></div>
    <div class="card list-card"><div class="list-head"><b class="hd">${tr('every_entry')}</b></div>
      ${d.entries.map(entryLine).join('')}</div>
    <p class="hint-line">${tr('kept_note')}</p>`;
  root.querySelector('[data-back]').onclick = back;
  root.querySelector('[data-remind]').onclick = () => say(tr('remind_say', { who: c.name + (c.tag ? ' ' + c.tag : '') }));
  root.querySelector('[data-statement]').onclick = async () => {
    const res = await api(`/api/customers/${id}/statement`, { raw: true });
    const text = await res.text();
    const r = await api(`/api/customers/${id}/reminder?lang=${lang}`);
    const url = r.whatsapp.replace(/text=.*/, 'text=' + encodeURIComponent(text));
    window.open(url, '_blank', 'noopener');
    toast(tr('statement_sent'));
  };
  root.onclick = (e) => {
    const p = e.target.closest('[data-play]');
    if (!p) return;
    if (player) player.pause();
    player = new Audio(`/api/audio/${p.dataset.play}`);
    player.play().catch(() => toast('▶ ✕'));
  };
}

function entryLine(e) {
  const fixed = (e.edits || []).find((x) => x.action.endsWith('corrected'));
  const sign = e.delta > 0 ? '+' : '−';
  const cls = e.type === 'reversal' ? 'muted' : e.delta < 0 ? 'green' : 'red';
  const what = e.items?.length ? e.items.map((i) => item(i.name)).join(', ') : e.method ? tr(e.method) : '';
  let title = `${day(e.created_at, lang)} · ${time(e.created_at)} · ${tr(e.type)}${what ? ' · ' + esc(what) : ''}`;
  let sub = e.spoken ? `"${esc(e.spoken)}"` : '';
  if (e.type === 'opening') sub = tr('paper');
  if (e.type === 'reversal') title = `${day(e.created_at, lang)} · ${tr('reversal')} (#${e.reverses})`;
  return `<div class="entry ${fixed ? 'fixed' : ''} ${e.reversed_by ? 'rev' : ''}">
    <button class="play" ${e.audio_id ? `data-play="${esc(e.audio_id)}" aria-label="▶"` : `disabled aria-label="${tr('no_audio')}"`}>▶</button>
    <div style="flex:1;min-width:0"><b class="hd">${e.reversed_by ? `<s>${title}</s>` : title}</b>
      <div class="quote">${sub}</div>
      ${fixed ? `<div class="fixnote">${tr('fixed')}: ${tr('heard_then')} ${esc(fixed.from_val)} → ${esc(fixed.to_val)}</div>` : ''}
      ${e.reversed_by ? `<div class="fixnote">${tr('reversed')} · ${tr('kept_history')}</div>` : ''}</div>
    <span class="amt ${cls}">${e.type === 'reversal' ? '±' : sign}${rupees(e.amount)}</span></div>`;
}
