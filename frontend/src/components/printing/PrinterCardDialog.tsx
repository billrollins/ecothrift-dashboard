/** Add or change one printer (Bill 12-17, #322): the printer in Windows, its brand, its number, the label loaded in it. */
import { useState } from 'react';
import { Button, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, TextField } from '@mui/material';
import type { PrinterInfo } from '../../services/localPrintService';
import {
  COMMON_LABELS, LABEL_BRANDS, RECEIPT_BRANDS, nextNumber, type LoadedLabel, type PrinterBrand, type PrinterCard,
} from '../../printing/workspace';
import { LoadedLabelSelect } from './LoadedLabelSelect';

const isLabelBrand = (b: string) => (LABEL_BRANDS as readonly string[]).includes(b);

/** A first guess from the Windows name: "Rollo Printer" is a Rollo, "POS-80C" a Munbyn. */
function guessBrand(name: string): PrinterBrand | '' {
  const n = name.toLowerCase();
  const all: PrinterBrand[] = [...LABEL_BRANDS, ...RECEIPT_BRANDS];
  return all.find((b) => n.includes(b.toLowerCase())) ?? (/pos-?80|receipt/.test(n) ? 'Munbyn' : '');
}

export function PrinterCardDialog({ card, cards, printers, busy, onSave, onRemove, onClose }: {
  card: PrinterCard | null; cards: PrinterCard[]; printers: PrinterInfo[]; busy: boolean;
  onSave: (card: PrinterCard) => void; onRemove: () => void; onClose: () => void;
}) {
  const others = cards.filter((c) => c.name !== card?.name);
  const free = printers.filter((p) => !others.some((c) => c.name === p.name));
  const [name, setName] = useState(card?.name ?? '');
  const [brand, setBrand] = useState<PrinterBrand | ''>(card?.brand ?? '');
  const [number, setNumber] = useState(card?.number ?? nextNumber(cards));
  const [label, setLabel] = useState<LoadedLabel>(
    card?.size && card.color ? { size: card.size, color: card.color } : { size: COMMON_LABELS[0].size, color: COMMON_LABELS[0].color },
  );
  const numbers = Array.from({ length: 12 }, (_, i) => i + 1).filter((n) => !others.some((c) => c.number === n));
  const save = () => {
    if (!name || !brand) return;
    onSave({ name, brand, number, ...(isLabelBrand(brand) ? { ...label, send_size: card?.send_size ?? false } : {}) });
  };
  return (
    <Dialog open onClose={onClose} maxWidth={false} PaperProps={{ sx: { width: 440, height: 440 } }}>
      <DialogTitle>{card ? `Printer #${card.number}` : 'Add printer'}</DialogTitle>
      <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        <TextField select fullWidth size="small" label="Printer in Windows" value={name} sx={{ mt: 1 }}
          onChange={(e) => { setName(e.target.value); if (!brand) setBrand(guessBrand(e.target.value)); }}>
          {card && !free.some((p) => p.name === card.name) && <MenuItem value={card.name}>{card.name} (not found)</MenuItem>}
          {free.map((p) => <MenuItem key={p.name} value={p.name}>{p.name}</MenuItem>)}
        </TextField>
        <TextField select fullWidth size="small" label="Brand" value={brand} onChange={(e) => setBrand(e.target.value as PrinterBrand)}>
          {LABEL_BRANDS.map((b) => <MenuItem key={b} value={b}>{b} (labels)</MenuItem>)}
          {RECEIPT_BRANDS.map((b) => <MenuItem key={b} value={b}>{b} (receipts)</MenuItem>)}
        </TextField>
        <TextField select fullWidth size="small" label="Printer #" value={number} onChange={(e) => setNumber(Number(e.target.value))}>
          {numbers.map((n) => <MenuItem key={n} value={n}>{n}</MenuItem>)}
        </TextField>
        {/* Always in place, so the window never moves: a receipt printer has no label to pick. */}
        <LoadedLabelSelect value={label} onChange={setLabel} disabled={!isLabelBrand(brand)} />
      </DialogContent>
      <DialogActions>
        {card && <Button color="error" onClick={onRemove} disabled={busy} sx={{ mr: 'auto' }}>Remove</Button>}
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={save} disabled={busy || !name || !brand}>Save</Button>
      </DialogActions>
    </Dialog>
  );
}
