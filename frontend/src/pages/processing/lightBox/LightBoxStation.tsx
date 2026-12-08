import { useCallback, useEffect, useRef, useState } from 'react';
import { Box, Button, Chip, CircularProgress, Stack, Typography } from '@mui/material';
import CheckRounded from '@mui/icons-material/CheckRounded';
import CloseRounded from '@mui/icons-material/CloseRounded';
import {
  addToLightBoxItem,
  answerLightBoxItem,
  dropLightBoxItem,
  fetchLightBoxItem,
  startLightBoxItem,
  type LightBoxEvidence,
  type LightBoxItem,
  type LightBoxKind,
  type LightBoxPick,
} from '../../../api/lightbox.api';
import { shrinkPhoto } from '../../../components/photos/photoFile';
import { apiErrorMessage } from '../../../utils/apiError';
import { skuFromScan } from '../../../utils/scanCode';
import { useLightBoxCamera } from './useLightBoxCamera';
import { WhichOneDialog } from './WhichOneDialog';

/** A code of the item just answered must be out of the camera's view this long before it starts a new item. */
const HOLD_MS = 1500;
/** Codes the camera read this lately go along with a photo. */
const RECENT_MS = 700;
const POLL_MS = 700;
const POLL_FOR_MS = 120_000;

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

const money = (value?: string | null) => (value ? `$${value}` : '');

function where(pick: LightBoxPick): string {
  if (pick.kind === 'line') return `Line ${pick.row_number ?? ''}`.trim();
  if (pick.kind === 'product') return 'On file, not on this truck';
  return 'Not on the manifest';
}

function PickCard({ pick, need }: { pick: LightBoxPick; need: string }) {
  const facts = [
    pick.brand,
    pick.price ? `Price ${money(pick.price)}` : '',
    pick.retail ? `Retail ${money(pick.retail)}` : '',
    pick.left != null ? `${pick.left} left` : '',
    pick.upc,
  ].filter(Boolean).join(' · ');
  return (
    <Stack spacing={0.75} data-testid="lightbox-pick" sx={{ minWidth: 0 }}>
      <Stack direction="row" spacing={0.75} sx={{ overflow: 'hidden', flexWrap: 'nowrap' }}>
        <Chip size="small" color={pick.kind === 'none' ? 'default' : 'primary'} label={where(pick)} sx={{ fontWeight: 700 }} />
        <Chip size="small" variant="outlined" label={pick.from === 'code' ? 'By code' : 'By photo'} />
        {need ? <Chip size="small" color="warning" label={`Show: ${need}`} data-testid="lightbox-need" /> : null}
      </Stack>
      <Typography
        sx={{ fontWeight: 800, fontSize: { xs: 17, md: 20 }, lineHeight: 1.25, display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}
      >
        {pick.title || 'A product that is not on file'}
      </Typography>
      <Typography variant="body2" color="text.secondary" noWrap>{facts || ' '}</Typography>
    </Stack>
  );
}

const BIG = { minHeight: 56, fontSize: 18, fontWeight: 800 } as const;
const SMALL = { minHeight: 40, fontWeight: 700, px: 1, whiteSpace: 'nowrap' } as const;

/**
 * The light box: one item under the camera at a time. A barcode in view answers at once; else Process takes the front
 * photo and the AI picks the line. Yes or No saves the answer and the page is ready for the next item.
 * Every region has a fixed size, so nothing moves when the answer comes.
 */
export function LightBoxStation({ order, maxPhotos, onAnswered }: { order?: number; maxPhotos: number; onAnswered: () => void }) {
  const [item, setItem] = useState<LightBoxItem | null>(null);
  const [busy, setBusy] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [scanned, setScanned] = useState<string[]>([]);
  const [note, setNote] = useState<{ text: string; tone: 'ok' | 'error' } | null>(null);
  const [choosing, setChoosing] = useState(false);
  const lock = useRef(false);
  const seen = useRef(new Map<string, { code: string; at: number }>());
  const held = useRef(new Map<string, number>());
  const fileRef = useRef<HTMLInputElement | null>(null);
  const live = useRef({ item, scanning, scanned });
  live.current = { item, scanning, scanned };

  /** One request at a time. `work` gives the item as the server now has it (null: the item is finished). */
  const run = useCallback(async (work: () => Promise<LightBoxItem | null>) => {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setNote(null);
    try {
      setItem(await work());
    } catch (err) {
      setNote({ text: apiErrorMessage(err, 'That did not go through. Try again.'), tone: 'error' });
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }, []);

  const autoRun = useRef<(code: string) => void>(() => undefined);

  const onCode = useCallback((raw: string) => {
    const code = usableCode(raw);
    if (!code) return;
    const now = Date.now();
    const key = codeKey(code);
    seen.current.set(key, { code, at: now });
    const state = live.current;
    if (state.scanning) {
      const known = (list: string[]) => list.some((have) => codeKey(have) === key);
      if (state.item && !known(state.item.codes) && !known(state.scanned)) {
        navigator.vibrate?.(30);
        setScanned((list) => (known(list) ? list : [...list, code]));
      }
      return;
    }
    if (state.item || lock.current) return;
    const heldAt = held.current.get(key);
    if (heldAt != null) {
      // Still the item that was just answered: it has not left the camera yet.
      if (now - heldAt < HOLD_MS) {
        held.current.set(key, now);
        return;
      }
      held.current.delete(key);
    }
    navigator.vibrate?.(30);
    autoRun.current(code);
  }, []);

  const camera = useLightBoxCamera({ onCode });

  const recentCodes = () => {
    const now = Date.now();
    return [...seen.current.values()].filter((read) => now - read.at < RECENT_MS).map((read) => read.code);
  };

  autoRun.current = (code: string) => {
    void run(async () => startLightBoxItem({ photo: await camera.takePhoto(), role: 'code', codes: [code] }, order));
  };

  const send = (evidence: LightBoxEvidence) => (item ? addToLightBoxItem(item.id, evidence) : startLightBoxItem(evidence, order));

  const takePhoto = () => run(async () => {
    const photo = await camera.takePhoto();
    if (!photo) throw new Error('The camera has no picture yet.');
    return send({ photo, role: item ? 'angle' : 'front', codes: recentCodes() });
  });

  const pickFile = (file: File | undefined) => {
    if (!file) return;
    void run(async () => send({ photo: await shrinkPhoto(file), role: item ? 'angle' : 'front' }));
  };

  const reset = (codes: string[]) => {
    const now = Date.now();
    held.current = new Map([...codes, ...recentCodes()].map((code) => [codeKey(code), now]));
    setScanning(false);
    setScanned([]);
    setChoosing(false);
  };

  const answer = (yes: boolean, kind?: LightBoxKind, id?: number | null) => {
    if (!item) return;
    const { id: itemId, codes } = item;
    void run(async () => {
      await answerLightBoxItem(itemId, { yes, kind, id });
      reset(codes);
      setNote({ text: 'Saved', tone: 'ok' });
      onAnswered();
      return null;
    });
  };

  const startOver = () => {
    if (!item) return;
    const { id: itemId, codes } = item;
    void run(async () => {
      await dropLightBoxItem(itemId);
      reset(codes);
      return null;
    });
  };

  const doneScanning = () => {
    const codes = scanned;
    setScanning(false);
    setScanned([]);
    if (item && codes.length) void run(() => addToLightBoxItem(item.id, { codes }));
  };

  // The AI answers in the background: ask for the item until the pick is there.
  const itemId = item?.id;
  const waiting = item?.state === 'thinking';
  useEffect(() => {
    if (itemId == null || !waiting) return undefined;
    let cancelled = false;
    let timer: number | null = null;
    const started = Date.now();
    const ask = async () => {
      try {
        const next = await fetchLightBoxItem(itemId);
        if (!cancelled) setItem((current) => (current && current.id === next.id ? next : current));
        if (next.state !== 'thinking') return;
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

  const thinking = busy || waiting;
  const pick = !thinking && item?.state === 'pick' ? item.pick : null;
  const failed = !thinking && !!item && (item.state === 'failed' || item.state === 'collecting');
  const settled = !!item && !thinking;
  const noCamera = camera.status === 'none' || camera.status === 'blocked';
  const full = (item?.photos.length ?? 0) >= maxPhotos;
  const photoButton = noCamera ? () => fileRef.current?.click() : takePhoto;

  return (
    <Box
      data-testid="lightbox-station"
      sx={{
        display: 'grid',
        gap: { xs: 1.25, md: 3 },
        gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1.1fr) minmax(0, 1fr)' },
        maxWidth: 1120,
        alignItems: 'start',
      }}
    >
      <Box
        sx={{
          position: 'relative',
          width: '100%',
          height: { xs: '46dvh', md: 420 },
          minHeight: 240,
          bgcolor: '#15171a',
          borderRadius: 2,
          overflow: 'hidden',
        }}
      >
        <Box
          component="video"
          ref={camera.videoRef}
          muted
          playsInline
          data-testid="lightbox-video"
          sx={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
        />
        {/* The standard product photo is a square: the guide is the biggest square that fits, in the middle. */}
        <Box
          component="svg"
          aria-hidden
          viewBox="0 0 100 100"
          sx={{ position: 'absolute', left: '6%', top: '6%', width: '88%', height: '88%', pointerEvents: 'none' }}
        >
          <rect x="1" y="1" width="98" height="98" rx="3" fill="none" stroke="rgba(255,255,255,0.9)" strokeWidth="0.8" strokeDasharray="14 6" />
        </Box>
        <Stack direction="row" spacing={0.5} sx={{ position: 'absolute', left: 8, top: 8 }}>
          {(item?.photos ?? []).slice(-4).map((photo, i) => (
            <Box
              key={`${photo.url}-${i}`}
              component="img"
              src={photo.url ?? undefined}
              alt=""
              sx={{ width: 44, height: 44, objectFit: 'cover', borderRadius: 1, border: '2px solid #fff', bgcolor: '#333' }}
            />
          ))}
        </Stack>
        {(item?.codes.length || scanned.length) ? (
          <Chip
            size="small"
            data-testid="lightbox-codes"
            label={`${(item?.codes.length ?? 0) + scanned.length} ${(item?.codes.length ?? 0) + scanned.length === 1 ? 'code' : 'codes'}`}
            sx={{ position: 'absolute', right: 8, top: 8, bgcolor: '#fff', fontWeight: 700 }}
          />
        ) : null}
        {scanning ? (
          <Chip label="Scanning codes" color="warning" sx={{ position: 'absolute', left: '50%', bottom: 10, transform: 'translateX(-50%)', fontWeight: 700 }} />
        ) : null}
        {camera.status !== 'live' ? (
          <Stack
            spacing={1.5}
            data-testid="lightbox-no-camera"
            sx={{ position: 'absolute', inset: 0, alignItems: 'center', justifyContent: 'center', color: '#fff', bgcolor: 'rgba(21,23,26,0.92)', px: 2, textAlign: 'center' }}
          >
            {camera.status === 'starting' ? <CircularProgress size={28} sx={{ color: '#fff' }} /> : (
              <>
                <Typography sx={{ fontWeight: 700 }}>
                  {camera.status === 'blocked' ? 'The camera is blocked for this site.' : 'No camera here.'}
                </Typography>
                <Stack direction="row" spacing={1}>
                  <Button variant="outlined" color="inherit" onClick={camera.restart} data-testid="lightbox-camera-retry">Start camera</Button>
                  <Button variant="contained" onClick={() => fileRef.current?.click()} disabled={thinking || full} data-testid="lightbox-file">Choose a photo</Button>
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

      <Stack spacing={1.25} sx={{ minWidth: 0 }}>
        <Box
          data-testid="lightbox-panel"
          sx={{
            height: { xs: 132, md: 168 },
            p: { xs: 1.5, md: 2 },
            border: 1,
            borderColor: 'divider',
            borderRadius: 2,
            bgcolor: 'background.paper',
            overflow: 'hidden',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
          }}
        >
          {thinking ? (
            <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }} data-testid="lightbox-thinking">
              <CircularProgress size={26} />
              <Typography sx={{ fontWeight: 700 }}>Matching</Typography>
            </Stack>
          ) : scanning ? (
            <Stack spacing={0.75} data-testid="lightbox-scanned">
              <Typography sx={{ fontWeight: 800 }}>{scanned.length ? `${scanned.length} new` : 'Turn the item'}</Typography>
              <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 0.5, maxHeight: 76, overflow: 'hidden' }}>
                {scanned.map((code) => <Chip key={code} size="small" label={code} />)}
              </Stack>
            </Stack>
          ) : pick ? (
            <PickCard pick={pick} need={item?.need ?? ''} />
          ) : failed ? (
            <Typography color="error" sx={{ fontWeight: 700 }} data-testid="lightbox-error">
              {item?.error || 'No answer came back.'}
            </Typography>
          ) : (
            <Typography
              data-testid="lightbox-ready"
              sx={{ fontWeight: 800, fontSize: 20, color: note?.tone === 'error' ? 'error.main' : note ? 'success.main' : 'text.disabled' }}
            >
              {note?.text ?? 'Ready'}
            </Typography>
          )}
          {note?.tone === 'error' && (pick || failed) ? (
            <Typography variant="body2" color="error" noWrap sx={{ mt: 0.5 }}>{note.text}</Typography>
          ) : null}
        </Box>

        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1, height: 56 }}>
          {scanning ? (
            <Button variant="contained" onClick={doneScanning} sx={{ ...BIG, gridColumn: '1 / -1' }} data-testid="lightbox-scan-done">
              {scanned.length ? `Done (${scanned.length})` : 'Done'}
            </Button>
          ) : pick ? (
            <>
              <Button variant="outlined" color="inherit" startIcon={<CloseRounded />} onClick={() => setChoosing(true)} sx={BIG} data-testid="lightbox-no">No</Button>
              <Button variant="contained" color="success" startIcon={<CheckRounded />} onClick={() => answer(true)} sx={BIG} data-testid="lightbox-yes">Yes</Button>
            </>
          ) : failed ? (
            <Button variant="contained" onClick={() => item && void run(() => addToLightBoxItem(item.id))} sx={{ ...BIG, gridColumn: '1 / -1' }} data-testid="lightbox-retry">
              Try again
            </Button>
          ) : (
            <Button variant="contained" disabled={thinking || (!noCamera && camera.status !== 'live')} onClick={photoButton} sx={{ ...BIG, gridColumn: '1 / -1' }} data-testid="lightbox-process">
              Process
            </Button>
          )}
        </Box>

        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 1, height: 40 }}>
          <Button variant="outlined" disabled={!settled || scanning || full} onClick={photoButton} sx={SMALL} data-testid="lightbox-add-photo">Add photo</Button>
          <Button variant="outlined" disabled={!settled || scanning || noCamera} onClick={() => setScanning(true)} sx={SMALL} data-testid="lightbox-scan-codes">Scan codes</Button>
          <Button variant="text" color="inherit" disabled={!settled} onClick={scanning ? () => { setScanning(false); setScanned([]); } : startOver} sx={SMALL} data-testid="lightbox-start-over">
            {scanning ? 'Cancel' : 'Start over'}
          </Button>
        </Box>
      </Stack>

      {item && choosing ? (
        <WhichOneDialog
          open
          order={order}
          others={item.others}
          pickedNone={item.pick?.kind === 'none'}
          busy={busy}
          onClose={() => setChoosing(false)}
          onChoose={(kind, id) => answer(false, kind, id)}
        />
      ) : null}
    </Box>
  );
}
