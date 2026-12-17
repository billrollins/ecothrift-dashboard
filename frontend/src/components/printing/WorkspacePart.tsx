/**
 * This computer's workspace (Bill 12-17, #322): its name, and one card per printer with the label loaded in it. Changing a
 * roll is two taps: the label on the card, then the new label. Every tag then prints on the printer with its label.
 */
import { useState } from 'react';
import { Box, Button, MenuItem, Stack, TextField, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { IconAdd as Add, IconPrint as Print } from '../../icons/ecoIcons';
import {
  AREAS, isLabelPrinter, LABEL_COLORS, targetOf, type Area, type LabelCard, type PrinterCard, type Workspace,
} from '../../printing/workspace';
import { SAMPLE_BIN_TAG } from '../../printing/binTag';
import { lastPrintedTag, reprintLastTag, SAMPLE_PERKS_TAG } from '../../printing/printTags';
import { localPrintService, type PrinterInfo } from '../../services/localPrintService';
import { LoadedLabelSelect } from './LoadedLabelSelect';
import { PrinterCardDialog } from './PrinterCardDialog';
import { RECEIPT_SAMPLES } from './receiptSamples';
import type { useWorkspace } from './useWorkspace';
import { WindowsSizeDialog, windowsWords } from './WindowsSizeDialog';

export function WorkspacePart({ ws, api }: { ws: Workspace; api: ReturnType<typeof useWorkspace> }) {
  const { enqueueSnackbar } = useSnackbar();
  const { data: printers = [] } = useQuery<PrinterInfo[]>({
    queryKey: ['ps-printers'], queryFn: () => localPrintService.listPrinters(), retry: false,
  });
  /** The printer being changed, by its Windows name; '' = a new one. */
  const [editing, setEditing] = useState<string | null>(null);
  const [fixing, setFixing] = useState<string | null>(null);
  const [testing, setTesting] = useState('');
  const save = (change: Partial<Workspace>, done?: () => void) => api.save.mutate({ ...ws, ...change }, { onSuccess: done });
  const saveCard = (was: string, card: PrinterCard, done?: () => void) =>
    save({ printers: [...ws.printers.filter((c) => c.name !== was), card] }, done);

  const test = async (key: string, words: string, job: () => Promise<{ success: boolean; message?: string; error?: string }>) => {
    setTesting(key);
    try {
      const r = await job();
      if (!r.success) throw new Error([r.message, r.error].filter(Boolean).join(': '));
      enqueueSnackbar(`${words}: sent`, { variant: 'success' });
    } catch (err) {
      enqueueSnackbar(`${words} did not print: ${err instanceof Error ? err.message : String(err)}`, { variant: 'error' });
    } finally {
      setTesting('');
    }
  };
  /** The real thing that label is for: a price tag on green, a bin label on pink, else the frame and ruler. */
  const testLabel = (card: LabelCard) => test(card.name, `Test on #${card.number}`, () => {
    const sample = card.color === 'pink' ? { kind: 'bin' as const, data: SAMPLE_BIN_TAG }
      : card.color === 'green' ? { kind: 'perks' as const, data: SAMPLE_PERKS_TAG } : { kind: 'test' as const, data: {} };
    return localPrintService.printTags({
      tags: [{ kind: sample.kind, data: sample.data as unknown as Record<string, unknown>, doc_name: 'Test label' }], ...targetOf(card),
    });
  });
  const reprint = () => test('last', 'Reprint', async () => {
    const r = await reprintLastTag();
    return { success: r.printed > 0 && !r.failed, message: r.error };
  });

  const area: Area | '' = ws.area;
  const fixCard = ws.printers.find((c) => c.name === fixing);
  return (
    <Box>
      <Stack direction="row" spacing={1.5} alignItems="center" useFlexGap sx={{ flexWrap: 'wrap', mb: 1.5 }}>
        <Typography variant="subtitle1" fontWeight={600}>This computer</Typography>
        <TextField select size="small" label="Workspace" value={area} sx={{ width: 150 }}
          onChange={(e) => save({ area: e.target.value as Area, number: 1 })}>
          {(Object.keys(AREAS) as Area[]).map((a) => <MenuItem key={a} value={a}>{a}</MenuItem>)}
        </TextField>
        <TextField select size="small" label="#" value={ws.number} disabled={!area} sx={{ width: 80 }}
          onChange={(e) => save({ number: Number(e.target.value) })}>
          {Array.from({ length: Math.max(area ? AREAS[area] : 1, ws.number) }, (_, i) => i + 1).map((n) => (
            <MenuItem key={n} value={n}>{n}</MenuItem>
          ))}
        </TextField>
        <Button size="small" disabled={!!testing || !lastPrintedTag()} onClick={reprint} sx={{ ml: 'auto', textTransform: 'none' }}>
          Reprint last tag
        </Button>
        <Button size="small" variant="contained" startIcon={<Add />} onClick={() => setEditing('')} sx={{ textTransform: 'none' }}>
          Add printer
        </Button>
      </Stack>
      <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: { xs: '1fr', sm: 'minmax(0, 1fr) minmax(0, 1fr)' } }}>
        {ws.printers.map((card) => {
          const label = isLabelPrinter(card) ? card : null;
          const win = label && windowsWords(label);
          return (
            <Box key={card.name} sx={{ border: '1px solid', borderColor: 'divider', borderLeft: '10px solid',
              borderLeftColor: label ? LABEL_COLORS[label.color].hex : 'grey.400', borderRadius: 1, p: 1.5, height: 152,
              display: 'flex', flexDirection: 'column', gap: 1.25 }}>
              <Stack direction="row" alignItems="center" spacing={1}>
                <Typography fontWeight={800} noWrap>#{card.number} {card.brand}</Typography>
                <Typography variant="caption" color="text.secondary" noWrap sx={{ flex: 1, minWidth: 0 }}>{card.name}</Typography>
                <Button size="small" onClick={() => setEditing(card.name)} sx={{ textTransform: 'none', minWidth: 0 }}>Edit</Button>
              </Stack>
              {label ? (
                <>
                  <LoadedLabelSelect value={label} disabled={api.save.isPending}
                    onChange={(l) => saveCard(card.name, { ...card, ...l })} />
                  <Stack direction="row" alignItems="center" spacing={1} sx={{ mt: 'auto' }}>
                    <Button size="small" variant="outlined" startIcon={<Print />} disabled={!!testing} onClick={() => testLabel(label)}
                      sx={{ textTransform: 'none', whiteSpace: 'nowrap' }}>
                      Test
                    </Button>
                    <Button size="small" color={win!.ok ? 'success' : 'error'} onClick={() => setFixing(card.name)}
                      sx={{ textTransform: 'none', minWidth: 0, justifyContent: 'flex-start' }}>
                      <Box component="span" sx={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {win!.ok ? `✓ ${win!.text}` : `${win!.text} · Fix`}
                      </Box>
                    </Button>
                  </Stack>
                </>
              ) : (
                <>
                  <Typography color="text.secondary">Receipts</Typography>
                  <Stack direction="row" spacing={1} sx={{ mt: 'auto' }}>
                    {RECEIPT_SAMPLES.map((s) => (
                      <Button key={s.label} size="small" variant="outlined" startIcon={<Print />} disabled={!!testing}
                        onClick={() => test(card.name, s.label, () => localPrintService.printReceipt(s.data, false, card.name))}
                        sx={{ textTransform: 'none', whiteSpace: 'nowrap' }}>
                        {s.label}
                      </Button>
                    ))}
                  </Stack>
                </>
              )}
            </Box>
          );
        })}
      </Box>
      {editing !== null && (
        <PrinterCardDialog key={editing} card={ws.printers.find((c) => c.name === editing) ?? null} cards={ws.printers}
          printers={printers} busy={api.save.isPending} onClose={() => setEditing(null)}
          onSave={(card) => saveCard(editing, card, () => setEditing(null))}
          onRemove={() => save({ printers: ws.printers.filter((c) => c.name !== editing) }, () => setEditing(null))} />
      )}
      {fixCard && isLabelPrinter(fixCard) && (
        <WindowsSizeDialog card={fixCard} checking={api.isFetching} onCheck={() => api.refetch()} onTest={() => testLabel(fixCard)}
          onSendSize={(on) => saveCard(fixCard.name, { ...fixCard, send_size: on })} onClose={() => setFixing(null)} />
      )}
    </Box>
  );
}
