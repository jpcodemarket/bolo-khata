// One render function per conversation screen. The server reply says which
// screen and gives its data; buttons call `act(choice)` so every step can also
// be done by tapping (for noisy shops and the "three misses" fallback).
import { esc, rupees, time, day } from './api.js';
import { item, lang, tr } from './i18n.js';

// The seven kinds, by which way the balance moves: + they owe more, - they owe less.
export const TO_THEM = ['credit', 'lent', 'paid', 'repaid_by_me'];
export const FROM_THEM = ['payment', 'repaid_to_me', 'borrowed'];
const minus = (type) => FROM_THEM.includes(type);
const dirTag = (type) => `<span class="tag ${minus(type) ? 'payment' : type === 'reversal' ? 'reversal' : 'credit'}">${tr(type)}</span>`;
// A balance as the khata says it: "₹1,275" they owe you, or "देना ₹500" you owe them.
export const due = (b) => (b < 0 ? `<span class="owe">${tr('to_give')} ₹${rupees(-b)}</span>` : `₹${rupees(b)}`);
const quote = (s) => `<p class="said">"${esc(s)}"</p>`;

// Listening: a red "recording" dot, the words as they arrive, and a big
// saffron block whose bars move with the shopkeeper's actual voice (--l, 0..1,
// set by talk.js from the mic). Tapping the block stops listening early.
const BARS = [0.35, 0.6, 0.85, 1, 0.85, 0.6, 0.35];

export const heardHtml = (heard, interim = true) => heard
  ? `<span class="${interim ? 'interim' : ''}">"${esc(heard)}"</span>`
  : `<span class="muted">${tr('hint')}</span>`;

export function listening(heard = '', interim = true) {
  return `<div class="listen-head ${interim ? '' : 'busy'}"><span class="rec-dot" aria-hidden="true"></span>
      <h2 class="ask hd">${tr(interim ? 'listening' : 'thinking')}</h2></div>
    <p class="said">${tr(interim ? 'keep_talking' : 'checking')}</p>
    <div class="card heard-card"><div class="label">${tr('you_said')}</div>
      <div class="heard" id="heard" aria-live="polite">${heardHtml(heard, interim)}</div></div>
    <button class="live-mic ${interim ? 'quiet' : 'busy'}" data-stop aria-label="${tr(interim ? 'stop_listening' : 'thinking')}" ${interim ? '' : 'disabled'}>
      ${BARS.map((k, i) => `<i style="--k:${k};--i:${i}"></i>`).join('')}</button>
    <p class="hint-line center">${tr(interim ? 'auto_stop' : 'only_haan')}</p>`;
}

export function render(reply) {
  const fn = SCREENS[reply.screen] || SCREENS.message;
  return fn(reply.data || {}, reply);
}

const SCREENS = {
  which(d, r) {
    const cards = (d.candidates || []).map((c, i) => `
      <button class="opt ${i === 0 ? 'first' : ''}" data-choice="${c.id}">
        <span class="n">${i + 1}</span>
        <span><b>${esc(c.name)}${c.tag ? ' · ' + esc(c.tag) : ''}</b>
        <span class="muted small">${tr('due')} ₹${rupees(c.balance)}${c.last ? ` · ${day(c.last.created_at, lang)}, ${tr(c.last.type)} ₹${rupees(c.last.amount)}` : ''}</span></span>
      </button>`).join('');
    const isNew = (d.candidates || []).length ? `<button class="opt dashed" data-choice="new"><span class="n">+</span>
      <span><b>${tr('new_customer')}${d.new_name ? ': ' + esc(d.new_name) : ''}</b></span></button>` : '';
    const first = (d.candidates || [])[0];
    const title = first ? tr('which_name', { name: esc(first.name) }) : tr('which');
    return `<h2 class="ask hd">${title}</h2>${quote(r.say)}${cards}${isNew}
      <p class="hint-line">${tr('say_number')}</p>`;
  },

  newcustomer(d, r) {
    const consent = r.expect === 'yes_no';
    return `<h2 class="ask hd">${tr('new_customer')}: ${esc(d.name)}</h2>${quote(r.say)}
      ${consent ? `<div class="yesno"><button class="btn primary" data-choice="yes">${tr('yes_send')}</button>
        <button class="btn" data-choice="no">${tr('no')}</button></div>`
      : `<div class="yesno"><button class="btn" data-choice="skip">${tr('skip')}</button>
        <button class="btn danger" data-choice="no">${tr('no')}</button></div>`}`;
  },

  readback(d, r) {
    if (!d.customer) return SCREENS.message(d, r);
    const type = d.direction || 'credit';
    const head = `<div><b class="hd" style="font-size:22px">${esc(d.customer.name)}</b>
      ${d.customer.tag ? `<div class="muted">${esc(d.customer.tag)}</div>` : ''}
      ${d.date ? `<div class="date-chip">📅 ${esc(d.date)}</div>` : ''}
      ${d.due ? `<div class="date-chip due">⏳ ${esc(tr('due_chip', { date: d.due }))}</div>` : ''}
      ${d.note ? `<div class="note-line">“${esc(d.note)}”</div>` : ''}
      ${d.ai ? `<div class="ai-chip" title="${esc(tr('ai_badge_tip'))}">✨ ${tr('ai_badge')}</div>` : ''}</div>
      ${d.direction ? `<span class="stamp-tag ${minus(type) ? 'payment' : 'credit'}">${tr(type)}</span>` : ''}`;
    if (d.amount == null) {
      return `<h2 class="ask hd">${esc(r.say)}</h2><div class="card rb">${head}
        <div class="money ${type}">₹ ?</div>${items(d.items)}</div>`;
    }
    const digits = (d.digits || []).map((x, i) => `<span style="animation-delay:${i * 0.18}s">${esc(x)}</span>`).join('');
    const sign = minus(type) ? '−' : '+';
    const edits = (d.edits || []).map((e) => `<div class="fixnote">${tr('heard_then')} ${esc(e[1])} → ${esc(e[2])}</div>`).join('');
    return `<h2 class="ask hd">${d.large ? '⚠ ' : ''}${tr('ok_q')}</h2>${quote(r.say)}
      <div class="card rb">${head}
        <div class="money ${type}">₹${rupees(d.amount)}</div>
        <div class="words">${esc(d.words || '')}</div>
        <div class="digits ${type}">${digits}</div>${edits}
        ${items(d.items)}
        <div class="line total"><span>${tr('before')} ${due(d.before)} ${sign} ₹${rupees(d.amount)}</span><span>= ${due(d.after)}</span></div>
      </div>
      <div class="yesno"><button class="btn primary" data-choice="yes">${tr('yes_write')}</button>
        <button class="btn" data-choice="no">${tr('no')}</button></div>
      <p class="hint-line">${tr('yes_hint')}</p>`;
  },

  choice(d, r) {
    const opts = (d.options || []).map((o) => `<button class="opt" data-choice="${o.value}">
        <b class="hd">${rupees(o.value)}</b><span class="muted">${esc(o.words)} · ${o.digits.join('-')}</span></button>`).join('');
    return `<div class="band"><div class="hd"><b>${esc(d.customer?.name || '')}</b></div>
      <div class="fixnote">${tr(d.reason === 'items' ? 'items_sum' : 'which_amount')}</div>
      <h2 class="ask hd center">${esc(r.say)}</h2><div class="choice">${opts}</div></div>
      <p class="note">${tr('asked_twice')}</p>`;
  },

  // Which kind? If the words said which way the money went ("diye" / "mile"), only that side is offered.
  direction(d, r) {
    const btn = (k) => `<button class="kind" data-choice="${k}">${tr('k_' + k)}</button>`;
    const col = (side) => `<div class="kind-col ${side}"><b class="hd">${tr(side === 'to' ? 'group_to' : 'group_from')}</b>
      ${(side === 'to' ? TO_THEM : FROM_THEM).map(btn).join('')}</div>`;
    const one = d.side === 'to' || d.side === 'from';
    return `<h2 class="ask hd">${tr('udhaar_or_jama')}</h2>${quote(r.say)}
      <div class="kinds ${one ? 'one' : ''}">${one ? col(d.side) : col('to') + col('from')}</div>
      ${one ? `<button class="link-btn" data-show-all>${tr('show_all_kinds')}</button>` : ''}`;
  },

  // A loan: when will it come back? Buttons for the usual answers, or say it.
  due(d, r) {
    const b = (v, k) => `<button class="kind" data-choice="${v}">${tr(k)}</button>`;
    const loan = ['credit', 'lent', 'borrowed'].includes(d.kind);
    return `<h2 class="ask hd">${tr(d.kind === 'borrowed' ? 'due_head_me' : loan ? 'due_head' : 'due_when')}</h2>${quote(r.say)}
      <div class="due-btns">${b('d7', 'due_7')}${b('d15', 'due_15')}${b('d30', 'due_30')}${b('d90', 'due_90')}${b('skip', 'due_skip')}</div>`;
  },

  saved(d, r) {
    const e = d.entry, c = d.customer, rc = d.receipt || {};
    const when = `${day(e.created_at, lang)} · ${time(e.created_at)}`;
    const consent = rc.consent_at && rc.phone;
    return `<div class="saved-stamp"><div><span style="font-size:34px">✓</span><b>${tr('written')}</b><small>${esc(when)}</small></div></div>
      <h3 class="hd center" style="font-size:22px">${esc(c.name)}${c.tag ? ' (' + esc(c.tag) + ')' : ''} · ₹${rupees(e.amount)} ${tr(e.type)}</h3>
      <p class="center muted">${tr('new_total')} ${due(c.balance)}</p>
      <div class="badges">${e.audio_id ? `<span class="badge">${tr('voice_kept')}</span>` : ''}<span class="badge">${tr('by_haan')}</span></div>
      ${['credit', 'payment'].includes(e.type) ? `<div class="card" style="padding:14px">
        <b class="hd">${tr('receipt')}${consent ? ` · ${day(rc.consent_at, lang)} ${tr('consent_on')}` : ''}</b>
        <div class="msg">${esc(rc.text)}</div>
        ${consent ? `<div class="two"><a class="btn primary center" href="${esc(rc.whatsapp)}" target="_blank" rel="noopener">${tr('whatsapp')}</a>
          <a class="btn center" href="${esc(rc.sms)}">${tr('sms')}</a></div>
          <p class="muted small">${tr('from_phone')}</p>` : `<p class="muted small">${tr('no_consent')}</p>`}
      </div>` : ''}
      <button class="btn wide danger" style="margin-top:16px;font-size:18px" data-undo="${e.id}">↶ ${tr('undo')} · <span id="undo-left">10</span>s</button>`;
  },

  balance(d, r) {
    const c = d.customer;
    return `<div class="back-row"><div><h2 class="hd" style="font-size:26px">${esc(c.name)}${c.tag ? ' · ' + esc(c.tag) : ''}</h2></div></div>
      ${quote(r.say)}
      <div class="card bal-card"><div><div class="label">${tr(c.balance < 0 ? 'to_give' : 'due')}</div><div class="big ${c.balance < 0 ? 'owe' : ''}">₹${rupees(Math.abs(c.balance))}</div>
        ${d.oldest_label ? `<div class="muted small">${tr('oldest')}: ${esc(d.oldest_label)} · ${d.days} ${tr('days')}</div>` : ''}</div>
        <div class="acts"><button class="btn saffron" data-say="${esc(tr('remind_say', { who: c.name + (c.tag ? ' ' + c.tag : '') }))}">${tr('remind')}</button>
        <button class="btn" data-open-customer="${c.id}">${tr('full')}</button></div></div>
      <div class="card list-card">${(d.last || []).map(entryRow).join('')}</div>`;
  },

  reminder(d, r) {
    const m = d.message || {}, c = d.customer;
    return `<h2 class="ask hd">${tr('send_q')}</h2>${quote(r.say)}
      <div class="card" style="padding:14px"><div class="msg" style="margin-top:0">${esc(m.text).replace(esc(m.upi || '§'), '')}
        ${m.upi ? `<div style="margin-top:8px"><a class="tag payment" href="${esc(m.upi)}">🔗 ${tr('upi_pay', { x: rupees(c.balance) })}</a></div>` : ''}</div>
        ${m.qr ? `<div class="qr">${m.qr}<div><b class="hd">${tr('upi_qr')}</b><div class="muted small">${esc(m.upi_id)}</div></div></div>` : ''}
      </div>
      ${m.consent_at ? `<p class="note">✓ ${esc(c.name)} · ${day(m.consent_at, lang)} ${tr('consent_on')}. ${tr('from_phone')}</p>` : `<p class="note">${tr('no_consent')}</p>`}
      ${d.sent ? `<div class="two"><a class="btn primary center" href="${esc(m.whatsapp)}" target="_blank" rel="noopener">${tr('whatsapp')}</a><a class="btn center" href="${esc(m.sms)}">${tr('sms')}</a></div>`
      : `<div class="yesno"><button class="btn primary" data-choice="yes">${tr('yes_send')}</button><button class="btn" data-choice="no">${tr('dont_send')}</button></div>`}`;
  },

  undo(d, r) {
    return `<h2 class="ask hd">${tr('remove_q')}</h2>${quote(r.say)}
      <div class="card list-card">${entryRow(d.entry)}</div><p class="note">${tr('remove_note')}</p>
      <div class="yesno"><button class="btn primary" data-choice="yes">${tr('yes_remove')}</button><button class="btn" data-choice="no">${tr('no')}</button></div>`;
  },

  summary(d, r) {
    const s = d.stats;
    const over = (d.overdue || []).map((c) => `<div class="row"><div class="who"><b>${esc(c.name)}${c.tag ? ' · ' + esc(c.tag) : ''}</b></div>
      <span class="muted small">${c.days} ${tr('days')}</span><span class="amt red">${rupees(c.balance)}</span></div>`).join('');
    return `<h2 class="ask hd">${tr('today_hisab')}</h2>${quote(r.say)}
      <div class="card stats" style="grid-template-columns:1fr 1fr;text-align:left;padding:14px">
        <div><div class="label">${tr('credit_given')}</div><div class="num red" style="font-size:30px">₹${rupees(s.credit)}</div><div class="muted small">${s.credit_count} ${tr('entries')}</div></div>
        <div style="padding-left:14px"><div class="label">${tr('received')}</div><div class="num green" style="font-size:30px">₹${rupees(s.payment)}</div><div class="muted small">${s.payment_count} ${tr('payments')} · ${s.payment_upi} UPI</div></div></div>
      ${s.paid_out || s.borrowed ? `<div class="card stats" style="grid-template-columns:1fr 1fr;text-align:left;padding:14px;margin-top:12px">
        <div><div class="label">${tr('paid_out_today')}</div><div class="num" style="font-size:24px">₹${rupees(s.paid_out)}</div></div>
        <div style="padding-left:14px"><div class="label">${tr('borrowed_today')}</div><div class="num owe" style="font-size:24px">₹${rupees(s.borrowed)}</div></div></div>` : ''}
      <div class="dark-card"><b class="hd">${tr('all_due')}</b><span class="num hd">₹${rupees(s.outstanding)}</span></div>
      ${s.payable ? `<p class="center owe hd">${tr('you_owe', { x: rupees(s.payable) })}</p>` : ''}
      ${over ? `<div class="over"><h4>${tr('over30')} · ${d.overdue.length}</h4>${over}</div>` : ''}
      ${s.corrected ? `<p class="note">↺ ${s.corrected} ${tr('fixed')}</p>` : ''}`;
  },

  message(d, r) {
    return `<h2 class="ask hd" style="font-size:26px">${esc(r.say)}</h2>${d.parked ? `<p class="said">"${esc(d.parked)}"</p>` : ''}
      ${d.entry ? `<div class="card list-card">${entryRow(d.entry)}</div>` : ''}`;
  },
};
SCREENS.counter = SCREENS.message;
SCREENS.error = SCREENS.message;

function items(list = []) {
  return list.map((i) => `<div class="line"><span>${esc(item(i.name))} ${esc(i.qty || '')}</span><span class="muted">${i.price ? '₹' + rupees(i.price) : tr('items')}</span></div>`).join('');
}

// "आज", "कल" or "28 नव॰": every row says which day, not only the time.
export function dayWord(iso) {
  const d = new Date(iso), t = new Date();
  const y = new Date(t); y.setDate(t.getDate() - 1);
  if (d.toDateString() === t.toDateString()) return tr('today_word');
  if (d.toDateString() === y.toDateString()) return tr('yesterday_word');
  return day(iso, lang);
}

export function entryRow(e) {
  if (!e) return '';
  const sign = e.delta > 0 ? '+' : e.delta < 0 ? '−' : '';
  const what = e.items?.length ? e.items.map((i) => item(i.name)).join(', ') : (e.method ? tr(e.method) : '');
  return `<div class="row"><div class="who"><b>${esc(e.customer_name)}${e.customer_tag ? ' · ' + esc(e.customer_tag) : ''}</b>
    <div class="sub">${dayWord(e.created_at)} · ${time(e.created_at)}${what ? ' · ' + esc(what) : ''}</div>
    ${e.note && e.note !== 'kaagaz register se' ? `<div class="note-line">“${esc(e.note)}”</div>` : ''}</div>
    ${dirTag(e.reversed_by ? 'reversal' : e.type)}<span class="amt ${e.type === 'reversal' ? 'muted' : e.delta < 0 ? 'green' : 'red'}">${sign}${rupees(e.amount)}</span></div>`;
}

export function batchBar(batch) {
  if (!batch) return '';
  const done = batch.done.map((x) => `<span class="badge done">✓ ${esc(x.name)} ${rupees(x.amount)}</span>`).join('');
  return `<div class="batch"><span class="badge">${tr('of', { i: Math.min(batch.current, batch.total), n: batch.total })}</span>${done}</div>`;
}
