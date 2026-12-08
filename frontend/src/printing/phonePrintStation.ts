/**
 * Print for phones (light box V2, Bill 2026-12-08): a phone cannot reach a print server (it listens only on its own
 * computer), so a desk computer prints for the phones. With this on, any open Dash tab on that computer asks Dash every
 * few seconds, takes the tags phones sent to it, prints them the way this computer prints any price tag, and reports
 * back. The choice and the computer's key live in this browser, like every other printing choice.
 */
import { finishPrintJob, printHeartbeat, type DeskPrintJob } from '../api/lightbox.api';
import { printProcessingLabelsStaggered } from '../pages/inventory/processing/printProcessingLabel';
import { localPrintService } from '../services/localPrintService';
import { apiErrorMessage } from '../utils/apiError';

export interface PhoneStationPrefs {
  on: boolean;
  /** What phones see in their printer list. */
  name: string;
  /** This computer's print key (made the first time it is turned on). */
  key: string;
}

export const PHONE_STATION_KEY = 'phone_print_station';
export const PHONE_STATION_EVENT = 'eco-phone-print-station';
export const TICK_MS = 2000;

const DEFAULT_NAME = 'Processing desk';

export function readPhoneStation(): PhoneStationPrefs {
  let saved: Partial<PhoneStationPrefs> = {};
  try {
    saved = JSON.parse(localStorage.getItem(PHONE_STATION_KEY) ?? '{}') ?? {};
  } catch {
    saved = {};
  }
  return {
    on: saved.on === true,
    name: typeof saved.name === 'string' && saved.name.trim() ? saved.name.trim().slice(0, 60) : DEFAULT_NAME,
    key: typeof saved.key === 'string' ? saved.key : '',
  };
}

function newKey(): string {
  const raw = globalThis.crypto?.randomUUID?.() ?? `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
  return raw.slice(0, 40);
}

export function writePhoneStation(change: Partial<Omit<PhoneStationPrefs, 'key'>>): PhoneStationPrefs {
  const current = readPhoneStation();
  const next = { ...current, ...change, key: current.key || newKey() };
  try {
    localStorage.setItem(PHONE_STATION_KEY, JSON.stringify(next));
  } catch {
    // Storage blocked: this computer cannot print for phones.
  }
  window.dispatchEvent(new Event(PHONE_STATION_EVENT));
  return next;
}

/** How the last asks went, for the Printing screen. */
export interface PhoneStationStatus {
  state: 'off' | 'ok' | 'no_server' | 'error';
  lastAsk: number | null;
  printed: number;
  failed: number;
  error: string;
}

let status: PhoneStationStatus = { state: 'off', lastAsk: null, printed: 0, failed: 0, error: '' };
const listeners = new Set<() => void>();

export const getPhoneStationStatus = () => status;

export function subscribePhoneStation(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function setStatus(change: Partial<PhoneStationStatus>) {
  status = { ...status, ...change };
  listeners.forEach((listener) => listener());
}

let printerName: { name: string; at: number } | null = null;

async function labelPrinter(): Promise<string> {
  if (printerName && Date.now() - printerName.at < 60_000) return printerName.name;
  try {
    const settings = await localPrintService.getSettings();
    printerName = { name: settings.label_printer ?? '', at: Date.now() };
  } catch {
    printerName = { name: '', at: Date.now() };
  }
  return printerName.name;
}

async function printJob(job: DeskPrintJob): Promise<{ ok: boolean; error: string }> {
  try {
    const result = await printProcessingLabelsStaggered(job.labels);
    return result.failed === 0 && result.succeeded > 0
      ? { ok: true, error: '' }
      : { ok: false, error: 'The printer did not print it. Check the label printer.' };
  } catch (err) {
    return { ok: false, error: err instanceof Error ? err.message : 'The printer did not print it.' };
  }
}

let busy = false;

/** One round: say this computer is here, print what phones sent, report each job. Never two rounds at once. */
export async function stationTick(): Promise<void> {
  const prefs = readPhoneStation();
  if (!prefs.on || !prefs.key || busy) return;
  busy = true;
  try {
    const ready = await localPrintService.isAvailable();
    const printer = ready ? await labelPrinter() : '';
    const jobs = await printHeartbeat({ key: prefs.key, name: prefs.name, printer, ready });
    for (const job of jobs) {
      const { ok, error } = await printJob(job);
      try {
        await finishPrintJob(job.id, { key: prefs.key, ok, error });
      } catch {
        // Dash will call it failed after a while; the phone offers Print again.
      }
      setStatus(ok ? { printed: status.printed + 1 } : { failed: status.failed + 1, error });
    }
    setStatus({ state: ready ? 'ok' : 'no_server', lastAsk: Date.now(), ...(jobs.length ? {} : { error: '' }) });
  } catch (err) {
    setStatus({ state: 'error', error: apiErrorMessage(err, 'Dash did not answer.') });
  } finally {
    busy = false;
  }
}

/**
 * A steady tick that keeps going in a background tab: a browser slows a hidden tab's own timers to once a minute,
 * but not a worker's, so the worker ticks and the page asks on each tick.
 */
export function startTicker(onTick: () => void, ms: number = TICK_MS): () => void {
  try {
    const source = `setInterval(function () { postMessage(0); }, ${ms});`;
    const url = URL.createObjectURL(new Blob([source], { type: 'text/javascript' }));
    const worker = new Worker(url);
    worker.onmessage = () => onTick();
    return () => {
      worker.terminate();
      URL.revokeObjectURL(url);
    };
  } catch {
    const timer = window.setInterval(onTick, ms);
    return () => window.clearInterval(timer);
  }
}

export function markStationOff() {
  setStatus({ state: 'off', lastAsk: null, error: '' });
}
