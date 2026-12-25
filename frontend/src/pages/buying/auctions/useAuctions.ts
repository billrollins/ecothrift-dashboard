/** The Auctions page's data: the list, one lot, his marks, the daily round. */
import { createElement, Fragment, useCallback, useEffect, useRef, useState } from 'react';
import { Button } from '@mui/material';
import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import {
  deleteLotManifest, fetchDailyBuying, fetchLiveLots, fetchLotDetail, fetchLotNow, patchLotMarks, postFreightQuote, postManifestRequest, startDailyBuying,
} from '../../../api/buying.api';
import type { DailyBuying, LiveLots, Lot, LotDetail, LotMarks } from '../../../types/buying.types';
import { onBstockLogin } from '../../routines/runners/bstockHandoff';
import { Cross } from './bits';
import { phaseOf, withMarks, words } from './lots';

const LOTS_KEY = ['buying', 'live-lots'] as const;
const DAILY_KEY = ['buying', 'daily'] as const;
const MARKS_KEY = ['buying', 'lot-marks'] as const;
const lotKey = (id: number | null) => ['buying', 'lot', id] as const;
const MINUTE_MS = 60_000;
/** The window reads the price on opening, then every minute while the lot ends within this. */
const WATCH_MS = 30 * MINUTE_MS;
/** Past the end: a look right after it (a late bid moves it), then this often until B-Stock says closed. */
const AFTER_END_MS = 2_500;
const CHECK_MS = 15_000;

export const errorText = (err: unknown, fallback: string): string =>
  (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? fallback;

/** Dash did not answer (his network, a restart), so the same thing sent again may well go through. */
function noAnswer(err: unknown): boolean {
  const status = (err as { response?: { status?: number } })?.response?.status;
  return status == null || status >= 500;
}

const stamp = (at: string | null): number => (at ? Date.parse(at) : 0);

/** The time now, moving every `everyMs`. */
export function useNow(everyMs: number): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), everyMs);
    return () => window.clearInterval(timer);
  }, [everyMs]);
  return now;
}

/** Keeps the phone's screen lit while a lot is about to close. */
export function useAwake(on: boolean): void {
  useEffect(() => {
    if (!on || !navigator.wakeLock) return undefined;
    let lock: WakeLockSentinel | null = null;
    let gone = false;
    const ask = () => {
      if (document.visibilityState !== 'visible') return;
      navigator.wakeLock.request('screen').then((got) => { if (gone) void got.release(); else lock = got; }).catch(() => undefined);
    };
    ask();
    document.addEventListener('visibilitychange', ask);
    return () => {
      gone = true;
      document.removeEventListener('visibilitychange', ask);
      void lock?.release();
    };
  }, [on]);
}

export function useLiveLots() {
  return useQuery({
    queryKey: LOTS_KEY, queryFn: fetchLiveLots, staleTime: 10_000,
    refetchInterval: (q) => (q.state.data?.lots.some((lot) => phaseOf(lot, Date.now()) === 'checking') ? CHECK_MS : MINUTE_MS),
  });
}

/** One row everywhere it is held: the list and its own window. */
function patchLot(client: QueryClient, id: number, change: (lot: Lot) => Lot): void {
  const each = (lots: Lot[]) => lots.map((lot) => (lot.id === id ? change(lot) : lot));
  client.setQueryData<LiveLots>(LOTS_KEY, (d) => d && { ...d, lots: each(d.lots), ended: each(d.ended) });
  client.setQueryData<LotDetail>(lotKey(id), (d) => d && { ...d, lot: change(d.lot) });
}

/** `row` = the same lot in the list, which is read every minute. */
export function useLot(id: number | null, row?: Lot) {
  const client = useQueryClient();
  const query = useQuery({
    queryKey: lotKey(id),
    queryFn: () => fetchLotDetail(id as number),
    enabled: id != null,
    staleTime: 60_000,
    // While it does not load, while Dash prices its lines, or gets the manifest he asked for.
    refetchInterval: (q) => (q.state.status === 'error' ? CHECK_MS : q.state.data?.pricing ? 3_000 : ['requested', 'pulling'].includes(q.state.data?.lot.manifest ?? '') ? 10_000 : false),
  });
  const held = query.data;
  // Read whole again when it was priced after its lines were read, or when the list knows more: its manifest, a later end,
  // a newer price. Once for each thing the list says.
  const behind = !held ? '' : !held.lot.rough && !held.summary ? 'lines'
    : row && (row.ends !== held.lot.ends || row.rough !== held.lot.rough || stamp(row.seen) > stamp(held.lot.seen)) ? `${row.seen} ${row.ends} ${row.rough}` : '';
  useEffect(() => {
    if (behind) void client.invalidateQueries({ queryKey: lotKey(id) });
  }, [client, behind, id]);
  const live = query.data?.live ?? false;
  const ends = query.data?.lot.ends ?? null;
  useEffect(() => {
    if (id == null || !live) return undefined;
    let gone = false;
    let timer = 0;
    const left = () => (ends == null ? Infinity : Date.parse(ends) - Date.now());
    const read = async () => {
      try {
        const now = await fetchLotNow(id);
        if (gone) return;
        client.setQueryData<LotDetail>(lotKey(id), (d) => d && { ...d, ...now });
        // The list keeps `short`, which only the whole page knows.
        client.setQueryData<LiveLots>(LOTS_KEY, (d) => d && {
          ...d, lots: d.lots.map((lot) => (lot.id === id ? { ...now.lot, short: lot.short } : lot)),
        });
      } catch {
        // The stored price stays, with its age.
      }
    };
    const again = () => {
      if (left() < WATCH_MS && document.visibilityState === 'visible') void read();
    };
    const wait = () => {
      timer = window.setTimeout(() => { again(); wait(); }, left() > 0 ? Math.min(MINUTE_MS, left() + AFTER_END_MS) : CHECK_MS);
    };
    void read();
    wait();
    document.addEventListener('visibilitychange', again); // back from B-Stock's tab: at once
    return () => {
      gone = true;
      window.clearTimeout(timer);
      document.removeEventListener('visibilitychange', again);
    };
  }, [client, id, live, ends]);
  return query;
}

export type Mark = (lot: Lot, marks: LotMarks) => void;

interface Sent { lot: Lot; marks: LotMarks }

/** One box of one lot: his max, his note, the freight. */
const boxOf = ({ lot, marks }: Sent): string => `not-saved ${lot.id} ${Object.keys(marks).join()}`;

/** His marks answer at once and come back if the server says no. No answer is asked again twice, then he can. */
export function useMark(): Mark {
  const client = useQueryClient();
  const { enqueueSnackbar, closeSnackbar } = useSnackbar();
  const again = useRef<(sent: Sent) => void>(() => undefined);
  /** Of each box: the last thing he sent, and the lot as Dash last had it. */
  const newest = useRef(new Map<string, Sent>());
  const saved = useRef(new Map<string, Lot>());
  const { mutate } = useMutation({
    mutationKey: MARKS_KEY,
    scope: { id: 'lot-marks' }, // one after another, so a number sent again never lands on a newer one
    mutationFn: ({ lot, marks }: Sent) => patchLotMarks(lot.id, marks),
    retry: (count, err) => count < 2 && noAnswer(err),
    retryDelay: 2_000,
    onMutate: (sent) => {
      const box = boxOf(sent);
      newest.current.set(box, sent);
      if (!saved.current.has(box)) saved.current.set(box, sent.lot);
      patchLot(client, sent.lot.id, (row) => withMarks(row, sent.marks));
    },
    onSuccess: (_done, sent) => {
      saved.current.delete(boxOf(sent));
      closeSnackbar(boxOf(sent));
    },
    onError: (err, sent) => {
      const box = boxOf(sent);
      if (newest.current.get(box) !== sent) return; // he has sent a newer one, and that one counts
      const lot = saved.current.get(box) ?? sent.lot;
      patchLot(client, lot.id, (row) => ({
        ...row, my_max: lot.my_max, passed: lot.passed, mine: lot.mine, notes: lot.notes,
        freight: lot.freight, freight_basis: lot.freight_basis, result: lot.result,
      }));
      if (!noAnswer(err)) enqueueSnackbar(errorText(err, 'Not saved'), { variant: 'error' });
      else {
        // It stays until he answers it: what he typed is only here.
        enqueueSnackbar(`Not saved: ${words(lot)}`, {
          key: box, variant: 'error',
          action: (key) => createElement(
            Fragment, null,
            createElement(Button, { color: 'inherit', size: 'small', onClick: () => { closeSnackbar(key); again.current(newest.current.get(box) ?? sent); } }, 'Try again'),
            createElement(Button, { color: 'inherit', size: 'small', 'aria-label': 'Dismiss', sx: { minWidth: 32 }, onClick: () => closeSnackbar(key) }, createElement(Cross, { size: 12 })),
          ),
        });
      }
    },
    onSettled: () => {
      if (client.isMutating({ mutationKey: MARKS_KEY }) > 1) return; // the last one reads it all, with every mark in it
      void client.invalidateQueries({ queryKey: LOTS_KEY });
      void client.invalidateQueries({ queryKey: ['buying', 'lot'] });
      void client.invalidateQueries({ queryKey: ['buying', 'nags'] });
    },
  });
  again.current = mutate;
  return (lot, marks) => mutate({ lot, marks });
}

/** A wrong file's lines come off: the lot is priced from its title again, and is in line for the right one. */
export function useRemoveManifest() {
  const refresh = useRefreshLots();
  const { enqueueSnackbar } = useSnackbar();
  return useMutation({
    mutationFn: deleteLotManifest,
    onSuccess: (_none, id) => refresh(id),
    onError: (err) => enqueueSnackbar(errorText(err, 'Not removed. Try again.'), { variant: 'error' }),
  });
}

/** B-Stock's own freight quote, in place of the estimate. */
export function useFreightQuote() {
  const refresh = useRefreshLots();
  const { enqueueSnackbar } = useSnackbar();
  return useMutation({
    mutationFn: postFreightQuote,
    onSuccess: (_none, id) => refresh(id),
    onError: (err) => enqueueSnackbar(errorText(err, 'No quote. Try again.'), { variant: 'info', autoHideDuration: 8000 }),
  });
}

/** Get manifest: Dash downloads it with his B-Stock login, now or when the next login comes. */
export function useGetManifest() {
  const client = useQueryClient();
  const { enqueueSnackbar } = useSnackbar();
  return useMutation({
    mutationFn: (id: number) => postManifestRequest(id),
    onMutate: (id) => patchLot(client, id, (row) => ({ ...row, manifest: 'requested' })),
    onSuccess: (request) => {
      if (request?.note) enqueueSnackbar(request.note, { variant: 'info' });
    },
    onError: (err, id) => {
      patchLot(client, id, (row) => ({ ...row, manifest: 'none' }));
      enqueueSnackbar(errorText(err, 'Not requested. Try again.'), { variant: 'error' });
    },
  });
}

export function useDaily() {
  const client = useQueryClient();
  const query = useQuery({
    queryKey: DAILY_KEY,
    queryFn: fetchDailyBuying,
    staleTime: 10_000,
    refetchInterval: (q) => (q.state.data?.run?.running ? 4_000 : 60_000),
  });
  const done = query.data?.run?.finished_at ?? null;
  const [brought, setBrought] = useState('');
  // A finished round may have brought manifests, prices and new lots.
  useEffect(() => {
    if (done) void client.invalidateQueries({ queryKey: ['buying'], predicate: (q) => q.queryKey[1] !== 'daily' }).then(() => setBrought(done));
  }, [client, done]);
  useEffect(() => onBstockLogin(() => void client.invalidateQueries({ queryKey: DAILY_KEY })), [client]);
  /** `brought` = the finished round whose lots are on the page. */
  return { data: query.data, brought };
}

export function useRunDaily() {
  const client = useQueryClient();
  const { enqueueSnackbar } = useSnackbar();
  return useMutation({
    mutationFn: startDailyBuying,
    onSuccess: (data) => client.setQueryData<DailyBuying>(DAILY_KEY, data),
    onError: (err) => enqueueSnackbar(errorText(err, 'Not started. Try again.'), { variant: 'error' }),
  });
}

/** After a dropped manifest: the lot is being priced, and the list follows. */
export function useRefreshLots(): (id?: number) => void {
  const client = useQueryClient();
  return useCallback((id) => {
    void client.invalidateQueries({ queryKey: LOTS_KEY });
    if (id != null) void client.invalidateQueries({ queryKey: lotKey(id) });
  }, [client]);
}
