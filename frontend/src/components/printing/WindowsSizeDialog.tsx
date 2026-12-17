/**
 * "Do this to get your Windows settings correct" (Bill 12-17, #322): one label printer, the numbers to type, four steps,
 * and what Windows says now. The printer drivers take millimeters. Where the driver takes the size with each label, one
 * switch skips the steps.
 */
import { Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, Stack, Switch, Typography } from '@mui/material';
import { LABEL_PRESETS } from '../../printing/labelSize';
import { labelWords, type LabelCard } from '../../printing/workspace';

const mm = (inches: number) => Math.round(inches * 25.4);

/** Where each brand keeps its label size in Windows. */
const STEPS: Record<string, (w: number, h: number) => string[]> = {
  Rollo: (w, h) => [
    `Make a new label size: width ${w} mm, height ${h} mm. Save it.`,
    'Open Layout, then Advanced. Under Paper Size, pick the size you made. Press OK.',
  ],
  Nelko: (w, h) => [
    `Open Page Setup. Make a new label size: width ${w} mm, height ${h} mm. Save it.`,
    'Pick the size you made. Press OK.',
  ],
};

export function windowsWords(card: LabelCard): { ok: boolean; text: string } {
  const w = card.windows;
  if (card.send_size && w?.takes_size) return { ok: true, text: 'Dash sends the size' };
  if (!w || w.state === 'unknown') return { ok: false, text: 'Windows size not readable' };
  const size = `${w.w_in} x ${w.h_in}`;
  if (w.state === 'ok') return { ok: true, text: 'Windows size is right' };
  return { ok: false, text: w.state === 'turned' ? 'Turned in Windows' : `Windows is set to ${size}` };
}

export function WindowsSizeDialog({ card, checking, onCheck, onTest, onSendSize, onClose }: {
  card: LabelCard; checking: boolean; onCheck: () => void; onTest: () => void;
  onSendSize: (on: boolean) => void; onClose: () => void;
}) {
  const preset = LABEL_PRESETS.find((p) => p.key === card.size)!;
  const [w, h] = [mm(preset.w_in), mm(preset.h_in)];
  const now = windowsWords(card);
  const steps = [
    `Open Windows Settings > Bluetooth & devices > Printers & scanners > ${card.name} > Printing preferences.`,
    ...STEPS[card.brand](w, h),
    card.windows?.state === 'turned' ? 'Change Orientation (Portrait or Landscape). Press OK, then Check again.' : 'Press Check again here.',
  ];
  return (
    <Dialog open onClose={onClose} maxWidth={false} PaperProps={{ sx: { width: 560, height: 560 } }}>
      <DialogTitle sx={{ pb: 1 }}>Windows size · #{card.number} {card.brand}</DialogTitle>
      <DialogContent dividers sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        <Stack direction="row" spacing={2} alignItems="stretch">
          {[['Width', w], ['Height', h]].map(([word, n]) => (
            <Box key={word} sx={{ flex: 1, border: '1px solid', borderColor: 'divider', borderRadius: 1, textAlign: 'center', py: 1 }}>
              <Typography variant="caption" color="text.secondary">{word}</Typography>
              <Typography variant="h4" fontWeight={800}>{n} mm</Typography>
            </Box>
          ))}
          <Box sx={{ flex: 1.2, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
            <Typography fontWeight={700}>{labelWords(card)}</Typography>
            <Typography variant="body2" fontWeight={700} color={now.ok ? 'success.main' : 'error.main'}>{now.text}</Typography>
          </Box>
        </Stack>
        <Box component="ol" sx={{ m: 0, pl: 3, '& li': { mb: 1 } }}>
          {steps.map((s) => <Typography component="li" key={s}>{s}</Typography>)}
        </Box>
        <Box sx={{ mt: 'auto' }}>
          <FormControlLabel
            control={<Switch checked={!!card.send_size} disabled={!card.windows?.takes_size} onChange={(e) => onSendSize(e.target.checked)} />}
            label={card.windows?.takes_size ? 'Skip the steps: Dash sends the size with each label' : 'This printer needs the steps above'}
          />
        </Box>
      </DialogContent>
      <DialogActions>
        <Button onClick={onTest}>Test</Button>
        <Button onClick={onCheck} disabled={checking}>Check again</Button>
        <Button variant="contained" onClick={onClose}>Done</Button>
      </DialogActions>
    </Dialog>
  );
}
