/** The label loaded in a printer: the everyday ones by name first (Weekly Bins...), then every other size and color. */
import { Box, ListSubheader, MenuItem, TextField } from '@mui/material';
import {
  COMMON_LABELS, LABEL_COLORS, labelKey, labelName, labelWords, type LabelColor, type LabelSizeKey, type LoadedLabel,
} from '../../printing/workspace';

const SIZES: LabelSizeKey[] = ['1.5x1', '2.25x1.25', '3x2'];
const OTHERS: LoadedLabel[] = SIZES.flatMap((size) => (Object.keys(LABEL_COLORS) as LabelColor[]).map((color) => ({ size, color })))
  .filter((l) => !labelName(l));

function Words({ label }: { label: LoadedLabel }) {
  const name = labelName(label);
  return (
    <Box component="span" sx={{ display: 'flex', alignItems: 'center', gap: 1, minWidth: 0 }}>
      <Box component="span" sx={{ width: 22, height: 14, flexShrink: 0, borderRadius: 0.5, border: '1px solid rgba(0,0,0,0.35)',
        bgcolor: LABEL_COLORS[label.color].hex }} />
      <Box component="span" sx={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
        {name && <b>{name} · </b>}{labelWords(label)}
      </Box>
    </Box>
  );
}

export function LoadedLabelSelect({ value, onChange, disabled }: {
  value: LoadedLabel; onChange: (l: LoadedLabel) => void; disabled?: boolean;
}) {
  const row = (l: LoadedLabel) => <MenuItem key={labelKey(l)} value={labelKey(l)}><Words label={l} /></MenuItem>;
  return (
    <TextField select fullWidth size="small" label="Label loaded" value={labelKey(value)} disabled={disabled}
      SelectProps={{ renderValue: () => <Words label={value} />, MenuProps: { PaperProps: { sx: { maxHeight: 420 } } } }}
      onChange={(e) => {
        const [size, color] = e.target.value.split('|');
        onChange({ size: size as LabelSizeKey, color: color as LabelColor });
      }}>
      {COMMON_LABELS.map(row)}
      <ListSubheader sx={{ lineHeight: '32px' }}>Other labels</ListSubheader>
      {OTHERS.map(row)}
    </TextField>
  );
}
