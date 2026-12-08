import { useEffect, useState } from 'react';
import {
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  List,
  ListItemButton,
  TextField,
  Typography,
} from '@mui/material';
import { searchLightBoxLines, type LightBoxCandidate, type LightBoxKind } from '../../../api/lightbox.api';
import { useIsMobileLayout } from '../../../hooks/useIsMobileLayout';

function label(row: LightBoxCandidate): string {
  return row.kind === 'line' ? `Line ${row.row_number ?? ''}`.trim() : 'On file';
}

function facts(row: LightBoxCandidate): string {
  return [
    row.brand,
    row.price ? `Price $${row.price}` : '',
    row.retail ? `Retail $${row.retail}` : '',
    row.left != null ? `${row.left} left` : '',
    row.upc,
  ].filter(Boolean).join(' · ');
}

/**
 * After No: which one is it? The AI's other candidates first; typing searches every line of the truck (words, a line
 * number or a code). One shape whatever it lists: the list scrolls inside the window.
 */
export function WhichOneDialog({ open, order, others, pickedNone, busy, onClose, onChoose }: {
  open: boolean;
  order?: number;
  others: LightBoxCandidate[];
  /** The pick itself was "not on the manifest": that button would not be a correction. */
  pickedNone: boolean;
  busy: boolean;
  onClose: () => void;
  onChoose: (kind: LightBoxKind, id: number | null) => void;
}) {
  const phone = useIsMobileLayout();
  const [q, setQ] = useState('');
  const [found, setFound] = useState<LightBoxCandidate[] | null>(null);

  useEffect(() => {
    const text = q.trim();
    if (text.length < 2) {
      setFound(null);
      return undefined;
    }
    let cancelled = false;
    const timer = window.setTimeout(() => {
      searchLightBoxLines(text, order)
        .then((rows) => { if (!cancelled) setFound(rows); })
        .catch(() => { if (!cancelled) setFound([]); });
    }, 250);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [q, order]);

  const rows = found ?? others;
  return (
    <Dialog
      open={open}
      onClose={onClose}
      fullScreen={phone}
      fullWidth
      maxWidth="sm"
      data-testid="lightbox-which"
      slotProps={{ paper: { sx: phone ? undefined : { height: 620 } } }}
    >
      <DialogTitle sx={{ fontWeight: 800, pb: 1 }}>Which one is it?</DialogTitle>
      <Box sx={{ px: 3, pb: 1.5 }}>
        <TextField
          size="small"
          fullWidth
          autoFocus={!phone}
          placeholder="Search this truck"
          value={q}
          onChange={(event) => setQ(event.target.value)}
          slotProps={{ htmlInput: { 'data-testid': 'lightbox-which-search', 'aria-label': 'Search this truck' } }}
        />
      </Box>
      <DialogContent dividers sx={{ p: 0 }}>
        {rows.length ? (
          <List disablePadding>
            {rows.map((row) => (
              <ListItemButton
                key={`${row.kind}-${row.id}`}
                divider
                disabled={busy}
                onClick={() => onChoose(row.kind, row.id ?? null)}
                data-testid="lightbox-which-row"
                sx={{ display: 'block', py: 1 }}
              >
                <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>{label(row)}</Typography>
                <Typography sx={{ fontWeight: 700, lineHeight: 1.25 }}>{row.title}</Typography>
                <Typography variant="body2" color="text.secondary" noWrap>{facts(row)}</Typography>
              </ListItemButton>
            ))}
          </List>
        ) : (
          <Typography color="text.secondary" sx={{ p: 3 }}>{found ? 'Nothing found.' : 'Search for the line.'}</Typography>
        )}
      </DialogContent>
      <DialogActions sx={{ justifyContent: 'space-between', px: 3, py: 1.5 }}>
        <Button color="inherit" onClick={onClose} sx={{ minHeight: 44 }}>Back</Button>
        <Button
          variant="contained"
          disabled={busy || pickedNone}
          onClick={() => onChoose('none', null)}
          sx={{ minHeight: 44, fontWeight: 800 }}
          data-testid="lightbox-which-none"
        >
          Not on the manifest
        </Button>
      </DialogActions>
    </Dialog>
  );
}
