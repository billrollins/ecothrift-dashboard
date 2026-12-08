import { useCallback, useEffect, useRef, useState } from 'react';
import { isAxiosError } from 'axios';
import { useQuery } from '@tanstack/react-query';
import {
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Menu,
  MenuItem,
  Stack,
  Typography,
} from '@mui/material';
import {
  addToLightBoxItem,
  answerLightBoxItem,
  dropLightBoxItem,
  fetchLightBoxItem,
  fetchPrintStations,
  printLightBoxItem,
  startLightBoxItem,
  type LightBoxCandidate,
  type LightBoxItem,
  type LightBoxKind,
  type PrintStationInfo,
  type RetailCheckAsk,
} from '../../../api/lightbox.api';
import { shrinkPhoto } from '../../../components/photos/photoFile';
import { apiErrorMessage } from '../../../utils/apiError';
import { skuFromScan } from '../../../utils/scanCode';
import { useLightBoxCamera } from './useLightBoxCamera';
import { WhichOneDialog } from './WhichOneDialog';

const POLL_MS = 700;

/** A key for one tap on Print (8 to 40 letters, digits and dashes). */
export function newPrintKey(): string {
  const random = globalThis.crypto?.randomUUID?.();
  return random ?? `p-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
}
const POLL_FOR_MS = 150_000;   // past the 2 minutes after which a tag no desk took fails
export const PRINTER_KEY = 'lightbox_printer';

/** A code worth keeping: a product barcode, a model number or our own tag. A box's QR to a web page is not. */
export function usableCode(raw: string): string {
  const text = skuFromScan(raw).trim();
  if (text.length < 4 || text.length > 40 || text.includes('://') || /^www\./i.test(text)) return '';
  const squeezed = text.replace(/[\s-]/g, '');
  return /^\d+$/.test(squeezed) ? squeezed : text;
}

/** What two readings of one code share: a camera reads the same UPC with or without its leading zero. */
export function codeKey(code: string): string {
  return /^\d+$/.test(code) ? code.replace(/^0+/, '') : code.toUpperCase();
}

/** The item still takes more evidence (a photo, codes): it has no answer yet. */
const OPEN_STATES = new Set(['collecting', 'thinking', 'pick', 'failed']);
export const isOpen = (item: LightBoxItem | null): item is LightBoxItem => !!item && OPEN_STATES.has(item.state);

const money = (value?: string | null) => (value ? `$${Number.parseFloat(value).toFixed(2)}` : '');

function where(row: LightBoxCandidate): string {
  if (row.kind === 'line') return `Line ${row.row_number ?? ''}`.trim();
  if (row.kind === 'product') return 'On file, not on this truck';
  return 'Not on the manifest';
}

const WHERE_WORDS: Record<string, string> = {
  'this truck': 'On this truck',
  catalog: 'On file',
  'an earlier truck': 'Earlier truck',
  'an outside barcode list': 'Outside list',
};

type Step = { key: string; text: string; tone: 'ok' | 'busy' | 'warn' | 'error' | 'plain' };

/** Every step the page took for this item, in order, so the person sees what it heard, read and did. */
export function itemSteps(item: LightBoxItem | null, busy: boolean): Step[] {
  if (!item) return [];
  const rows: Step[] = [];
  const steps = item.steps;
  if (item.codes.length) rows.push({ key: 'codes', text: `Codes: ${item.codes.join(', ')}`, tone: 'plain' });
  for (const [i, found] of (steps?.lookups ?? []).entries()) {
    rows.push({ key: `look-${i}`, text: `${WHERE_WORDS[found.where ?? ''] ?? found.where}: ${found.title ?? ''}`, tone: 'ok' });
  }
  if (item.photos.length) rows.push({ key: 'photos', text: `${item.photos.length} photo${item.photos.length === 1 ? '' : 's'}`, tone: 'plain' });
  if (steps?.read) rows.push({ key: 'read', text: `Read: ${[steps.read.brand, steps.read.title].filter(Boolean).join(' ')}`, tone: 'plain' });
  if (steps?.codes_read.length) rows.push({ key: 'codes-read', text: `Codes on the photo: ${steps.codes_read.join(', ')}`, tone: 'plain' });
  if (steps && steps.kind === 'ai' && steps.status === 'done') {
    const extra = [steps.second_look ? 'second look' : '', steps.seconds ? `${steps.seconds}s` : ''].filter(Boolean).join(' · ');
    rows.push({ key: 'compared', text: `Compared ${steps.candidates}${extra ? ` · ${extra}` : ''}`, tone: 'plain' });
  }
  if (item.state === 'thinking' || (busy && isOpen(item))) rows.push({ key: 'matching', text: 'Matching', tone: 'busy' });
  if (item.pick && (item.state === 'pick' || item.verdict)) {
    const how = item.pick.from === 'code' ? 'by code' : `by photo, ${item.pick.confidence || 'unsure'}`;
    rows.push({ key: 'pick', text: `Pick: ${where(item.pick)} (${how})${item.pick.reason ? `. ${item.pick.reason}` : ''}`, tone: 'plain' });
  }
  if (item.need && item.state === 'pick') rows.push({ key: 'need', text: `To be sure, show the ${item.need}`, tone: 'warn' });
  if (item.state === 'failed' && item.error) rows.push({ key: 'error', text: item.error, tone: 'error' });
  if (item.answer) rows.push({ key: 'answer', text: `Answer: ${where(item.answer)}`, tone: 'ok' });
  if (item.unit) rows.push({ key: 'unit', text: `Checked in ${item.unit.sku} at ${money(item.unit.price)}`, tone: 'ok' });
  if (item.job) {
    const job = item.job;
    rows.push(job.status === 'printed'
      ? { key: 'job', text: `Printed on ${job.station}`, tone: 'ok' }
      : job.status === 'failed'
        ? { key: 'job', text: job.error || 'It did not print.', tone: 'error' }
        : { key: 'job', text: `Printing on ${job.station}`, tone: 'busy' });
  }
  return rows;
}

const TONE: Record<Step['tone'], string> = {
  ok: 'success.main', busy: 'text.primary', warn: 'warning.main', error: 'error.main', plain: 'text.secondary',
};

function readPrinter(): number | null {
  const raw = Number(localStorage.getItem(PRINTER_KEY));
  return Number.isFinite(raw) && raw > 0 ? raw : null;
}

/** The printer this phone sends to: the one chosen here, else the only one online. */
export function choosePrinter(stations: PrintStationInfo[], chosen: number | null): PrintStationInfo | null {
  return stations.find((s) => s.id === chosen) ?? (stations.length === 1 ? stations[0] : null);
}

function AnswerCard({ row, from, unsure, price, onStartOver, canStartOver }: {
  row: LightBoxCandidate;
  from: string;
  /** A low-confidence photo pick: the chip says so in amber. */
  unsure: boolean;
  price: string;
  onStartOver: () => void;
  canStartOver: boolean;
}) {
  return (
    <Stack spacing={0.5} data-testid="lightbox-pick" sx={{ minWidth: 0, height: '100%' }}>
      <Stack direction="row" spacing={0.75} sx={{ alignItems: 'center', overflow: 'hidden', flexWrap: 'nowrap' }}>
        <Chip size="small" color={row.kind === 'line' ? 'primary' : 'default'} label={where(row)} sx={{ fontWeight: 700 }} />
        <Chip size="small" variant="outlined" color={unsure ? 'warning' : 'default'} label={from} data-testid="lightbox-from" />
        <Box sx={{ flex: 1 }} />
        <Button size="small" color="inherit" disabled={!canStartOver} onClick={onStartOver} sx={{ minWidth: 0, px: 0.75, fontWeight: 700, whiteSpace: 'nowrap', flexShrink: 0 }} data-testid="lightbox-start-over">
          Start over
        </Button>
      </Stack>
      <Stack direction="row" spacing={1.5} sx={{ alignItems: 'flex-start', minWidth: 0 }}>
        <Typography
          sx={{ flex: 1, minWidth: 0, fontWeight: 800, fontSize: { xs: 16, md: 19 }, lineHeight: 1.25, display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}
        >
          {row.title || 'A product that is not on file'}
        </Typography>
        <Typography sx={{ fontWeight: 900, fontSize: { xs: 24, md: 28 }, lineHeight: 1, flexShrink: 0 }} data-testid="lightbox-price">
          {price || ' '}
        </Typography>
      </Stack>
      <Typography variant="body2" color="text.secondary" noWrap>
        {[row.brand, row.left != null ? `${row.left} left` : '', row.upc].filter(Boolean).join(' · ') || ' '}
      </Typography>
    </Stack>
  );
}

function RetailDialog({ ask, busy, onAnswer, onClose }: {
  ask: RetailCheckAsk;
  busy: boolean;
  onAnswer: (answer: 'confirm' | 'none') => void;
  onClose: () => void;
}) {
  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="xs" data-testid="lightbox-retail">
      <DialogTitle sx={{ fontWeight: 800 }}>Retail {money(ask.retail)} on the tag?</DialogTitle>
      <DialogContent>
        {ask.reasons.map((reason) => <Typography key={reason} variant="body2" sx={{ mb: 0.5 }}>{reason}</Typography>)}
        {ask.typical ? <Typography variant="body2" color="text.secondary">Usual: {money(ask.typical)}</Typography> : null}
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2, gap: 1 }}>
        <Button color="inherit" disabled={busy} onClick={() => onAnswer('none')} data-testid="lightbox-retail-none">Print without retail</Button>
        <Button variant="contained" disabled={busy} onClick={() => onAnswer('confirm')} data-testid="lightbox-retail-confirm">Print with it</Button>
      </DialogActions>
    </Dialog>
  );
}

const BIG = { minHeight: 56, fontSize: 18, fontWeight: 800, whiteSpace: 'nowrap', px: 1 } as const;
const HOLD_SX = { touchAction: 'none', userSelect: 'none', WebkitUserSelect: 'none', WebkitTouchCallout: 'none' } as const;

/**
 * The light box, V2 (Bill 2026-12-08): the processing associate holds the phone. **Hold to scan** reads codes only
 * while it is held; **Take photo** asks the AI. Every step shows. **Print** checks one unit in on the line at its
 * price and sends the tag to the desk computer picked here; **Not it** chooses the line. Every region has a fixed
 * size, so nothing moves when an answer comes.
 */
export function LightBoxStation({ order, maxPhotos, onAnswered }: { order?: number; maxPhotos: number; onAnswered: () => void }) {
  const [item, setItem] = useState<LightBoxItem | null>(null);
  const [busy, setBusy] = useState(false);
  const [holding, setHolding] = useState(false);
  const [heard, setHeard] = useState<string[]>([]);
  const [note, setNote] = useState<string | null>(null);
  const [choosing, setChoosing] = useState(false);
  const [retailAsk, setRetailAsk] = useState<RetailCheckAsk | null>(null);
  const [printerId, setPrinterId] = useState<number | null>(readPrinter);
  const [menuAt, setMenuAt] = useState<HTMLElement | null>(null);
  const lock = useRef(false);
  const printKey = useRef<{ item: number; key: string } | null>(null);
  const holdingRef = useRef(false);
  const heardRef = useRef<string[]>([]);
  const frameRef = useRef<Promise<Blob | null> | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const stations = useQuery({ queryKey: ['lightbox', 'printers'], queryFn: fetchPrintStations, refetchInterval: 10_000 });
  const printer = choosePrinter(stations.data ?? [], printerId);

  /** One request at a time. `work` gives the item as the server now has it (null: ready for the next item). */
  const run = useCallback(async (work: () => Promise<LightBoxItem | null>) => {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setNote(null);
    try {
      setItem(await work());
    } catch (err) {
      setNote(apiErrorMessage(err, 'That did not go through. Try again.'));
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }, []);

  const camera = useLightBoxCamera({
    reading: () => holdingRef.current,
    onCode: (raw: string) => {
      if (!holdingRef.current) return;
      const code = usableCode(raw);
      if (!code || heardRef.current.some((have) => codeKey(have) === codeKey(code))) return;
      navigator.vibrate?.(30);
      heardRef.current = [...heardRef.current, code];
      setHeard(heardRef.current);
      frameRef.current ??= camera.takePhoto();   // the frame the first code was read on
    },
  });

  const startHold = () => {
    if (lock.current || holdingRef.current) return;
    holdingRef.current = true;
    heardRef.current = [];
    frameRef.current = null;
    setHeard([]);
    setNote(null);
    setHolding(true);
  };

  const endHold = () => {
    if (!holdingRef.current) return;
    holdingRef.current = false;
    setHolding(false);
    const codes = heardRef.current;
    const frame = frameRef.current;
    heardRef.current = [];
    setHeard([]);
    if (!codes.length) {
      setNote('No code seen. Hold the barcode closer, or take a photo.');
      return;
    }
    const current = item;
    void run(async () => (isOpen(current)
      ? addToLightBoxItem(current.id, { codes })
      : startLightBoxItem({ photo: (await frame) ?? null, role: 'code', codes }, order)));
  };

  const send = async (photo: Blob) => (isOpen(item)
    ? addToLightBoxItem(item.id, { photo, role: item.photos.length ? 'angle' : 'front' })
    : startLightBoxItem({ photo, role: 'front' }, order));

  const takePhoto = () => run(async () => {
    const photo = await camera.takePhoto();
    if (!photo) throw new Error('The camera has no picture yet.');
    return send(photo);
  });

  const pickFile = (file: File | undefined) => {
    if (file) void run(async () => send(await shrinkPhoto(file)));
  };

  const answer = (yes: boolean, kind?: LightBoxKind, id?: number | null) => {
    if (!item) return;
    const itemId = item.id;
    setChoosing(false);
    void run(async () => {
      const next = await answerLightBoxItem(itemId, { yes, kind, id });
      onAnswered();
      return next;
    });
  };

  const print = (retail?: 'confirm' | 'none') => {
    if (!item || !printer) return;
    const current = item;
    const station = printer.id;
    // One key per tap. A tap after a lost connection sends the same key, so Dash answers with the job it already
    // made instead of a second one.
    if (printKey.current?.item !== current.id) printKey.current = { item: current.id, key: newPrintKey() };
    const { key } = printKey.current;
    setRetailAsk(null);
    void run(async () => {
      try {
        const next = await printLightBoxItem(current.id, { station, key, ...(retail ? { retail_check: retail } : {}) });
        printKey.current = null;
        onAnswered();
        return next;
      } catch (err) {
        const data = isAxiosError(err) ? err.response?.data : null;
        if (isAxiosError(err) && err.response?.status === 409 && data?.code === 'retail_check') {
          setRetailAsk(data as RetailCheckAsk);
          return current;
        }
        if (isAxiosError(err) && err.response) printKey.current = null;   // Dash answered: nothing was made
        throw err;
      }
    });
  };

  const startOver = () => {
    if (!item) return;
    const itemId = item.id;
    void run(async () => {
      await dropLightBoxItem(itemId);
      return null;
    });
  };

  const choosePrinterId = (id: number) => {
    localStorage.setItem(PRINTER_KEY, String(id));
    setPrinterId(id);
    setMenuAt(null);
  };

  // Answers come in the background: ask for the item while the AI thinks or the desk prints.
  const itemId = item?.id;
  const waiting = item?.state === 'thinking' || item?.state === 'printing';
  useEffect(() => {
    if (itemId == null || !waiting) return undefined;
    let cancelled = false;
    let timer: number | null = null;
    const started = Date.now();
    const ask = async () => {
      try {
        const next = await fetchLightBoxItem(itemId);
        if (!cancelled) setItem((current) => (current && current.id === next.id ? next : current));
        if (next.state !== 'thinking' && next.state !== 'printing') return;
      } catch {
        // The connection dropped for a moment: keep asking.
      }
      if (!cancelled && Date.now() - started < POLL_FOR_MS) timer = window.setTimeout(ask, POLL_MS);
    };
    timer = window.setTimeout(ask, POLL_MS);
    return () => {
      cancelled = true;
      if (timer != null) window.clearTimeout(timer);
    };
  }, [itemId, waiting]);

  const state = item?.state;
  const shownRow: LightBoxCandidate | null = item?.answer ?? (state === 'pick' ? item?.pick ?? null : null);
  const chosenByPerson = !!item?.answer && !(item.answer.id === item.pick?.id && item.answer.kind === item.pick?.kind);
  const byPhoto = item?.pick?.from === 'ai';
  const fromWord = chosenByPerson ? 'You chose'
    : !byPhoto ? 'By code'
      : `By photo${item?.pick?.confidence ? ` · ${item.pick.confidence}` : ''}`;
  const unsure = !chosenByPerson && byPhoto && item?.pick?.confidence === 'low';
  const price = item?.unit?.price ?? shownRow?.price ?? null;
  const printable = shownRow?.kind === 'line';
  const noCamera = camera.status === 'none' || camera.status === 'blocked';
  const full = isOpen(item) && item.photos.length >= maxPhotos;
  const steps = itemSteps(item, busy);

  let left: { label: string; onClick: () => void; disabled?: boolean; testid: string };
  let right: { label: string; onClick: () => void; disabled?: boolean; testid: string; color: 'success' | 'primary' };
  const printLabel = printer ? `Print ${money(price)}`.trim() : 'No printer';
  const nextItem = () => {
    setItem(null);
    setNote(null);
  };
  if (state === 'pick') {
    left = { label: 'Not it', onClick: () => setChoosing(true), testid: 'lightbox-no' };
    right = printable
      ? { label: printLabel, onClick: () => print(), disabled: !printer || busy, testid: 'lightbox-print', color: 'success' }
      // On file but not on this truck, or not on the manifest: nothing to print here; Yes records it.
      : { label: 'Yes, that is it', onClick: () => answer(true), disabled: busy, testid: 'lightbox-yes', color: 'primary' };
  } else if (state === 'answered') {
    left = { label: 'Change', onClick: () => setChoosing(true), testid: 'lightbox-no' };
    right = printable
      ? { label: printLabel, onClick: () => print(), disabled: !printer || busy, testid: 'lightbox-print', color: 'success' }
      : { label: 'Next item', onClick: nextItem, testid: 'lightbox-next', color: 'primary' };
  } else if (state === 'printing' || state === 'printed' || state === 'print_failed') {
    left = { label: 'Next item', onClick: nextItem, testid: 'lightbox-next' };
    right = {
      label: state === 'printing' ? 'Printing' : printer ? 'Print again' : 'No printer',
      onClick: () => print(),
      disabled: state === 'printing' || !printer || busy,
      testid: 'lightbox-print',
      color: 'primary',
    };
  } else if (state === 'failed') {
    left = { label: 'Choose line', onClick: () => setChoosing(true), testid: 'lightbox-no' };
    right = { label: 'Try again', onClick: () => item && void run(() => addToLightBoxItem(item.id)), disabled: busy, testid: 'lightbox-retry', color: 'primary' };
  } else {
    left = { label: 'Choose line', onClick: () => setChoosing(true), disabled: !item, testid: 'lightbox-no' };
    right = { label: printLabel, onClick: () => undefined, disabled: true, testid: 'lightbox-print', color: 'success' };
  }

  return (
    <Box
      data-testid="lightbox-station"
      sx={{
        display: 'grid',
        gap: { xs: 1, md: 3 },
        gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1.1fr) minmax(0, 1fr)' },
        maxWidth: 1120,
        alignItems: 'start',
      }}
    >
      <Box sx={{ position: 'relative', width: '100%', height: { xs: '40dvh', md: 452 }, minHeight: 220, bgcolor: '#15171a', borderRadius: 2, overflow: 'hidden' }}>
        <Box component="video" ref={camera.videoRef} muted playsInline data-testid="lightbox-video" sx={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
        {/* The standard product photo is a square: the guide is the biggest square that fits, in the middle. */}
        <Box component="svg" aria-hidden viewBox="0 0 100 100" sx={{ position: 'absolute', left: '6%', top: '6%', width: '88%', height: '88%', pointerEvents: 'none' }}>
          <rect x="1" y="1" width="98" height="98" rx="3" fill="none" stroke={holding ? '#ffb020' : 'rgba(255,255,255,0.9)'} strokeWidth={holding ? 1.6 : 0.8} strokeDasharray="14 6" />
        </Box>
        <Stack direction="row" spacing={0.5} sx={{ position: 'absolute', left: 8, top: 8 }}>
          {(item?.photos ?? []).slice(-4).map((photo, i) => (
            <Box key={`${photo.url}-${i}`} component="img" src={photo.url ?? undefined} alt="" sx={{ width: 44, height: 44, objectFit: 'cover', borderRadius: 1, border: '2px solid #fff', bgcolor: '#333' }} />
          ))}
        </Stack>
        {holding ? (
          <Chip
            data-testid="lightbox-scanning"
            color="warning"
            label={heard.length ? `${heard.length} ${heard.length === 1 ? 'code' : 'codes'}` : 'Scanning'}
            sx={{ position: 'absolute', left: '50%', bottom: 10, transform: 'translateX(-50%)', fontWeight: 800 }}
          />
        ) : null}
        {camera.status !== 'live' ? (
          <Stack spacing={1.5} data-testid="lightbox-no-camera" sx={{ position: 'absolute', inset: 0, alignItems: 'center', justifyContent: 'center', color: '#fff', bgcolor: 'rgba(21,23,26,0.92)', px: 2, textAlign: 'center' }}>
            {camera.status === 'starting' ? <CircularProgress size={28} sx={{ color: '#fff' }} /> : (
              <>
                <Typography sx={{ fontWeight: 700 }}>{camera.status === 'blocked' ? 'The camera is blocked for this site.' : 'No camera here.'}</Typography>
                <Stack direction="row" spacing={1}>
                  <Button variant="outlined" color="inherit" onClick={camera.restart} data-testid="lightbox-camera-retry">Start camera</Button>
                  <Button variant="contained" onClick={() => fileRef.current?.click()} disabled={busy || full} data-testid="lightbox-file">Choose a photo</Button>
                </Stack>
              </>
            )}
          </Stack>
        ) : null}
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          hidden
          data-testid="lightbox-file-input"
          onChange={(event) => {
            pickFile(event.target.files?.[0]);
            event.target.value = '';
          }}
        />
      </Box>

      <Stack spacing={1} sx={{ minWidth: 0 }}>
        <Box data-testid="lightbox-panel" sx={{ height: { xs: 116, md: 142 }, p: { xs: 1.25, md: 1.75 }, border: 1, borderColor: 'divider', borderRadius: 2, bgcolor: 'background.paper', overflow: 'hidden' }}>
          {shownRow ? (
            <AnswerCard row={shownRow} from={fromWord} unsure={unsure} price={money(price)} onStartOver={startOver} canStartOver={!busy && !item?.unit} />
          ) : (
            <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', height: '100%' }}>
              {state === 'thinking' || (busy && !item) ? <CircularProgress size={26} data-testid="lightbox-thinking" /> : null}
              <Typography
                data-testid={state === 'failed' ? 'lightbox-error' : 'lightbox-ready'}
                sx={{ flex: 1, fontWeight: 800, fontSize: 19, color: state === 'failed' ? 'error.main' : item ? 'text.primary' : 'text.disabled' }}
              >
                {state === 'thinking' || (busy && !item) ? 'Matching' : state === 'failed' ? item?.error || 'No answer came back.' : item ? 'Add a photo or a code' : 'Ready'}
              </Typography>
              {item ? (
                <Button size="small" color="inherit" disabled={busy} onClick={startOver} sx={{ fontWeight: 700 }} data-testid="lightbox-start-over">Start over</Button>
              ) : null}
            </Stack>
          )}
        </Box>

        <Box data-testid="lightbox-steps" sx={{ height: { xs: 112, md: 154 }, px: 1.25, py: 0.75, border: 1, borderColor: 'divider', borderRadius: 2, bgcolor: 'background.paper', display: 'flex', flexDirection: 'column', minWidth: 0 }}>
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center', minHeight: 28 }}>
            <Button
              size="small"
              color={printer ? 'inherit' : 'warning'}
              onClick={(event) => setMenuAt(event.currentTarget)}
              sx={{ fontWeight: 700, px: 0.75, minWidth: 0, maxWidth: '70%', justifyContent: 'flex-start', textTransform: 'none' }}
              data-testid="lightbox-printer"
            >
              <Box component="span" sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: printer ? 'success.main' : 'warning.main', mr: 0.75, flexShrink: 0 }} />
              <Box component="span" sx={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {printer ? printer.name : stations.data?.length ? 'Pick a printer' : 'No printer online'}
              </Box>
            </Button>
          </Stack>
          <Box sx={{ flex: 1, overflowY: 'auto', minHeight: 0 }}>
            {steps.map((step) => (
              <Stack key={step.key} direction="row" spacing={0.75} sx={{ alignItems: 'center', minHeight: 20 }} data-testid="lightbox-step">
                {step.tone === 'busy' ? <CircularProgress size={11} sx={{ flexShrink: 0 }} /> : null}
                <Typography variant="body2" noWrap sx={{ color: TONE[step.tone], fontWeight: step.tone === 'plain' ? 400 : 600, minWidth: 0 }}>
                  {step.text}
                </Typography>
              </Stack>
            ))}
            {note ? (
              <Typography variant="body2" color="error" sx={{ fontWeight: 600 }} data-testid="lightbox-note">{note}</Typography>
            ) : null}
          </Box>
        </Box>

        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1, height: 56 }}>
          <Button
            variant={holding ? 'contained' : 'outlined'}
            color="warning"
            disabled={noCamera || (busy && !holding)}
            onPointerDown={(event) => {
              startHold();
              try {
                event.currentTarget.setPointerCapture?.(event.pointerId);   // the finger may slide off the button
              } catch {
                // Not a live pointer: the hold still ends on pointer up.
              }
            }}
            onPointerUp={endHold}
            onPointerCancel={endHold}
            onLostPointerCapture={endHold}
            onKeyDown={(event) => { if ((event.key === ' ' || event.key === 'Enter') && !event.repeat) startHold(); }}
            onKeyUp={(event) => { if (event.key === ' ' || event.key === 'Enter') endHold(); }}
            onContextMenu={(event) => event.preventDefault()}
            sx={{ ...BIG, ...HOLD_SX }}
            data-testid="lightbox-hold-scan"
          >
            {holding ? 'Scanning' : 'Hold to scan'}
          </Button>
          <Button
            variant="outlined"
            disabled={busy || full || (!noCamera && camera.status !== 'live')}
            onClick={noCamera ? () => fileRef.current?.click() : takePhoto}
            sx={BIG}
            data-testid="lightbox-take-photo"
          >
            Take photo
          </Button>
        </Box>

        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1.6fr', gap: 1, height: 56 }}>
          <Button variant="outlined" color="inherit" disabled={left.disabled || busy} onClick={left.onClick} sx={BIG} data-testid={left.testid}>
            {left.label}
          </Button>
          <Button variant="contained" color={right.color} disabled={right.disabled} onClick={right.onClick} sx={BIG} data-testid={right.testid}>
            {state === 'printing' ? <CircularProgress size={20} sx={{ mr: 1, color: 'inherit' }} /> : null}
            {right.label}
          </Button>
        </Box>
      </Stack>

      <Menu anchorEl={menuAt} open={!!menuAt} onClose={() => setMenuAt(null)}>
        {(stations.data ?? []).map((s) => (
          <MenuItem key={s.id} selected={s.id === printer?.id} onClick={() => choosePrinterId(s.id)} data-testid="lightbox-printer-option">
            <Box>
              <Typography sx={{ fontWeight: 700 }}>{s.name}</Typography>
              {s.printer ? <Typography variant="caption" color="text.secondary">{s.printer}</Typography> : null}
            </Box>
          </MenuItem>
        ))}
        {stations.data?.length ? null : (
          <MenuItem disabled>Turn on Print for phones on a desk computer (Settings, Printing)</MenuItem>
        )}
      </Menu>

      {item && choosing ? (
        <WhichOneDialog
          open
          order={order}
          others={item.others}
          pickedNone={item.pick?.kind === 'none' && !item.answer}
          busy={busy}
          onClose={() => setChoosing(false)}
          onChoose={(kind, id) => answer(false, kind, id)}
        />
      ) : null}
      {retailAsk ? <RetailDialog ask={retailAsk} busy={busy} onAnswer={print} onClose={() => setRetailAsk(null)} /> : null}
    </Box>
  );
}
