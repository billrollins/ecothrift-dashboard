/**
 * A scanned item that is marked sold keeps its Price. The scan goes on with an unsold copy of it, or, when the sale was
 * never finished on the register, a manager puts the item itself back on the shelf. Cancel changes nothing.
 */
import { useState } from 'react';
import { Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle, Stack, Typography } from '@mui/material';
import { duplicateItemForResale, markSoldItemOnShelf } from '../../api/inventory.api';
import type { Item } from '../../types/inventory.types';
import { serverErrorText } from '../../utils/apiError';
import type { Scan } from './quickReprice';

export function SoldDialog({ scan, isManager, onCancel, onItem }: {
  scan: Scan;
  isManager: boolean;
  onCancel: (scan: Scan) => void;
  /** The item to go on with. */
  onItem: (scan: Scan, item: Item) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const goOnWith = async (from: typeof duplicateItemForResale, failed: string) => {
    if (scan.itemId == null) return;
    setError('');
    setBusy(true);
    try {
      onItem(scan, (await from(scan.itemId)).data);
    } catch (err: unknown) {
      setError(serverErrorText((err as { response?: { data?: unknown } })?.response?.data) ?? failed);
      setBusy(false);
    }
  };

  return (
    <Dialog open onClose={busy ? undefined : () => onCancel(scan)} maxWidth="sm" fullWidth>
      <DialogTitle>Item is sold</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ pt: 0.5 }}>
          <Typography variant="body2">
            <strong>{scan.title}</strong>{' '}
            <Typography component="span" fontFamily="monospace" variant="body2">{scan.sku}</Typography>
          </Typography>
          <Typography variant="body2" color="text.secondary">
            A sold item keeps its Price. A copy is a new item on the shelf, with its own SKU and the same product and order.
            {isManager && ' If the sale was never finished on the register, mark this one on the shelf again.'}
          </Typography>
          {error && <Alert severity="warning" onClose={() => setError('')}>{error}</Alert>}
        </Stack>
      </DialogContent>
      <DialogActions sx={{ flexWrap: 'wrap', gap: 1, px: 3, pb: 2 }}>
        <Button onClick={() => onCancel(scan)} disabled={busy}>Cancel</Button>
        {isManager && (
          <Button variant="outlined" disabled={busy} onClick={() => void goOnWith(markSoldItemOnShelf, 'Could not update item.')}>
            Mark on shelf again
          </Button>
        )}
        <Button variant="contained" disabled={busy} onClick={() => void goOnWith(duplicateItemForResale, 'Could not create duplicate.')}>
          {busy ? 'Working…' : `Create unsold copy & ${scan.as.mode === 'ai' ? 'choose' : 'reprice'}`}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
