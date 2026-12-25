/**
 * Buying > Auctions (rebuilt 2026-12-24 on Bill's order, "so that it's actually useful"): the live B-Stock lots with
 * what each sells for in our store, the most to bid, the chance that wins and what it leaves. A lot opens in a work
 * window with every manifest line. Dash prices (apps/buying/services); this page only shows, sorts and takes his marks.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Box, Button, Dialog, DialogContent, DialogTitle } from '@mui/material';
import { useSnackbar } from 'notistack';
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { dropManifest, fetchLotOfListing } from '../../../api/buying.api';
import { useAuth } from '../../../hooks/useAuth';
import { useIsMobileLayout } from '../../../hooks/useIsMobileLayout';
import type { Lot, ManifestDropLot } from '../../../types/buying.types';
import { markBstockRunnerOpen } from '../../routines/runners/bstockHandoff';
import { PhoneList, PhoneLot } from './LotPhone';
import LotTable from './LotTable';
import LotWindow, { tabOf, type Tab } from './LotWindow';
import { c } from './look';
import {
  endsAt, findListing, inView, listingId, loginMinutes, phaseOf, pickLots, readAt, SOONEST, sortLots, steady, usd, VIEWS, words, type Filters, type Sort, type View,
} from './lots';
import TopBar from './TopBar';
import { errorText, useDaily, useLiveLots, useMark, useNow, useRefreshLots, useRunDaily } from './useAuctions';

const BASE = '/buying/auctions';
const MAX_TABS = 6;
/** After this long without new lots, the list is built again from the next ones. */
const AWAY_MS = 5 * 60_000;
const NO_LOTS: Lot[] = [];
/** The step before this lot is the list, so closing it goes back there. */
const FROM_LIST = { list: true };

/** Goes up with the first lots read after a gap: a night away, a PC that slept, no network. Back at the tab they are read at once. */
function useReturns(readAgain: () => Promise<unknown>, builtAt: string | undefined): number {
  useEffect(() => {
    const onChange = () => { if (document.visibilityState === 'visible') void readAgain(); };
    document.addEventListener('visibilitychange', onChange);
    return () => document.removeEventListener('visibilitychange', onChange);
  }, [readAgain]);
  const at = builtAt ? Date.parse(builtAt) : 0;
  const [last, setLast] = useState({ at, returns: 0 });
  if (at <= last.at) return last.returns;
  const next = { at, returns: last.returns + (last.at > 0 && at - last.at > AWAY_MS ? 1 : 0) };
  setLast(next);
  return next.returns;
}

/** Rows keep their places while he reads (`steady`); a new `key` builds the list again. */
function useSteady(fresh: Lot[], all: Lot[], gone: number[] | undefined, key: string): Lot[] {
  const shown = useRef<{ key: string; lots: Lot[] }>({ key: '', lots: [] });
  return useMemo(() => {
    const lots = shown.current.key === key ? steady(shown.current.lots, fresh, all, gone) : fresh;
    shown.current = { key, lots };
    return lots;
  }, [fresh, all, gone, key]);
}

interface Choice { file: File; lots: ManifestDropLot[] }

/** B-Stock names the file after the lot: "BStock_<title>_Manifest (1).csv". */
const fileTitle = (file: File) => file.name.replace(/\.csv$/i, '').replace(/^BStock_/i, '').replace(/_Manifest(\s*\(\d+\))*$/i, '');

/** Manifest files, one after another: Dash finds each file's lot (`lot` = the one open, for a file that names none), or he picks it. */
function useDrops(openNow: { readonly current: number | null }, onLot: (id: number) => void) {
  const { enqueueSnackbar } = useSnackbar();
  const refresh = useRefreshLots();
  const [choices, setChoices] = useState<Choice[]>([]);
  const waiting = useRef(0);
  waiting.current = choices.length;
  const send = useCallback(async (files: File[], lot?: number) => {
    let only: number | null = null;
    const atList = openNow.current == null;
    for (const file of files) {
      try {
        const done = await dropManifest(file, lot);
        if (done.status === 'ok' && done.lot) {
          only = done.lot.id;
          refresh(done.lot.id);
          enqueueSnackbar(`${done.lot.seller} ${words(done.lot)}: ${done.lines.toLocaleString('en-US')} lines`, { variant: 'success' });
        } else if (done.status === 'choose') {
          setChoices((all) => [...all, { file, lots: done.choices }]);
        } else {
          enqueueSnackbar(`${fileTitle(file)}: ${done.detail || 'No lot in Dash fits this file.'}`, { variant: 'warning', autoHideDuration: 8000 });
        }
      } catch (err) {
        enqueueSnackbar(`${fileTitle(file)}: ${errorText(err, 'Not saved. Try again.')}`, { variant: 'error', autoHideDuration: 8000 });
      }
    }
    // Its lot opens when he is still at the list with nothing left to answer. In another lot he may be typing: there the toast says it is in.
    if (files.length === 1 && only != null && atList && openNow.current == null && !waiting.current) onLot(only);
  }, [enqueueSnackbar, onLot, openNow, refresh]);
  return { send, choice: choices[0] ?? null, done: () => setChoices((all) => all.slice(1)) };
}

/** A manifest dragged anywhere onto the page. */
function useFileDrag(onFiles: (files: File[]) => void): boolean {
  const [over, setOver] = useState(false);
  const take = useRef(onFiles);
  useEffect(() => { take.current = onFiles; }, [onFiles]);
  useEffect(() => {
    let depth = 0;
    const files = (e: DragEvent) => !!e.dataTransfer && [...e.dataTransfer.types].includes('Files');
    const enter = (e: DragEvent) => { if (files(e)) { e.preventDefault(); depth += 1; setOver(true); } };
    const move = (e: DragEvent) => { if (files(e)) e.preventDefault(); };
    const leave = (e: DragEvent) => { if (files(e)) { depth = Math.max(0, depth - 1); if (!depth) setOver(false); } };
    const drop = (e: DragEvent) => {
      if (!files(e)) return;
      e.preventDefault();
      depth = 0;
      setOver(false);
      take.current([...(e.dataTransfer?.files ?? [])]);
    };
    window.addEventListener('dragenter', enter);
    window.addEventListener('dragover', move);
    window.addEventListener('dragleave', leave);
    window.addEventListener('drop', drop);
    return () => {
      window.removeEventListener('dragenter', enter);
      window.removeEventListener('dragover', move);
      window.removeEventListener('dragleave', leave);
      window.removeEventListener('drop', drop);
    };
  }, []);
  return over;
}

/** The lots he opened, as tabs: the last few, each keeping its place. */
function useTabs() {
  const [tabs, setTabs] = useState<Tab[]>([]);
  const add = useCallback((tab: Tab) => setTabs((all) => {
    const old = all.find((t) => t.id === tab.id);
    if (!old) return [...all, tab].slice(-MAX_TABS);
    return old.name === tab.name && old.ends === tab.ends && old.closed === tab.closed && old.mine === tab.mine ? all : all.map((t) => (t === old ? tab : t));
  }), []);
  return { tabs, setTabs, add };
}

export default function AuctionsPage() {
  const phone = useIsMobileLayout();
  const navigate = useNavigate();
  const { state } = useLocation();
  const { enqueueSnackbar } = useSnackbar();
  const { user } = useAuth();
  const isOwner = !!user?.is_superuser;
  const { id: param } = useParams();
  const openId = param && /^\d+$/.test(param) ? Number(param) : null;
  const [query, setQuery] = useSearchParams();
  const view = VIEWS.find((v) => v === query.get('view')) ?? 'best';
  const search = view === 'best' ? '' : `?view=${view}`;

  const [picked, setPicked] = useState({ seller: '', category: '', text: '' });
  const [sort, setSort] = useState<Sort>(SOONEST);
  const { tabs, setTabs, add: addTab } = useTabs();
  const [lastOpen, setLastOpen] = useState<number | null>(openId);
  const now = useNow(15_000);

  const live = useLiveLots();
  const returns = useReturns(live.refetch, live.data?.generated_at);
  const daily = useDaily();
  const run = useRunDaily();
  const mark = useMark();
  const data = live.data;
  const filters: Filters = useMemo(() => ({ view, ...picked }), [view, picked]);

  const everything = useMemo(() => (data ? [...data.lots, ...data.ended] : NO_LOTS), [data]);
  const fresh = useMemo(() => sortLots(pickLots(data?.lots ?? NO_LOTS, filters), sort), [data, filters, sort]);
  const lots = useSteady(fresh, everything, data?.gone, [
    view, picked.seller, picked.category, picked.text, sort.key, sort.dir, returns, daily.brought, data ? 1 : 0,
  ].join('|'));
  const ended = useMemo(() => {
    const open = new Set(lots.map((lot) => lot.id));
    return pickLots(data?.ended ?? NO_LOTS, { ...filters, view: 'all' }).filter((lot) => !open.has(lot.id));
  }, [data, filters, lots]);
  const read = useMemo(() => readAt(data), [data]);
  const counts = useMemo(
    () => Object.fromEntries(VIEWS.map((v) => [v, (data?.lots ?? NO_LOTS).filter((lot) => inView(lot, v)).length])) as Record<View, number>,
    [data],
  );

  const linkOf = useCallback((id: number) => ({ to: `${BASE}/${id}${search}`, state: FROM_LIST }), [search]);
  // However many lots he looks at, the window is one step in the history: Back is the list, never a lot he closed.
  const open = useCallback((id: number) => navigate(linkOf(id).to, openId == null ? { state: FROM_LIST } : { state, replace: true }), [linkOf, navigate, openId, state]);
  const leaving = useRef(false);
  const openNow = useRef(openId);
  useEffect(() => {
    openNow.current = openId;
    leaving.current = false;
    return () => { openNow.current = -1; }; // he left the page: a file that lands now opens nothing
  }, [openId]);
  const close = useCallback(() => {
    if (leaving.current) return; // a second Esc would leave the page
    leaving.current = true;
    if ((state as typeof FROM_LIST | null)?.list) navigate(-1);
    else navigate(`${BASE}${search}`, { replace: true });
  }, [navigate, search, state]);
  const drops = useDrops(openNow, open);
  const dropped = drops.send;
  const dragging = useFileDrag((files) => void dropped(files, openId ?? undefined));

  const row = openId == null ? undefined : everything.find((lot) => lot.id === openId) ?? lots.find((lot) => lot.id === openId);
  const loggedIn = loginMinutes(daily.data, now) > 0;
  useEffect(() => { if (openId != null) setLastOpen(openId); }, [openId]);

  // Tells the tab where he taps the B-Stock bookmark to close itself: this page is already open.
  useEffect(() => {
    if (!isOwner) return undefined;
    markBstockRunnerOpen();
    const timer = window.setInterval(markBstockRunnerOpen, 10_000);
    return () => window.clearInterval(timer);
  }, [isOwner]);

  const onFilters = useCallback((next: Partial<Filters>) => {
    const { view: to, ...rest } = next;
    if (to) {
      setQuery(to === 'best' ? {} : { view: to }, { replace: true });
      if (to === 'mine' || view === 'mine') setSort(SOONEST); // Mine has its own columns
    }
    if (rest.text) {
      const listing = listingId(rest.text);
      if (listing) {
        const hit = findListing(data, listing);
        setPicked((all) => ({ ...all, text: '' }));
        if (hit) { open(hit.id); return; }
        // Not on the page: closed a while ago, or not one of the sellers' lots now. Dash may still have it.
        fetchLotOfListing(listing).then((id) => {
          if (id == null) enqueueSnackbar('That lot is not in Dash', { variant: 'info' });
          else if (openNow.current == null) open(id);
        }).catch((err: unknown) => enqueueSnackbar(errorText(err, 'Not found. Try again.'), { variant: 'error' }));
        return;
      }
    }
    if (Object.keys(rest).length) setPicked((all) => ({ ...all, ...rest }));
  }, [data, enqueueSnackbar, open, setQuery, view]);

  const order = useMemo(() => [...lots, ...(view === 'mine' ? ended : [])].map((lot) => lot.id), [lots, ended, view]);
  const at = openId == null ? -1 : order.indexOf(openId);
  const step = useCallback((by: 1 | -1) => { const next = order[at + by]; if (at >= 0 && next != null) open(next); }, [at, open, order]);
  const closeTab = (id: number) => {
    const i = tabs.findIndex((tab) => tab.id === id);
    const left = tabs.filter((tab) => tab.id !== id);
    setTabs(left);
    if (id !== openId) return;
    if (left.length) open(left[Math.max(0, i - 1)].id);
    else close();
  };

  // The list is read every minute, a tab he is not on is not: a late bid moves its end.
  // The open lot's tab says what its window says; the others follow the list.
  const freshTabs = useMemo(() => tabs.map((tab) => {
    const lot = tab.id === openId ? undefined : everything.find((x) => x.id === tab.id);
    return lot ? tabOf(lot) : tab;
  }), [everything, tabs, openId]);
  const failed = live.isError && !data;
  const shared = {
    data, daily: daily.data, filters, counts, onFilters, onFiles: (files: File[]) => void dropped(files), onRun: () => run.mutate(), isOwner, now,
  };

  return (
    <>
      {phone ? (
        <PhoneList {...shared} lots={lots} ended={ended} sort={sort} onSort={setSort} onOpen={open} onMark={mark} read={read} failed={failed} />
      ) : (
        <Box sx={{ flex: 1, minHeight: 0, p: '12px', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          <TopBar {...shared} />
          <LotTable
            key={view === 'mine' ? 'mine' : 'list'} view={view} lots={lots} ended={ended} sort={sort} onSort={setSort} onOpen={open} onMark={mark} linkOf={linkOf}
            lastOpen={lastOpen} now={now} read={read} loading={!data} failed={failed}
          />
        </Box>
      )}
      {openId != null && (phone ? (
        <PhoneLot
          key={openId} id={openId} row={row} next={at < 0 ? undefined : lots.slice(at + 1).find((lot) => !lot.passed && phaseOf(lot, now) !== 'closed')} onOpen={open} onClose={close} onMark={mark}
          onFiles={(files, lot) => void dropped(files, lot)} isOwner={isOwner} loggedIn={loggedIn}
        />
      ) : (
        <LotWindow
          id={openId} row={row} tabs={freshTabs} onTabOf={addTab} onTab={open} onCloseTab={closeTab} onStep={step} canStep={{ back: at > 0, next: at >= 0 && at < order.length - 1 }}
          onClose={close} onMark={mark} onFiles={(files, lot) => void dropped(files, lot)} isOwner={isOwner} loggedIn={loggedIn}
        />
      ))}
      {dragging && (
        <Box sx={{ position: 'fixed', inset: 0, zIndex: 2000, bgcolor: 'rgba(230,240,230,0.92)', display: 'grid', placeItems: 'center', fontSize: 26, fontWeight: 700, color: c.greenDark, pointerEvents: 'none' }}>
          Drop manifests
        </Box>
      )}
      <Dialog open={!!drops.choice} onClose={drops.done} fullWidth maxWidth="sm">
        <DialogTitle sx={{ fontSize: 17, fontWeight: 700 }}>Which lot is {drops.choice && fileTitle(drops.choice.file)}?</DialogTitle>
        <DialogContent sx={{ display: 'grid', gap: 1 }}>
          {drops.choice?.lots.map((lot) => (
            <Button
              key={lot.id} variant="outlined" sx={{ justifyContent: 'space-between', gap: 2, textAlign: 'left' }}
              onClick={() => { const { file } = drops.choice as Choice; drops.done(); void dropped([file], lot.id); }}
            >
              <span>{lot.seller} {words(lot)}</span><span style={{ whiteSpace: 'nowrap' }}>{usd(lot.retail)} · {endsAt(lot.ends, now)}</span>
            </Button>
          ))}
        </DialogContent>
      </Dialog>
    </>
  );
}
