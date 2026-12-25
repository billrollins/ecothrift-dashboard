/**
 * What Needs attention asks before a row is done: another New Price (one field), or a yes when many labels will print.
 * A New Price can also go without its tags then: for a rack of hundreds one sign does it.
 * One of each for the whole page. They fade out rather than vanish, so the second click of a double click never lands
 * on a row under them.
 */
import { useState } from 'react';
import {
  Button, Dialog, DialogActions, DialogContent, DialogTitle, InputAdornment, Popover, Stack, TextField, Typography,
} from '@mui/material';
import type { AttentionRow, RetailAction } from '../../api/retail.api';
import { formatNumber } from '../../utils/format';
import { binsLook, shortMoney, typedPrice, type RowHandlers } from './attentionRow';
import type { RowWork } from './attentionWork';

export interface Question {
  /** False while it fades out: it takes no more answers. */
  open: boolean;
  row: AttentionRow;
  action: RetailAction;
  /** The New Price to say yes to. */
  price?: string;
  /** Another New Price is typed here; without it the question is how many labels. */
  anchor?: HTMLElement;
  /** The row is done already: only its labels print. */
  again?: RowWork;
}

export function AttentionAsk({ question, onClose, onPrice, onYes, onPrint }: {
  question: Question | null; onClose: () => void; onPrice: RowHandlers['act']; onYes: RowHandlers['act'];
  onPrint: RowHandlers['printAgain'];
}) {
  if (!question) return null;
  const { open, row, action, price, anchor, again } = question;
  const bins = action === 'bins';
  const labels = again?.done?.done ?? row.units_all;
  return (
    <>
      <Popover
        open={open && !!anchor} anchorEl={anchor} onClose={onClose}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }} transformOrigin={{ vertical: 'top', horizontal: 'right' }}
      >
        <PriceField now={row.price} onPrice={(typed) => { if (open && anchor) onPrice(row, 'price', typed); }} />
      </Popover>
      {/* A click outside does not close it: it may be the second click of a double click on the row's button. */}
      <Dialog open={open && !anchor} onClose={(_e, why) => { if (why !== 'backdropClick') onClose(); }} maxWidth="xs" fullWidth>
        <DialogTitle sx={{ fontWeight: 800 }}>{formatNumber(labels)} {bins ? 'pink labels' : 'price tags'} will print</DialogTitle>
        <DialogContent><Typography noWrap title={row.title}>{row.title}</Typography></DialogContent>
        <DialogActions sx={{ px: 3, pb: 2, flexWrap: 'wrap', rowGap: 1 }}>
          <Button color="inherit" onClick={onClose} sx={{ textTransform: 'none' }}>Cancel</Button>
          {bins || again ? null : (
            <Button onClick={() => { if (open) onYes(row, action, price, true); }} sx={{ textTransform: 'none', fontWeight: 700 }}>
              New Price, no tags
            </Button>
          )}
          <Button
            variant="contained" disableElevation
            onClick={() => { if (open) { if (again) onPrint(row, again); else onYes(row, action, price); } }}
            sx={[{ textTransform: 'none', fontWeight: 800 }, bins && binsLook(true)]}
          >
            {again ? 'Print' : bins ? 'THE BINS' : `New Price ${shortMoney(price ?? '')}`}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

/** Another Price than the pick's: type it, Enter. */
function PriceField({ now, onPrice }: { now: string; onPrice: (price: string) => void }) {
  const [text, setText] = useState('');
  const price = typedPrice(text, now);
  return (
    <Stack component="form" direction="row" spacing={1} sx={{ p: 1.5 }}
      onSubmit={(e) => { e.preventDefault(); if (price) onPrice(price); }}>
      <TextField
        autoFocus size="small" value={text} onChange={(e) => setText(e.target.value)} error={!!text.trim() && !price}
        InputProps={{ startAdornment: <InputAdornment position="start">$</InputAdornment> }}
        inputProps={{ 'aria-label': 'New Price', inputMode: 'decimal', autoComplete: 'off' }} sx={{ width: 130 }}
      />
      <Button type="submit" variant="contained" disableElevation disabled={!price} sx={{ textTransform: 'none', fontWeight: 800 }}>
        New Price
      </Button>
    </Stack>
  );
}
