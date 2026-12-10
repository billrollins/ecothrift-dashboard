import { AddPhoto } from '../../photos/AddPhoto';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  IconButton,
  FormControl,
  InputLabel,
  MenuItem,
  MobileStepper,
  Paper,
  Select,
  Switch,
  TextField,
  Typography,
  useTheme,
  alpha,
} from '@mui/material';
import Mic from '@mui/icons-material/Mic';
import DeleteOutline from '@mui/icons-material/DeleteOutline';
import { ConfirmDialog } from '../../common/ConfirmDialog';


import { useEffect, useState } from 'react';

import type { PalletSideId, ReceivingDetailDTO } from '../../../types/inventory.types';
import type { PendingPhotoKind } from '../../../services/receiving/receivingClient';
import { PALLET_SIDES } from '../../../services/receiving/receivingClient';
import { useTruckPallets } from '../../../hooks/useTruckPallets';
import { manifestHasPallets } from './nextPallet';
import { ReceivingNextPalletSheet } from './ReceivingNextPalletSheet';
import { ReceivingPalletLabelField } from './ReceivingPalletLabelField';
import { rcvSurface } from './receivingTheme';
import { bolPages, palletSidePhoto, truckPhoto, type BolTruckPickOptions } from '../../../utils/receivingPhotoGallery';

/** What Next pallet records: `record` marks the pallet arrived on the truck's ledger, with its label when known. */
export type NextPalletChoice = { record: true; code?: string } | { record: false };

const SIDE_WORD: Record<string, string> = { front: 'Front', right: 'Right', back: 'Back', left: 'Left' };

/** The one line under the order's header: offline, photos waiting, a dispute, or when it was received. */
export interface ReceivingHeaderNote {
  text: string;
  tone: 'muted' | 'warning' | 'error';
}

interface Props {
  receiving: ReceivingDetailDTO;
  orderLabel: string;
  /** Its line keeps its height when empty, so a note coming or going never moves the page. */
  headerNote?: ReceivingHeaderNote | null;
  step: number;
  /** Pallets received so far (the receiving's pallet count). */
  palletCountInput: number;
  issuesDraft: string;
  uploadingKey: string | null;
  onStepChange: (n: number) => void;
  onReceivedDateChange: (iso: string | null) => void;
  /** Pallets we expect on the truck (the order's count); adds no pallets. */
  onExpectedChange: (n: number) => void;
  onNextPallet: (choice: NextPalletChoice) => void;
  /** Takes back the last pallet when it has no photos (a Next pallet tapped by mistake). */
  onRemoveLastPallet: () => void;
  onConditionChange: (v: NonNullable<ReceivingDetailDTO['condition']>) => void;
  onIssuesDraftChange: (v: string) => void;
  onIssuesBlur: () => void;
  onBolTruckPick: (
    kind: Exclude<PendingPhotoKind, 'pallet_side'>,
    fileList: FileList | File[] | null,
    opts?: BolTruckPickOptions,
  ) => void;
  /** Deletes one photo (Bill 12-10); `what` names it ("Page 2", "Truck photo"). */
  onDeletePhoto: (attachmentId: number, what: string) => void | Promise<void>;
  onPalletPick: (pallet: number, side: PalletSideId, fileList: FileList | File[] | null) => void;
  onDamaged: (palletNumber: number, damaged: boolean) => void;
  onRequestComplete: () => void;
  disabled?: boolean;
}

const STEPS = ['Details', 'BOL / truck', 'Pallets', 'Finish'];

function hasBol(m: ReceivingDetailDTO) {
  return m.attachments.some((a) => a.kind === 'bol');
}
function hasTruck(m: ReceivingDetailDTO) {
  return m.attachments.some((a) => a.kind === 'truck');
}
function palletSideFilled(m: ReceivingDetailDTO, palletNumber: number, side: string) {
  return m.attachments.some(
    (a) => a.kind === 'pallet_side' && a.pallet_number === palletNumber && a.side === side,
  );
}

export default function ReceivingMobileWizard(props: Props) {
  const {
    receiving: m,
    orderLabel,
    headerNote,
    step,
    palletCountInput,
    issuesDraft,
    uploadingKey,
    onStepChange,
    onReceivedDateChange,
    onExpectedChange,
    onNextPallet,
    onRemoveLastPallet,
    onConditionChange,
    onIssuesDraftChange,
    onIssuesBlur,
    onBolTruckPick,
    onDeletePhoto,
    onPalletPick,
    onDamaged,
    onRequestComplete,
    disabled,
  } = props;

  const theme = useTheme();
  const warnBg = alpha(theme.palette.warning.main, 0.14);
  const bolOk = hasBol(m);
  const bolPageList = bolPages(m);
  // The photo waiting on the delete confirm; `page` is set for a bill of lading page.
  const [toDelete, setToDelete] = useState<{ id: number; what: string; page?: number } | null>(null);
  const truckOk = hasTruck(m);
  const cond = (m.condition || '').trim();
  const locked = !!disabled || !!m.completed_at;
  const received = Math.max(0, palletCountInput || 0);
  const palletNumbersNewestFirst = Array.from({ length: received }, (_, i) => received - i);

  const { data: ledger } = useTruckPallets(m.purchase_order_id);
  const [sheetOpen, setSheetOpen] = useState(false);
  const startNextPallet = () => {
    // The manifest names its pallets: ask which one. Else it is simply the next number.
    if (manifestHasPallets(ledger?.pallets)) setSheetOpen(true);
    else onNextPallet({ record: true });
  };

  const expected = m.expected_pallet_count ?? null;
  const [expectedDraft, setExpectedDraft] = useState(expected ? String(expected) : '');
  useEffect(() => {
    setExpectedDraft(expected ? String(expected) : '');
  }, [expected]);
  const commitExpected = () => {
    // An emptied box is a slip, not "we expect none": put the number back and write nothing.
    if (expectedDraft === '') {
      setExpectedDraft(expected ? String(expected) : '');
      return;
    }
    const n = Number.parseInt(expectedDraft, 10);
    if (Number.isFinite(n) && n !== (expected ?? 0)) onExpectedChange(n);
  };

  function tryDictate() {
    interface Constructable {
      new (): { start(): void; onresult: ((e: { results: Array<Array<{ transcript: string }>> }) => void) | null };
    }
    const W = typeof window !== 'undefined' ? (window as unknown as { SpeechRecognition?: Constructable }) : null;
    const SR =
      W?.SpeechRecognition ??
      ((window as unknown as { webkitSpeechRecognition?: Constructable }).webkitSpeechRecognition);
    if (!SR) return;
    const rec = new SR();
    rec.onresult = (ev: { results: Array<Array<{ transcript: string }>> }) => {
      const text = ev.results?.[0]?.[0]?.transcript ?? '';
      if (!text.trim()) return;
      onIssuesDraftChange((issuesDraft ? `${issuesDraft} ` : '') + text.trim());
    };
    rec.start();
  }

  const noteColor =
    headerNote?.tone === 'warning' ? 'warning.main' : headerNote?.tone === 'error' ? 'error.main' : 'text.secondary';

  return (
    <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', bgcolor: rcvSurface.page }}>
      <Paper
        square
        elevation={0}
        sx={{ px: 2, py: 1, borderBottom: 1, borderColor: 'divider', display: 'flex', alignItems: 'center', gap: 1 }}
      >
        <Box sx={{ flex: 1, minWidth: 0 }}>
          <Typography noWrap sx={{ fontSize: 16, fontWeight: 700, lineHeight: 1.4 }} data-testid="receiving-order-label">
            {orderLabel}
          </Typography>
          <Typography
            noWrap
            sx={{ fontSize: 12, lineHeight: '18px', minHeight: 18, color: noteColor }}
            data-testid="receiving-header-note"
          >
            {headerNote?.text ?? ' '}
          </Typography>
        </Box>
        {/* The same words as the order list's chips. */}
        <Chip
          size="small"
          label={m.completed_at ? 'Received' : 'In progress'}
          color={m.completed_at ? 'success' : 'warning'}
          sx={{ flexShrink: 0, fontWeight: 700 }}
        />
      </Paper>
      <MobileStepper
        variant="dots"
        steps={STEPS.length}
        position="static"
        activeStep={step}
        sx={{ flexGrow: 0 }}
        nextButton={
          <Button size="small" disabled={step >= STEPS.length - 1} onClick={() => onStepChange(step + 1)}>
            Next
          </Button>
        }
        backButton={
          <Button size="small" disabled={step <= 0} onClick={() => onStepChange(step - 1)}>
            Back
          </Button>
        }
      />
      <Box sx={{ flex: 1, overflow: 'auto', p: 2 }}>
        {step === 0 && (
          <Box>
            <TextField
              label="Received date"
              type="date"
              size="small"
              fullWidth
              value={m.received_date ?? ''}
              disabled={disabled || !!m.completed_at}
              InputLabelProps={{ shrink: true }}
              onChange={(e) => onReceivedDateChange(e.target.value || null)}
            />
            <FormControl fullWidth size="small" sx={{ mt: 2 }} disabled={disabled || !!m.completed_at}>
              <InputLabel id="mb-cond-l">Load condition</InputLabel>
              <Select<string>
                labelId="mb-cond-l"
                label="Load condition"
                value={cond || ''}
                onChange={(e) =>
                  onConditionChange(
                    (e.target.value === ''
                      ? ''
                      : e.target.value) as NonNullable<ReceivingDetailDTO['condition']>,
                  )
                }
              >
                <MenuItem value="">
                  <em>Unset</em>
                </MenuItem>
                <MenuItem value="good">Good</MenuItem>
                <MenuItem value="mixed">Mixed</MenuItem>
                <MenuItem value="damaged">Damaged</MenuItem>
              </Select>
            </FormControl>
            <TextField
              label="Issues / notes"
              fullWidth
              multiline
              minRows={3}
              sx={{ mt: 2 }}
              value={issuesDraft}
              disabled={disabled || !!m.completed_at}
              onChange={(e) => onIssuesDraftChange(e.target.value)}
              onBlur={onIssuesBlur}
            />
            <Button
              sx={{ mt: 1 }}
              size="small"
              startIcon={<Mic />}
              onClick={tryDictate}
              disabled={disabled || !!m.completed_at}
            >
              Dictate issues (when supported)
            </Button>
          </Box>
        )}
        {step === 1 && (
          <Box>
            <Card variant="outlined" sx={{ mb: 2, bgcolor: bolOk ? undefined : warnBg }}>
              <CardContent>
                <Typography fontWeight={600}>BOL {bolOk ? '✓' : ''}</Typography>
                {bolOk ? (
                  // Bill 12-10: a page button replaces that page (the old one is deleted), the bin deletes it;
                  // Add page adds pages.
                  <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0,1fr))', gap: 1, mt: 1 }}>
                    {bolPageList.map((page, i) => (
                      <Box key={page.id} sx={{ display: 'flex', gap: 0.5, minWidth: 0 }}>
                        <AddPhoto
                          fullWidth
                          startIcon={null}
                          variant="contained"
                          disabled={locked || uploadingKey === 'bol'}
                          label={`Page ${i + 1} ✓`}
                          usedWhere="Receiving"
                          sx={{ minHeight: 52, fontWeight: 700, minWidth: 0 }}
                          data-testid={`receiving-bol-page-${i + 1}`}
                          onPhotos={(files) => onBolTruckPick('bol', files, { replacePage: i + 1 })}
                        />
                        <IconButton
                          aria-label={`Delete page ${i + 1}`}
                          disabled={locked || uploadingKey === 'bol'}
                          onClick={() => setToDelete({ id: page.id, what: `Page ${i + 1}`, page: i + 1 })}
                          sx={{ width: 44, flexShrink: 0, borderRadius: 1, border: 1, borderColor: 'divider' }}
                          data-testid={`receiving-bol-delete-page-${i + 1}`}
                        >
                          <DeleteOutline />
                        </IconButton>
                      </Box>
                    ))}
                    <AddPhoto
                      fullWidth
                      startIcon={null}
                      variant="outlined"
                      disabled={locked || uploadingKey === 'bol'}
                      label="Add page"
                      multiple
                      usedWhere="Receiving"
                      sx={{ minHeight: 52, fontWeight: 700 }}
                      data-testid="receiving-bol-add-page"
                      onPhotos={(files) => onBolTruckPick('bol', files)}
                    />
                  </Box>
                ) : (
                  <AddPhoto
                    variant="text"
                    disabled={locked}
                    usedWhere="Receiving"
                    multiple
                    onPhotos={(files) => onBolTruckPick('bol', files)}
                  />
                )}
              </CardContent>
            </Card>
            <Card variant="outlined" sx={{ bgcolor: truckOk ? undefined : warnBg }}>
              <CardContent>
                <Typography fontWeight={600}>Truck / trailer {truckOk ? '✓' : ''}</Typography>
                {/* A photo picked when the truck already has one replaces it (the old one is deleted); the bin
                    deletes it (Bill 12-10). */}
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <AddPhoto
                    variant="text"
                    disabled={disabled || !!m.completed_at}
                    usedWhere="Receiving"
                    label={truckOk ? 'Replace' : undefined}
                    onPhotos={(files) => onBolTruckPick('truck', files)}
                  />
                  {truckOk ? (
                    <IconButton
                      aria-label="Delete truck photo"
                      disabled={locked}
                      onClick={() => {
                        const t = truckPhoto(m);
                        if (t) setToDelete({ id: t.id, what: 'Truck photo' });
                      }}
                      sx={{ width: 44, height: 40, borderRadius: 1, border: 1, borderColor: 'divider' }}
                      data-testid="receiving-truck-delete"
                    >
                      <DeleteOutline />
                    </IconButton>
                  ) : null}
                </Box>
              </CardContent>
            </Card>
          </Box>
        )}
        {step === 2 && (
          <Box>
            {/* The count is what we expect; pallets are added one at a time with Next pallet (#281 phase 2). */}
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 1.5 }}>
              <TextField
                size="small"
                type="number"
                label="Expected"
                sx={{ width: 110 }}
                value={expectedDraft}
                disabled={locked}
                inputProps={{ inputMode: 'numeric', min: 0, max: 99, 'data-testid': 'receiving-expected-pallets' }}
                onChange={(e) => setExpectedDraft(e.target.value.replace(/\D/g, '').slice(0, 2))}
                onBlur={commitExpected}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') (e.target as HTMLInputElement).blur();
                }}
              />
              <Typography sx={{ fontSize: 15, fontWeight: 700 }} data-testid="receiving-pallets-received">
                {received} received
              </Typography>
            </Box>
            <Button
              variant="contained"
              fullWidth
              disabled={locked || received >= 99}
              onClick={startNextPallet}
              sx={{ minHeight: 52, fontSize: 16, fontWeight: 800, mb: 2 }}
              data-testid="receiving-next-pallet"
            >
              Next pallet
            </Button>
            {palletNumbersNewestFirst.map((palletNumber) => {
              const dmg = m.pallets.find((p) => p.pallet_number === palletNumber)?.damaged ?? false;
              const hasPhotos = m.attachments.some(
                (a) => a.kind === 'pallet_side' && a.pallet_number === palletNumber,
              );
              const canRemove = palletNumber === received && !hasPhotos && !locked;
              return (
                <Card key={palletNumber} variant="outlined" sx={{ mb: 2 }} data-testid={`receiving-pallet-${palletNumber}`}>
                  <CardContent>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1, minHeight: 36 }}>
                      <Typography fontWeight={800} sx={{ flex: 1 }}>
                        Pallet {palletNumber}
                      </Typography>
                      {canRemove ? (
                        <Button size="small" color="inherit" onClick={onRemoveLastPallet}>
                          Remove
                        </Button>
                      ) : null}
                      <Typography component="label" sx={{ fontSize: 13, display: 'flex', alignItems: 'center' }}>
                        Damaged
                        <Switch
                          size="small"
                          checked={dmg}
                          disabled={locked}
                          onChange={(_, chk) => onDamaged(palletNumber, chk)}
                        />
                      </Typography>
                    </Box>
                    <Box sx={{ mx: '-10px', mb: 1 }}>
                      <ReceivingPalletLabelField orderId={m.purchase_order_id} palletNumber={palletNumber} arrivedOnly />
                    </Box>
                    <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0,1fr))', gap: 1 }}>
                      {PALLET_SIDES.map((side) => {
                        const pk = `${palletNumber}-${side}`;
                        const filled = palletSideFilled(m, palletNumber, side);
                        const uploading = uploadingKey === pk;
                        const sidePhoto = filled ? palletSidePhoto(m, palletNumber, side) : undefined;
                        const sideWord = SIDE_WORD[side] ?? side;
                        return (
                          // The bin's place is kept when the side is empty, so a photo never moves the buttons.
                          <Box key={pk} sx={{ display: 'flex', gap: 0.5, minWidth: 0 }}>
                            <AddPhoto
                              fullWidth
                              startIcon={null}
                              variant={filled ? 'contained' : 'outlined'}
                              disabled={disabled || uploading || !!m.completed_at}
                              label={`${sideWord}${filled ? ' ✓' : ''}`}
                              usedWhere="Receiving"
                              multiple
                              sx={{ minHeight: 52, fontWeight: 700, minWidth: 0 }}
                              onPhotos={(files) => void onPalletPick(palletNumber, side as PalletSideId, files)}
                            />
                            <IconButton
                              aria-label={`Delete pallet ${palletNumber} ${sideWord.toLowerCase()} photo`}
                              disabled={locked || uploading || !sidePhoto}
                              onClick={() =>
                                sidePhoto &&
                                setToDelete({ id: sidePhoto.id, what: `Pallet ${palletNumber} ${sideWord.toLowerCase()} photo` })
                              }
                              sx={{
                                width: 44, flexShrink: 0, borderRadius: 1, border: 1, borderColor: 'divider',
                                visibility: sidePhoto ? 'visible' : 'hidden',
                              }}
                              data-testid={`receiving-side-delete-${palletNumber}-${side}`}
                            >
                              <DeleteOutline />
                            </IconButton>
                          </Box>
                        );
                      })}
                    </Box>
                  </CardContent>
                </Card>
              );
            })}
            <ReceivingNextPalletSheet
              open={sheetOpen}
              palletNumber={received + 1}
              ledgerPallets={ledger?.pallets}
              onClose={() => setSheetOpen(false)}
              onChoose={(code) => {
                setSheetOpen(false);
                onNextPallet(code ? { record: true, code } : { record: false });
              }}
            />
          </Box>
        )}
        {step === 3 && (
          <Box>
            <Typography variant="body2" gutterBottom>
              Complete records receiving and marks the order delivered with your received-on date (or today).
            </Typography>
            <Button
              variant="contained"
              fullWidth
              disabled={disabled || !!m.completed_at || !(palletCountInput > 0) || !cond}
              onClick={onRequestComplete}
            >
              Complete & deliver
            </Button>
          </Box>
        )}
      </Box>
      <ConfirmDialog
        open={toDelete != null}
        title={`Delete ${toDelete?.what.toLowerCase() ?? ''}?`}
        message={
          toDelete?.page
            ? 'The bill of lading page is deleted for good. The pages after it move up.'
            : 'The photo is deleted for good.'
        }
        confirmLabel={toDelete?.page ? 'Delete page' : 'Delete photo'}
        severity="error"
        onCancel={() => setToDelete(null)}
        onConfirm={() => {
          const target = toDelete;
          setToDelete(null);
          if (target) void onDeletePhoto(target.id, target.what);
        }}
      />
    </Box>
  );
}
