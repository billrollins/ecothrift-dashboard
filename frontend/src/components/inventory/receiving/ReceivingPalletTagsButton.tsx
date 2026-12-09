import { useEffect, useMemo, useState } from 'react';
import {
  Box,
  Button,
  Checkbox,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  TextField,
  Typography,
} from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';

import { useTruckPallets } from '../../../hooks/useTruckPallets';
import {
  palletTagList,
  printPalletTags,
  readPalletTagPrinter,
  writePalletTagPrinter,
} from '../../../printing/palletTags';
import { localPrintService } from '../../../services/localPrintService';
import { rcvBorder, rcvText } from './receivingTheme';

interface Props {
  orderId: number;
  orderNumber: string;
  vendor: string;
  /** Pallets the order expects (the purchase order's count). */
  expected: number;
  received: number;
}

/** A tag row's height (grows with big text); the list scrolls, so the window keeps one shape whatever the count. */
const ROW = 40;

/**
 * Print pallet tags on 3 x 2 labels from the computer (Dash Update #282): the order number, the pallet (the manifest's
 * id or PALLET 3) and a QR the phone's Next pallet reads. Drawn by the print server (kind `pallet`, 1.11.0).
 */
export function ReceivingPalletTagsButton({ orderId, orderNumber, vendor, expected, received }: Props) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button
        type="button"
        variant="outlined"
        onClick={() => setOpen(true)}
        data-testid="receiving-pallet-tags"
        sx={{ minHeight: 40, borderRadius: '8px', textTransform: 'none', fontWeight: 600, fontSize: 13 }}
      >
        Pallet tags
      </Button>
      {open ? (
        <PalletTagsDialog
          orderId={orderId}
          orderNumber={orderNumber}
          vendor={vendor}
          expected={expected}
          received={received}
          onClose={() => setOpen(false)}
        />
      ) : null}
    </>
  );
}

function PalletTagsDialog({ orderId, orderNumber, vendor, expected, received, onClose }: Props & { onClose: () => void }) {
  const { enqueueSnackbar } = useSnackbar();
  const { data: ledger, isLoading } = useTruckPallets(orderId);
  const printers = useQuery({
    queryKey: ['local-printers'],
    queryFn: () => localPrintService.listPrinters(),
    retry: false,
    staleTime: 60_000,
  });
  const ledgerCount = ledger?.pallets.length ?? 0;
  const startCount = Math.max(expected, received, ledgerCount, 1);
  const [count, setCount] = useState<number | null>(null);
  const total = Math.max(count ?? startCount, ledgerCount);
  const tags = useMemo(
    () => palletTagList(ledger?.pallets ?? [], total, { orderNumber, vendor }),
    [ledger, total, orderNumber, vendor],
  );
  const [skipped, setSkipped] = useState<Set<number>>(new Set());
  const picked = tags.filter((_, i) => !skipped.has(i + 1));
  const [printer, setPrinter] = useState(readPalletTagPrinter);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    // A saved printer no longer on this computer falls back to the label printer.
    if (printer && printers.data && !printers.data.some((p) => p.name === printer)) setPrinter('');
  }, [printer, printers.data]);

  const toggle = (n: number) =>
    setSkipped((prev) => {
      const next = new Set(prev);
      if (next.has(n)) next.delete(n);
      else next.add(n);
      return next;
    });

  const print = async () => {
    setBusy(true);
    setError('');
    writePalletTagPrinter(printer);
    const res = await printPalletTags(picked, printer || undefined);
    setBusy(false);
    if (res.error) {
      setError(res.printed ? `${res.printed} printed, then: ${res.error}` : res.error);
      return;
    }
    enqueueSnackbar(`${res.printed} pallet tag${res.printed === 1 ? '' : 's'} sent to the printer`, { variant: 'success' });
    onClose();
  };

  return (
    <Dialog open onClose={busy ? undefined : onClose} maxWidth={false} PaperProps={{ sx: { width: 520, height: 560 } }}>
      <DialogTitle sx={{ fontSize: 16, fontWeight: 700, pb: 1 }}>
        Pallet tags · <Box component="span" sx={{ fontFamily: 'ui-monospace, monospace' }}>{orderNumber}</Box>
      </DialogTitle>
      <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, overflow: 'hidden', pb: 0 }}>
        <Box sx={{ display: 'flex', gap: 1.5, pt: 1 }}>
          <TextField
            label="Pallets"
            type="number"
            size="small"
            value={count ?? startCount}
            onChange={(e) => {
              const n = Math.max(0, Math.min(99, Number(e.target.value) || 0));
              setCount(n);
            }}
            inputProps={{ min: ledgerCount, max: 99, 'data-testid': 'pallet-tags-count' }}
            sx={{ width: 110 }}
          />
          <TextField
            select
            label="Printer"
            size="small"
            value={printers.data ? printer : ''}
            onChange={(e) => setPrinter(e.target.value)}
            disabled={!printers.data}
            sx={{ flex: 1 }}
            SelectProps={{ displayEmpty: true }}
            InputLabelProps={{ shrink: true }}
          >
            <MenuItem value="">Label printer</MenuItem>
            {(printers.data ?? []).map((p) => (
              <MenuItem key={p.name} value={p.name}>
                {p.name}
              </MenuItem>
            ))}
          </TextField>
        </Box>
        <Box
          sx={{
            flex: 1,
            minHeight: 0,
            overflowY: 'auto',
            border: `1px solid ${rcvBorder.input}`,
            borderRadius: '8px',
          }}
        >
          {isLoading ? null : tags.map((t, i) => {
            const n = i + 1;
            return (
              <Box
                key={n}
                component="label"
                sx={{
                  minHeight: ROW,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 1,
                  px: 1,
                  borderBottom: `1px solid ${rcvBorder.input}`,
                  cursor: 'pointer',
                }}
              >
                <Checkbox size="small" checked={!skipped.has(n)} onChange={() => toggle(n)} />
                <Typography sx={{ fontSize: 13, fontWeight: 700, fontFamily: 'ui-monospace, monospace', flex: 1 }} noWrap>
                  {t.pallet}
                </Typography>
                <Typography sx={{ fontSize: 12, color: rcvText.muted }} noWrap>
                  {t.count || 'from the manifest'}
                </Typography>
              </Box>
            );
          })}
        </Box>
        <Typography
          sx={{ fontSize: 12, color: error ? '#b91c1c' : rcvText.muted, minHeight: 36, lineHeight: '18px' }}
          data-testid="pallet-tags-status"
        >
          {error || (printers.isError ? 'The print server is not answering on this computer.' : '3 x 2 labels')}
        </Typography>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose} disabled={busy} sx={{ textTransform: 'none' }}>
          Cancel
        </Button>
        <Button
          variant="contained"
          onClick={print}
          disabled={busy || !picked.length}
          data-testid="pallet-tags-print"
          sx={{ textTransform: 'none', fontWeight: 700, minWidth: 120 }}
        >
          {busy ? 'Printing…' : `Print ${picked.length}`}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
