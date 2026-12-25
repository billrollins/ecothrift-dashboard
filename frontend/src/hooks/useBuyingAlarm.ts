/**
 * The five-minute alarm (Bill bids at the very end): on whatever page of Dash he is, a sound and a browser notification
 * five minutes before one of his lots ends, and `onRing` (the bell opens its panel). Each lot rings once, in one tab.
 */
import { useEffect, useRef } from 'react';
import { endsAt, usd } from '../pages/buying/auctions/lots';
import type { BuyingNags } from '../types/buying.types';
import { formatCurrencyWhole } from '../utils/format';

export const ALARM_LEAD_MS = 5 * 60_000;
/** A late bid moves the end a few minutes at a time: that is the same ending, not a new one. */
const SAME_ENDING_MS = 60 * 60_000;
export const ALARM_KEY = 'buying_alarms';

type EndingLot = BuyingNags['ending'][number];

/** True for the first tab that asks about this ending; the claim is shared by every tab of this browser. */
export function claimAlarm(id: number, endMs: number, now: number): boolean {
  try {
    const rung = JSON.parse(localStorage.getItem(ALARM_KEY) ?? '{}') as Record<string, number>;
    if (rung[id] != null && Math.abs(rung[id] - endMs) < SAME_ENDING_MS) return false;
    const keep = Object.entries(rung).filter(([, end]) => end > now - 24 * SAME_ENDING_MS);
    localStorage.setItem(ALARM_KEY, JSON.stringify({ ...Object.fromEntries(keep), [id]: endMs }));
  } catch {
    // Storage blocked or unreadable: better to ring in two tabs than in none.
  }
  return true;
}

/** The browser mutes a tab he has not clicked in, so that one asks this much later: one with sound rings when there is one. */
export const MUTE_WAIT_MS = 3_000;

/** Two tabs whose timers go off in the same instant could both make the claim, so only one at a time may ask. */
function inOneTab(id: number, ring: () => void): void {
  const ask = () => {
    if (!navigator.locks) { ring(); return; }
    void navigator.locks.request(`buying-alarm-${id}`, { ifAvailable: true }, async (lock) => {
      if (!lock) return;
      ring();
      await new Promise((resolve) => { window.setTimeout(resolve, 5_000); });
    }).catch(() => undefined);
  };
  if (navigator.userActivation?.hasBeenActive === false) window.setTimeout(ask, MUTE_WAIT_MS);
  else ask();
}

/** Three rising double beeps, made here: no sound file to load. */
export function playAlarm(): void {
  try {
    const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!Ctor) return;
    const ctx = new Ctor();
    [0, 0.18, 0.6, 0.78, 1.2, 1.38].forEach((at, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      const start = ctx.currentTime + at;
      osc.frequency.value = i % 2 ? 1175 : 880;
      gain.gain.setValueAtTime(0.0001, start);
      gain.gain.exponentialRampToValueAtTime(0.35, start + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.15);
      osc.connect(gain).connect(ctx.destination);
      osc.start(start);
      osc.stop(start + 0.17);
    });
    window.setTimeout(() => void ctx.close(), 2500);
  } catch {
    // No sound on this device; the notification and the bell still say it.
  }
}

/** Call from a click (Watch, a max): browsers only ask for permission then. */
export function allowAlarm(): void {
  try {
    if ('Notification' in window && Notification.permission === 'default') void Notification.requestPermission();
  } catch {
    // Not offered here (some phones): the sound and the bell still work.
  }
}

/** "$4,525 under your max", "$200 over the max", "~$11k under the max" when our max is a guess, "No max yet". */
export function roomText(lot: Pick<EndingLot, 'room' | 'max_is_buyer' | 'rough'>): string {
  if (lot.room == null) return 'No max yet';
  const whose = lot.max_is_buyer ? 'your max' : 'the max';
  return `${usd(Math.abs(lot.room), lot.rough)} ${lot.room < 0 ? 'over' : 'under'} ${whose}`;
}

/** "Ends 2:48 PM": the notification stays up until he answers it, so it says when, not how long. */
export const endsText = (lot: Pick<EndingLot, 'end_time'>): string => `Ends ${endsAt(lot.end_time, Date.now())}`;

function notify(lot: EndingLot, open: () => void): void {
  try {
    if (!('Notification' in window) || Notification.permission !== 'granted') return;
    const note = new Notification(`${endsText(lot)}: ${lot.marketplace} · ${lot.title}`, {
      body: `Now ${lot.current_price == null ? 'no bids' : formatCurrencyWhole(lot.current_price)} · ${roomText(lot)}`,
      tag: `lot-${lot.id}`,
      requireInteraction: true,
    });
    note.onclick = () => {
      window.focus();
      note.close();
      open();
    };
  } catch {
    // Android wants a service worker for this; the sound and the bell still work.
  }
}

export function useBuyingAlarm(nags: BuyingNags, onRing: (lot: EndingLot) => void, onOpen: (id: number) => void): void {
  const act = useRef({ onRing, onOpen });
  act.current = { onRing, onOpen };
  useEffect(() => {
    const timers = nags.ending.map((lot) => {
      const end = Date.parse(lot.end_time ?? '');
      if (Number.isNaN(end)) return 0;
      return window.setTimeout(() => inOneTab(lot.id, () => {
        const now = Date.now();
        if (now >= end || !claimAlarm(lot.id, end, now)) return;
        playAlarm();
        notify(lot, () => act.current.onOpen(lot.id));
        act.current.onRing(lot);
      }), Math.max(end - ALARM_LEAD_MS - Date.now(), 0));
    });
    return () => timers.forEach((id) => window.clearTimeout(id));
  }, [nags]);
}
