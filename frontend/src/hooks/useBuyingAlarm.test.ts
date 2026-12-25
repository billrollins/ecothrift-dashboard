import { renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { BuyingNags } from '../types/buying.types';
import { claimAlarm, endsText, MUTE_WAIT_MS, roomText, useBuyingAlarm } from './useBuyingAlarm';

const NOW = Date.parse('2026-12-28T20:00:00Z');
const at = (minutes: number) => new Date(NOW + minutes * 60_000).toISOString();
const ending = (id: number, minutes: number): BuyingNags['ending'][number] => ({
  id, title: 'Oral Care', marketplace: 'Costco', end_time: at(minutes), current_price: 1525, minutes_left: minutes,
  max_bid: 6050, max_is_buyer: true, room: 4525, rough: false, tone: 'amber',
});
const nags = (...lots: BuyingNags['ending']): BuyingNags => ({ ending: lots, buy_now: [], unrecorded: [], count: lots.length, tone: 'amber' });

describe('useBuyingAlarm', () => {
  const notes: { title: string; body?: string; onclick?: () => void; close: () => void }[] = [];
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(NOW);
    localStorage.clear();
    notes.length = 0;
    class FakeNotification {
      static permission = 'granted';
      static requestPermission = vi.fn();
      onclick?: () => void;
      close = vi.fn();
      constructor(public title: string, options?: { body?: string }) {
        this.body = options?.body;
        notes.push(this);
      }
      body?: string;
    }
    vi.stubGlobal('Notification', FakeNotification);
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('rings once, five minutes before the end, and a late bid that moves the end does not ring it again', () => {
    const ring = vi.fn();
    const open = vi.fn();
    const { rerender } = renderHook(({ data }) => useBuyingAlarm(data, ring, open), { initialProps: { data: nags(ending(7, 30)) } });
    vi.advanceTimersByTime(24 * 60_000);
    expect(ring).not.toHaveBeenCalled();
    vi.advanceTimersByTime(61_000);
    expect(ring).toHaveBeenCalledTimes(1);
    expect(notes).toHaveLength(1);
    expect(endsText(ending(7, 30))).toMatch(/^Ends \d+:30 [AP]M$/); // when, not how long: it stays up
    expect(notes[0]).toMatchObject({ title: `${endsText(ending(7, 30))}: Costco · Oral Care`, body: 'Now $1,525 · $4,525 under your max' });
    notes[0].onclick?.();
    expect(open).toHaveBeenCalledWith(7);
    rerender({ data: nags(ending(7, 33)) });
    vi.advanceTimersByTime(10 * 60_000);
    expect(ring).toHaveBeenCalledTimes(1);
  });

  it('rings at once for a lot already inside its last five minutes, never for one that ended', () => {
    const ring = vi.fn();
    renderHook(() => useBuyingAlarm(nags(ending(1, 3), ending(2, -1)), ring, vi.fn()));
    vi.advanceTimersByTime(1);
    expect(ring.mock.calls.map(([lot]) => lot.id)).toEqual([1]);
  });

  it('leaves the ringing to the other tab when both go off in the same instant', async () => {
    const ring = vi.fn();
    const request = vi.fn(async (_name: string, _options: object, done: (lock: object | null) => unknown) => done(null)); // the other tab holds it
    Object.defineProperty(navigator, 'locks', { configurable: true, value: { request } });
    renderHook(() => useBuyingAlarm(nags(ending(1, 3)), ring, vi.fn()));
    await vi.advanceTimersByTimeAsync(1);
    expect(request).toHaveBeenCalledTimes(1);
    expect(ring).not.toHaveBeenCalled();
    request.mockImplementation(async (_name, _options, done) => { void done({}); });
    renderHook(() => useBuyingAlarm(nags(ending(2, 3)), ring, vi.fn()));
    await vi.advanceTimersByTimeAsync(1);
    expect(ring.mock.calls.map(([lot]) => lot.id)).toEqual([2]);
    Reflect.deleteProperty(navigator, 'locks');
  });

  it('lets a tab with sound go first: one he has not clicked in is mute', async () => {
    const ring = vi.fn();
    const active = { hasBeenActive: false };
    Object.defineProperty(navigator, 'userActivation', { configurable: true, value: active });
    renderHook(() => useBuyingAlarm(nags(ending(1, 3), ending(2, 3)), ring, vi.fn()));
    await vi.advanceTimersByTimeAsync(MUTE_WAIT_MS - 100);
    expect(ring).not.toHaveBeenCalled();
    claimAlarm(1, Date.parse(at(3)), Date.now()); // the tab with sound rang for this one
    await vi.advanceTimersByTimeAsync(200);
    expect(ring.mock.calls.map(([lot]) => lot.id)).toEqual([2]); // no other tab did for this one: better mute than nothing
    active.hasBeenActive = true;
    renderHook(() => useBuyingAlarm(nags(ending(3, 3)), ring, vi.fn()));
    await vi.advanceTimersByTimeAsync(1);
    expect(ring.mock.calls.map(([lot]) => lot.id)).toEqual([2, 3]);
    Reflect.deleteProperty(navigator, 'userActivation');
  });

  it('gives an ending to the first tab that asks', () => {
    expect(claimAlarm(1, NOW, NOW)).toBe(true);
    expect(claimAlarm(1, NOW + 180_000, NOW)).toBe(false);
    expect(claimAlarm(1, NOW + 26 * 3_600_000, NOW)).toBe(true); // the same lot listed again
    expect(claimAlarm(2, NOW, NOW)).toBe(true);
  });

  it('says how far the price is from the max', () => {
    expect(roomText({ room: 200, max_is_buyer: true, rough: false })).toBe('$200 under your max');
    expect(roomText({ room: -200, max_is_buyer: false, rough: false })).toBe('$200 over the max');
    expect(roomText({ room: 10_992, max_is_buyer: false, rough: true })).toBe('~$11k under the max'); // no manifest: a guess
    expect(roomText({ room: null, max_is_buyer: false, rough: true })).toBe('No max yet');
  });
});
