/**
 * Retail > Quick reprice: scan a price tag, the item gets its New Price and the label prints. A page of its own since
 * 2026-12-24 (before that, PR Fix-it's reprice tab).
 *
 * AI choose (Bill 2026-12-24) decides between a New Price and THE BINS, and does it; the other three modes set the Price
 * by a percent or dollars. Scan, scan, scan: the box is free at once and always gets the focus back, and a scan is done
 * the way it was set at that moment (`quickRepriceWork.ts`). The last mode and percents are kept in this browser.
 *
 * `?mode=` opens a mode. `?sku=` puts a tag in the box, for Enter or the button: a link never changes a Price by itself.
 */
import { useEffect, useRef, useState, type RefObject } from 'react';
import {
  Box, Button, Chip, InputAdornment, Stack, TextField, ToggleButton, ToggleButtonGroup, Typography,
} from '@mui/material';
import { useSearchParams } from 'react-router-dom';
import type { QuickRepriceType } from '../../api/inventory.api';
import { canAccess } from '../../auth/access';
import { PageHead } from '../../components/layout/PageHead';
import { PrintingDialog } from '../../components/printing/PrintingDialog';
import { usePrinterCards } from '../../components/printing/useWorkspace';
import { useAuth } from '../../contexts/AuthContext';
import { useIsMobileLayout } from '../../hooks/useIsMobileLayout';
import { IconPrint } from '../../icons/ecoIcons';
import { LOAD_PINK } from '../../printing/binTag';
import { cardFor } from '../../printing/workspace';
import { ScanBar } from '../inventory/count/ScanBar';
import { useScanFocus } from '../pos/useScanFocus';
import {
  isMode, isPercentMode, isUsable, MODE_CHIPS, MODE_LABELS, MODES, readRepricePrefs, writeRepricePrefs,
  type RepriceMode, type RepricePrefs,
} from './quickReprice';
import { RepriceCard } from './quickRepriceCard';
import { SessionList } from './quickRepriceList';
import { SoldDialog } from './quickRepriceSoldDialog';
import { useRepriceWork } from './quickRepriceWork';

/** The card, with a set mode's percent above it: room for any scan of the list. AI choose has no line under the scan
 * box, so its card gets those 24 px too: picking another mode moves nothing below. */
const CARD_AREA = { set: { xs: 378, md: 324 }, ai: { xs: 402, md: 348 } };

/** What each scan does with the percent or dollars set, in one line under the box. */
function scanLine(mode: QuickRepriceType, value: string, phone: boolean): string {
  if (!isUsable(mode, value)) return '';
  const cut = isPercentMode(mode) ? `${value}%` : `$${Number(value).toFixed(2)}`;
  if (phone) return `${cut} off${mode === 'retail_percent' ? ' Retail' : ''}. ThriftBucks start over.`;
  if (mode === 'retail_percent') return `Each scan sets the Price to ${cut} off Retail and starts its ThriftBucks over.`;
  return `Each scan takes ${cut} off and starts its ThriftBucks over.`;
}

function ModeToggle({ mode, onMode, wide }: { mode: RepriceMode; onMode: (next: RepriceMode) => void; wide?: boolean }) {
  return (
    <ToggleButtonGroup
      exclusive size="small" fullWidth={wide} value={mode} aria-label="How to reprice" sx={{ flexShrink: 0 }}
      onChange={(_e, next: RepriceMode | null) => { if (next) onMode(next); }}
    >
      {MODES.map((m) => (
        <ToggleButton key={m} value={m} sx={{ textTransform: 'none', px: wide ? 0.5 : { xs: 1, lg: 1.25 }, height: wide ? 44 : 36, whiteSpace: 'nowrap' }}>
          {MODE_LABELS[m]}
        </ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}

/** The percent or dollars of a set mode, and the lowest Price it may reach. */
function SetTo({ mode, value, min, onValue, onMin, scanRef }: {
  mode: QuickRepriceType; value: string; min: string; onValue: (next: string) => void; onMin: (next: string) => void;
  scanRef: RefObject<HTMLInputElement | null>;
}) {
  const percent = isPercentMode(mode);
  const field = (onPhone: number) => ({
    type: 'number', size: 'small',
    sx: { width: { xs: onPhone, md: 110 }, flexShrink: 0, '& input': { fontSize: 16 }, '& .MuiOutlinedInput-root': { bgcolor: 'background.paper' } },
    onKeyDown: (e: React.KeyboardEvent) => { if (e.key === 'Enter') scanRef.current?.focus(); },
  } as const);
  const unit = (text: string) => ({ startAdornment: <InputAdornment position="start">{text}</InputAdornment> });
  return (
    <Stack direction="row" alignItems="center" spacing={{ xs: 0.75, md: 1.5 }} sx={{ height: { xs: 44, md: 40 }, flexShrink: 0 }}>
      {MODE_CHIPS[mode].map((v) => {
        const on = Number(value) === Number(v);
        return (
          <Chip
            key={v} label={percent ? `${v}%` : `$${v}`} color={on ? 'primary' : 'default'} variant={on ? 'filled' : 'outlined'}
            onClick={() => onValue(v)}
            sx={{
              fontWeight: 700, width: { xs: 44, md: 60 }, height: { xs: 44, md: 40 }, bgcolor: on ? undefined : 'background.paper',
              '& .MuiChip-label': { px: 0.5 },
            }}
          />
        );
      })}
      <TextField
        {...field(74)} label={percent ? 'Percent' : 'Amount'} value={value} onChange={(e) => onValue(e.target.value)}
        error={!isUsable(mode, value)} inputProps={{ min: 0.01, step: percent ? 1 : 0.01, inputMode: 'decimal' }}
        InputProps={unit(percent ? '%' : '$')}
      />
      <TextField
        {...field(96)} label="Never below" value={min} onChange={(e) => onMin(e.target.value)}
        error={!isUsable('fixed', min)} inputProps={{ min: 0.01, step: 0.01, inputMode: 'decimal' }} InputProps={unit('$')}
      />
    </Stack>
  );
}

export default function QuickRepricePage() {
  const { user } = useAuth();
  const isManager = canAccess(user, ['inventory.inventories:manage', 'inventory:manage']);
  const phone = useIsMobileLayout();
  const [params, setParams] = useSearchParams();
  const [prefs, setPrefsState] = useState(readRepricePrefs);
  const [minPrice, setMinPrice] = useState('0.50');
  const [code, setCode] = useState('');
  const [printing, setPrinting] = useState(false);
  const cards = usePrinterCards();
  const { scans, shown, sold, scan, show, switchTo, undo, printAgain, goOn, leaveSold } = useRepriceWork();
  const scanRef = useRef<HTMLInputElement>(null);
  useScanFocus(scanRef);

  const { mode, values } = prefs;
  const value = mode === 'ai' ? '' : values[mode];
  // The first box a scan can not use: a tag scanned into one of them must never become a Price.
  const missing = mode === 'ai' ? '' : !isUsable(mode, value) ? (isPercentMode(mode) ? 'percent' : 'amount')
    : isUsable('fixed', minPrice) ? '' : 'lowest Price';
  const ready = !missing;
  const noPink = mode === 'ai' && !!cards && !cardFor('weekly_bins', cards);
  const printers = noPink ? LOAD_PINK : 'Printers';
  const setPrefs = (next: RepricePrefs) => {
    setPrefsState(next);
    writeRepricePrefs(next);
  };
  const setMode = (next: RepriceMode) => setPrefs({ ...prefs, mode: next });

  const onScan = () => {
    scan(code, { mode, value: mode === 'ai' ? 0 : Number(values[mode]), min: Number(minPrice) || 0.5 });
    setCode('');
  };

  // A link here may bring the mode and a tag. The tag waits in the box, selected, so a scan takes its place.
  useEffect(() => {
    const asked = params.get('mode');
    const sku = params.get('sku')?.trim().toUpperCase();
    if (!asked && !sku) return;
    const next = new URLSearchParams(params);
    next.delete('mode');
    next.delete('sku');
    setParams(next, { replace: true });
    const opens = isMode(asked) ? asked : mode;
    if (opens !== mode) setMode(opens);
    if (sku) {
      setCode(sku);
      window.setTimeout(() => scanRef.current?.select(), 0);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only a new address asks for something
  }, [params]);

  // The sold window takes the keys: a scan it cut in half is dropped, never glued to the next one.
  const soldId = sold?.id;
  useEffect(() => { if (soldId != null) setCode(''); }, [soldId]);

  return (
    <Box sx={{ width: '100%', maxWidth: 1400, mx: 'auto' }}>
      <PageHead>
        <Typography component="h1" noWrap sx={{ fontSize: { xs: 16, md: 20 }, fontWeight: 800, minWidth: 0 }}>Quick reprice</Typography>
        {phone ? null : (
          <>
            <ModeToggle mode={mode} onMode={setMode} />
            <Button
              variant="outlined" size="small" color={noPink ? 'error' : 'inherit'} aria-label={printers} title={printers}
              onClick={() => setPrinting(true)} sx={{ height: 36, minWidth: 40, gap: 1, flexShrink: 0, whiteSpace: 'nowrap' }}
            >
              <IconPrint fontSize="small" />
              <Box component="span" sx={{ display: { xs: 'none', lg: 'inline' } }}>{printers}</Box>
            </Button>
          </>
        )}
      </PageHead>
      <PrintingDialog open={printing} onClose={() => setPrinting(false)} />

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: 'minmax(0, 1fr)', lg: 'minmax(0, 1.2fr) minmax(0, 1fr)' } }}>
        <Box>
          {phone && <Box sx={{ mb: 1.5 }}><ModeToggle mode={mode} onMode={setMode} wide /></Box>}
          <ScanBar
            inputRef={scanRef}
            value={code}
            onChange={setCode}
            onSubmit={onScan}
            label="Scan to reprice"
            placeholder={ready ? 'Ready to scan' : `Set the ${missing} first`}
            actionLabel={mode === 'ai' ? 'Choose' : 'Apply'}
            actionDisabled={!code.trim()}
            disabled={!ready}
            ready={ready}
            helper={mode === 'ai' ? null : <Box sx={{ height: 18, lineHeight: '18px' }}>{scanLine(mode, value, phone)}</Box>}
          />
          <Stack spacing={1.5} sx={{ height: mode === 'ai' ? CARD_AREA.ai : CARD_AREA.set }}>
            {mode === 'ai' ? null : (
              <SetTo
                mode={mode} value={value} min={minPrice} onMin={setMinPrice} scanRef={scanRef}
                onValue={(next) => setPrefs({ ...prefs, values: { ...values, [mode]: next } })}
              />
            )}
            <RepriceCard scan={shown} onSwitch={switchTo} onPrint={printAgain} onUndo={undo} />
          </Stack>
        </Box>
        {/* On a computer the list has the height of the window and scrolls by itself, so the scan box stays in view. */}
        <SessionList scans={scans} shown={shown?.id ?? null} onShow={show} onPrint={printAgain} sx={{ height: { lg: 'calc(100dvh - 114px)' }, minHeight: { lg: 440 } }} />
      </Box>

      {sold && <SoldDialog key={sold.id} scan={sold} isManager={isManager} onCancel={leaveSold} onItem={goOn} />}
    </Box>
  );
}
