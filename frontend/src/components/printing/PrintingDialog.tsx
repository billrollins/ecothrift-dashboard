/** The Printing window: the same screen as Settings > Printing, opened from the sidebar foot and from THE BINS. */
import { Dialog, DialogContent, DialogTitle, IconButton, useMediaQuery, useTheme } from '@mui/material';
import { IconClose as Close } from '../../icons/ecoIcons';
import { PrintingSurface } from './PrintingSurface';

export function PrintingDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const theme = useTheme();
  const phone = useMediaQuery(theme.breakpoints.down('sm'));
  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="md" fullScreen={phone}>
      <DialogTitle sx={{ pr: 6 }}>
        Printing
        <IconButton aria-label="Close" onClick={onClose} sx={{ position: 'absolute', right: 8, top: 8 }}>
          <Close />
        </IconButton>
      </DialogTitle>
      <DialogContent dividers sx={{ bgcolor: 'grey.50' }}>
        <PrintingSurface />
      </DialogContent>
    </Dialog>
  );
}
