import { Box, Button, Dialog, Stack, Typography } from '@mui/material';

import { tp } from '../../i18n/pos';

/**
 * Check ID (owner 2026-12-18, Dash Update #327): an 18+ item is on the sale. It comes up when the item is rung, once
 * per sale; one tap says the ID was checked, and payment waits for that tap. "Not now" closes it; paying opens it again.
 *
 * The tap must be a real tap or click: a scanner types into whatever has the focus and ends with Enter, so a key press
 * never counts as "ID checked".
 */
export default function IdCheckDialog({
  open, items, pending, lang, onChecked, onLater,
}: {
  open: boolean;
  /** The 18+ lines' names. */
  items: string[];
  pending: boolean;
  lang: string | null | undefined;
  onChecked: () => void;
  onLater: () => void;
}) {
  return (
    <Dialog open={open} onClose={onLater} maxWidth="xs" fullWidth data-testid="id-check-dialog">
      <Box sx={{ p: 3, textAlign: 'center' }}>
        <Stack direction="row" spacing={1.5} alignItems="center" justifyContent="center">
          <Box sx={{ bgcolor: 'error.main', color: '#fff', fontWeight: 900, fontSize: 22, borderRadius: 1, px: 1.25, py: 0.25 }}>
            18+
          </Box>
          <Typography variant="h4" fontWeight={900}>{tp('checkId', lang)}</Typography>
        </Stack>
        {/* Fixed height: one item or five, the buttons stay where they are. */}
        <Box sx={{ height: 72, mt: 2, overflow: 'auto' }}>
          {items.map((name, i) => (
            <Typography key={`${i}-${name}`} noWrap fontWeight={600}>{name}</Typography>
          ))}
        </Box>
        <Button
          variant="contained" color="success" fullWidth size="large" disabled={pending} data-testid="id-checked"
          onClick={(e) => { if (e.detail > 0) onChecked(); }}
          sx={{ mt: 2, minHeight: 72, fontSize: '1.3rem', fontWeight: 800 }}
        >
          {tp('idChecked', lang)}
        </Button>
        <Button fullWidth size="large" onClick={onLater} sx={{ mt: 1 }} data-testid="id-check-later">
          {tp('notNow', lang)}
        </Button>
      </Box>
    </Dialog>
  );
}
