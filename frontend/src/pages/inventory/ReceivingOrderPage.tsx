import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link as RouterLink, useNavigate, useParams } from 'react-router-dom';
import { Alert, Box, Button, Chip, Typography, LinearProgress } from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { format } from 'date-fns';

import {
  PALLET_SIDES,
  compressImageToJpeg,
  drainPhotoUploadQueue,
  enqueuePendingPhoto,
  pendingCountForOrder,
  saveWizardStep,
  loadWizardStep,
  type PendingPhotoKind,
} from '../../services/receiving/receivingClient';
import {
  completeReceiving,
  createOrderDispute,
  fetchOrdersForReceiving,
  uploadReceivingPhoto,
  deleteReceivingPhoto,
} from '../../api/inventory.api';
import { usePurchaseOrderSurface } from '../../hooks/useInventory';
import { receivingDetailQueryKey, usePatchReceivingMutation, useReceivingDetail } from '../../hooks/useReceiving';
import { LoadingScreen } from '../../components/feedback/LoadingScreen';
import ReceivingDesktopWorkspace from '../../components/inventory/receiving/ReceivingDesktopWorkspace';
import { ReceivingCompleteDialog } from '../../components/inventory/receiving/ReceivingCompleteDialog';
import { rcvSurface } from '../../components/inventory/receiving/receivingTheme';
import ReceivingMobileWizard, {
  type NextPalletChoice,
  type ReceivingHeaderNote,
} from '../../components/inventory/receiving/ReceivingMobileWizard';
import { useRecordTruckPallet, useTakeBackTruckPallet, useTruckPallets } from '../../hooks/useTruckPallets';
import { manifestHasPallets } from '../../components/inventory/receiving/nextPallet';
import { planPalletPhotos } from '../../components/inventory/receiving/palletPick';
import { oldestFirst } from '../../components/inventory/receiving/photoTakenAt';
import type { BolTruckPickOptions } from '../../utils/receivingPhotoGallery';
import { useReceivingTouchLayout } from '../../components/inventory/receiving/useReceivingTouchLayout';
import { PageHead } from '../../components/layout/PageHead';
import type {
  PalletSideId,
  ReceivingDetailDTO,
  ReceivingPatchPayload,
  ReceivingPhotoOverridePayload,
} from '../../types/inventory.types';
import { FLOOR_ORDER_PICKER_PARAMS } from '../../utils/orderPickerDisplay';
import { useSnackbar } from 'notistack';
import { IconBack as ArrowBack } from '../../icons/ecoIcons';

function palletSlotFilled(rec: ReceivingDetailDTO, palletNumber: number, side: string): boolean {
  return rec.attachments.some(
    (a) =>
      a.kind === 'pallet_side' &&
      a.pallet_number === palletNumber &&
      a.side === side,
  );
}

export default function ReceivingOrderPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { enqueueSnackbar } = useSnackbar();
  const queryClient = useQueryClient();
  const oid = Number.isFinite(Number(id)) ? Number(id) : null;
  // Phones and tablets (any width, "desktop site" too) get the steps; a computer gets the workspace (#281).
  const mobile = useReceivingTouchLayout();

  const po = usePurchaseOrderSurface(oid);
  const receivingQ = useReceivingDetail(oid);
  const patchMut = usePatchReceivingMutation(oid);
  const recordPallet = useRecordTruckPallet(oid);
  const takeBackPallet = useTakeBackTruckPallet(oid);
  const ledgerQ = useTruckPallets(oid);

  const [palletCountInput, setPalletCountInput] = useState(0);
  const [issuesDraft, setIssuesDraft] = useState('');
  const [uploadingKey, setUploadingKey] = useState<string | null>(null);
  const [wizardStep, setWizardStep] = useState(0);
  const [pendingUploadsUi, setPendingUploadsUi] = useState(0);

  const m = receivingQ.data;

  useEffect(() => {
    if (!m) return;
    setPalletCountInput(m.received_pallet_count || 0);
    setIssuesDraft(m.issues || '');
  }, [m]);

  useEffect(() => {
    if (!mobile || !oid) return;
    let cancelled = false;
    void loadWizardStep(oid).then((s) => {
      if (!cancelled && s !== null && s !== undefined) setWizardStep(Math.max(0, Math.min(3, s)));
    });
    return () => {
      cancelled = true;
    };
  }, [mobile, oid]);

  useEffect(() => {
    if (!mobile || !oid) return;
    void saveWizardStep(oid, wizardStep);
  }, [wizardStep, mobile, oid]);

  const flushPendingBadge = useCallback(async () => {
    if (!oid) return;
    const n = await pendingCountForOrder(oid);
    setPendingUploadsUi(n);
  }, [oid]);

  useEffect(() => {
    void flushPendingBadge();
  }, [flushPendingBadge, m?.draft_version]);

  const drainOnline = useCallback(async () => {
    if (!oid) return;
    try {
      await drainPhotoUploadQueue(oid, async (blob, meta) => {
        await uploadReceivingPhoto(oid, blob, {
          kind: meta.kind as 'bol' | 'truck' | 'pallet_side',
          client_photo_id: meta.clientPhotoId,
          pallet_number: meta.palletNumber,
          side: meta.side,
          replace: meta.replace,
          page: meta.page,
        });
      });
      await queryClient.invalidateQueries({ queryKey: receivingDetailQueryKey(oid) });
    } catch {
      /* uploads may fail offline */
    }
    await flushPendingBadge();
  }, [oid, queryClient, flushPendingBadge]);

  useEffect(() => {
    void drainOnline();
  }, [drainOnline, oid]);

  useEffect(() => {
    const on = () => void drainOnline();
    window.addEventListener('online', on);
    return () => window.removeEventListener('online', on);
  }, [drainOnline]);

  const sendPatch = useCallback(
    (payload: ReceivingPatchPayload) => {
      patchMut.mutate(payload, {
        onError: (e) => {
          enqueueSnackbar((e as Error)?.message || 'Save failed', { variant: 'error' });
        },
      });
    },
    [patchMut, enqueueSnackbar],
  );

  const buildPalletsFromCount = useCallback(
    (count: number, base: ReceivingDetailDTO | undefined): ReceivingPatchPayload['pallets'] => {
      const existing = new Map((base?.pallets ?? []).map((p) => [p.pallet_number, p.damaged]));
      const out: Array<{ pallet_number: number; damaged: boolean }> = [];
      for (let n = 1; n <= count; n++) {
        out.push({ pallet_number: n, damaged: existing.get(n) ?? false });
      }
      return out;
    },
    [],
  );

  // Phone (#281 phase 2): the count is what we expect; Next pallet adds one received pallet at a time.
  const onExpectedChange = useCallback((n: number) => sendPatch({ expected_pallet_count: n }), [sendPatch]);

  const onNextPallet = useCallback(
    (choice: NextPalletChoice) => {
      const n = (m?.received_pallet_count ?? palletCountInput ?? 0) + 1;
      setPalletCountInput(n);
      patchMut.mutate(
        { received_pallet_count: n, pallets: buildPalletsFromCount(n, m) ?? [] },
        {
          onSuccess: () => {
            if (!choice.record) return;
            recordPallet.mutate(
              { number: n, ...(choice.code ? { code: choice.code } : {}) },
              {
                onError: (err) => {
                  const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
                  enqueueSnackbar(detail || `Pallet ${n} added; its label was not saved.`, { variant: 'warning' });
                },
              },
            );
          },
          onError: (e) => {
            setPalletCountInput(n - 1);
            enqueueSnackbar((e as Error)?.message || 'Could not add the pallet.', { variant: 'error' });
          },
        },
      );
    },
    [buildPalletsFromCount, enqueueSnackbar, m, palletCountInput, patchMut, recordPallet],
  );

  const removing = useRef(false);
  const onRemoveLastPallet = useCallback(async () => {
    const last = m?.received_pallet_count ?? palletCountInput ?? 0;
    if (last < 1 || removing.current) return;
    // Ask the truck pallet list first (#281): it takes the arrival back so the label is offered again, and it refuses
    // a pallet Processing already started. A refusal keeps the pallet; no answer at all (no signal) still removes it.
    removing.current = true;
    try {
      await takeBackPallet.mutateAsync(last);
    } catch (err) {
      const res = (err as { response?: { status?: number; data?: { detail?: string } } })?.response;
      if (res && res.status != null && res.status < 500) {
        enqueueSnackbar(res.data?.detail || `Pallet ${last} stays: it was not taken back.`, { variant: 'warning' });
        return;
      }
    } finally {
      removing.current = false;
    }
    const n = last - 1;
    setPalletCountInput(n);
    sendPatch({ received_pallet_count: n, pallets: buildPalletsFromCount(n, m) ?? [] });
  }, [buildPalletsFromCount, enqueueSnackbar, m, palletCountInput, sendPatch, takeBackPallet]);

  const onDamaged = useCallback(
    (palletNumber: number, damaged: boolean) => {
      const count = m?.received_pallet_count ?? palletCountInput ?? 0;
      const pmap = new Map((m?.pallets ?? []).map((p) => [p.pallet_number, p.damaged]));
      pmap.set(palletNumber, damaged);
      const pallets: Array<{ pallet_number: number; damaged: boolean }> = [];
      for (let n = 1; n <= count; n++) pallets.push({ pallet_number: n, damaged: pmap.get(n) ?? false });
      sendPatch({ received_pallet_count: count, pallets });
    },
    [m, palletCountInput, sendPatch],
  );

  const runPhotoPipeline = useCallback(
    async (
      kind: PendingPhotoKind,
      file: File,
      extra?: { palletNumber?: number; side?: string; replace?: boolean; page?: number },
    ) => {
      if (oid == null || !Number.isFinite(oid)) return;
      const blob = await compressImageToJpeg(file);
      const clientPhotoId = crypto.randomUUID();
      const pk =
        extra?.palletNumber != null && extra?.side
          ? `${extra.palletNumber}-${extra.side}`
          : `${kind}`;
      setUploadingKey(pk);
      try {
        await enqueuePendingPhoto({
          orderId: oid,
          blob,
          clientPhotoId,
          kind,
          palletNumber: extra?.palletNumber,
          side: extra?.side,
          ...(extra?.replace ? { replace: true } : {}),
          ...(extra?.page != null ? { page: extra.page } : {}),
        });
        await drainOnline();
      } finally {
        setUploadingKey(null);
      }
    },
    [drainOnline, oid],
  );

  // Bill 12-10: every photo can be replaced (the old one is deleted) and a bill of lading takes more pages.
  // Truck: a pick on a filled box replaces it. Bill of lading: `replacePage` replaces that page; otherwise each
  // picked photo is a new page, oldest first.
  const onBolTruckPick = useCallback(
    async (kind: 'bol' | 'truck', files: FileList | File[] | null, opts?: BolTruckPickOptions) => {
      const picked = Array.from(files ?? []);
      if (!picked.length || oid == null) return;
      const cur = queryClient.getQueryData<ReceivingDetailDTO>(receivingDetailQueryKey(oid)) ?? m;
      const replacePage = kind === 'bol' ? opts?.replacePage : undefined;
      const truckFilled = kind === 'truck' && !!cur?.attachments.some((a) => a.kind === 'truck');
      const photos = kind === 'bol' && replacePage == null ? await oldestFirst(picked) : picked.slice(0, 1);
      let failed = false;
      for (const f of photos) {
        try {
          await runPhotoPipeline(
            kind,
            f,
            replacePage != null ? { replace: true, page: replacePage } : truckFilled ? { replace: true } : undefined,
          );
        } catch {
          failed = true;
        }
      }
      if (failed) enqueueSnackbar('Photo failed - will retry when online.', { variant: 'warning' });
    },
    [enqueueSnackbar, m, oid, queryClient, runPhotoPipeline],
  );

  // Bill 12-10: any receiving photo can be deleted (`what` names it in the notice: "Page 2", "Truck photo").
  // A bill of lading's later pages move up; a truck or pallet side's hidden older copies go too (server).
  const onDeletePhoto = useCallback(
    async (attachmentId: number, what: string) => {
      if (oid == null) return;
      try {
        await deleteReceivingPhoto(oid, attachmentId);
        enqueueSnackbar(`${what} deleted.`, { variant: 'success' });
      } catch (e) {
        const detail = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
        enqueueSnackbar(detail || `Could not delete: ${what.toLowerCase()}.`, { variant: 'error' });
      }
      await queryClient.invalidateQueries({ queryKey: receivingDetailQueryKey(oid) });
    },
    [enqueueSnackbar, oid, queryClient],
  );

  // One pick of pallet photos (owner 2026-12-09): oldest first, up to 4 on this pallet, the rest 4 to a pallet on the
  // next pallets with no photo yet, then on new pallets (planPalletPhotos). New pallets are added the way Next pallet
  // adds one with no label: recorded on the truck list when the manifest names no pallets.
  const onPalletPick = useCallback(
    async (pallet: number, side: PalletSideId, files: FileList | File[] | null) => {
      const picked = Array.from(files ?? []);
      if (!picked.length || oid == null) return;
      const cur = queryClient.getQueryData<ReceivingDetailDTO>(receivingDetailQueryKey(oid)) ?? m;
      if (!cur) return;
      const photos = picked.length > 1 ? await oldestFirst(picked) : picked;
      const received = cur.received_pallet_count || 0;
      const plan = planPalletPhotos({
        pallet,
        clicked: side,
        sides: PALLET_SIDES as readonly PalletSideId[],
        received,
        isFilled: (p, s) => palletSlotFilled(cur, p, s),
        photos: photos.length,
      });
      if (plan.pallets > received) {
        try {
          await patchMut.mutateAsync({
            received_pallet_count: plan.pallets,
            pallets: buildPalletsFromCount(plan.pallets, cur) ?? [],
          });
        } catch (e) {
          enqueueSnackbar((e as Error)?.message || 'Could not add pallets; the photos were not added.', { variant: 'error' });
          return;
        }
        setPalletCountInput(plan.pallets);
        if (!manifestHasPallets(ledgerQ.data?.pallets)) {
          for (let n = received + 1; n <= plan.pallets; n += 1) {
            await recordPallet.mutateAsync({ number: n }).catch(() => undefined);
          }
        }
      }
      let failed = false;
      for (let i = 0; i < plan.slots.length; i += 1) {
        try {
          const slot = plan.slots[i];
          await runPhotoPipeline('pallet_side', photos[i], { palletNumber: slot.pallet, side: slot.side, replace: slot.replace });
        } catch {
          failed = true;
        }
      }
      if (failed) enqueueSnackbar('Photos saved locally - syncing when connection allows.', { variant: 'info' });
      const left = photos.length - plan.slots.length;
      if (left > 0) {
        enqueueSnackbar(`${left} photo${left === 1 ? '' : 's'} not added: pallets stop at 99.`, { variant: 'warning' });
      }
      if (plan.pallets > received) {
        const added = plan.pallets === received + 1 ? `Pallet ${plan.pallets}` : `Pallets ${received + 1}-${plan.pallets}`;
        enqueueSnackbar(`${added} added for the extra photos.`, { variant: 'success' });
      }
    },
    [
      buildPalletsFromCount, enqueueSnackbar, ledgerQ.data?.pallets, m, oid, patchMut, queryClient, recordPallet,
      runPhotoPipeline,
    ],
  );

  // Same status set + milestone sort as Processing floor picker (for-receiving).
  const pickerOrdersQ = useQuery({
    queryKey: ['ordersForReceiving', 'picker-toolbar', FLOOR_ORDER_PICKER_PARAMS],
    enabled: oid != null && Number.isFinite(oid) && !mobile,
    staleTime: 60_000,
    queryFn: async () => {
      const { data } = await fetchOrdersForReceiving({
        page: 1,
        page_size: FLOOR_ORDER_PICKER_PARAMS.page_size,
      });
      return data;
    },
  });

  const onPalletSet = useCallback(
    (count: number) => {
      setPalletCountInput(count);
      sendPatch({ received_pallet_count: count, pallets: buildPalletsFromCount(count, m) ?? [] });
    },
    [buildPalletsFromCount, m, sendPatch],
  );

  const onBulkPalletPhotos = useCallback(
    async (files: File[]) => {
      if (oid == null || files.length === 0) return;
      const imgs = [...files];
      const count = (
        queryClient.getQueryData<ReceivingDetailDTO>(receivingDetailQueryKey(oid)) ?? m
      )?.received_pallet_count;
      if (!count || count < 1 || !m) return;

      outer: for (let pn = 1; pn <= count && imgs.length > 0; pn++) {
        for (const s of PALLET_SIDES) {
          if (imgs.length === 0) break outer;
          const cur =
            queryClient.getQueryData<ReceivingDetailDTO>(receivingDetailQueryKey(oid)) ?? m;
          if (palletSlotFilled(cur, pn, s)) continue;
          const next = imgs.shift();
          if (!next) break outer;
          try {
            await runPhotoPipeline('pallet_side', next, {
              palletNumber: pn,
              side: s as PalletSideId,
            });
          } catch {
            enqueueSnackbar('Bulk photo failed.', { variant: 'warning' });
            return;
          }
        }
      }
    },
    [oid, queryClient, m, runPhotoPipeline, enqueueSnackbar],
  );

  const intakeDisputeMut = useMutation({
    mutationFn: async ({
      palletNumber,
      subjectPalletId,
    }: {
      palletNumber: number;
      subjectPalletId: number;
    }) => {
      if (oid == null) throw new Error('bad_order');
      const detail = queryClient.getQueryData<ReceivingDetailDTO>(receivingDetailQueryKey(oid));
      if (!detail) throw new Error('no_receiving');
      await createOrderDispute(oid, {
        kind: 'intake',
        title: `Receiving · pallet ${palletNumber}`,
        description: '',
        subject_receiving: detail.id,
        subject_pallet: subjectPalletId,
        payload: { pallet_number: palletNumber, source: 'receiving_ui' },
      });
    },
    onSuccess: () => {
      enqueueSnackbar('Intake dispute opened', { variant: 'success' });
      if (oid != null) {
        void queryClient.invalidateQueries({ queryKey: ['purchaseOrders', oid] });
        void queryClient.invalidateQueries({ queryKey: ['purchaseOrderSurface', oid] });
      }
    },
    onError: () => {
      enqueueSnackbar('Could not open dispute', { variant: 'error' });
    },
  });

  const [completeOpen, setCompleteOpen] = useState(false);

  const completeMut = useMutation({
    mutationFn: async (overrides: ReceivingPhotoOverridePayload[]) => {
      if (oid == null) throw new Error('bad_order');
      await drainOnline();
      await queryClient.invalidateQueries({ queryKey: receivingDetailQueryKey(oid) });
      const res = await completeReceiving(oid, { photo_overrides: overrides });
      return res.data;
    },
    onSuccess: () => {
      if (oid == null) return;
      setCompleteOpen(false);
      enqueueSnackbar('Receiving complete · order delivered', { variant: 'success' });
      void queryClient.invalidateQueries({ queryKey: ['purchaseOrders'] });
      void queryClient.invalidateQueries({ queryKey: receivingDetailQueryKey(oid) });
      void queryClient.invalidateQueries({ queryKey: ['ordersForReceiving'] });
      void flushPendingBadge();
    },
    onError: (err: unknown) => {
      const detail = err as { response?: { data?: { detail?: unknown } | string }; message?: string };
      const raw = detail?.response?.data;
      const msg =
        typeof raw === 'object' && raw && Array.isArray((raw as { detail?: unknown }).detail)
          ? (raw as { detail: string[] }).detail.join('; ')
          : typeof raw === 'object' &&
              raw &&
              typeof (raw as { detail?: string }).detail === 'string'
            ? (raw as { detail: string }).detail
            : 'Complete failed';
      enqueueSnackbar(msg, { variant: 'error' });
    },
  });

  const openCompleteDialog = useCallback(async () => {
    if (oid == null) return;
    await drainOnline();
    await queryClient.invalidateQueries({ queryKey: receivingDetailQueryKey(oid) });
    await queryClient.refetchQueries({ queryKey: receivingDetailQueryKey(oid) });
    setCompleteOpen(true);
  }, [drainOnline, oid, queryClient]);

  const orderLabel = useMemo(() => {
    if (po.data) return `${po.data.order_number} · ${po.data.vendor_name}`;
    return oid ? `Order #${oid}` : '';
  }, [po.data, oid]);

  if (!Number.isFinite(oid)) {
    return <Typography color="error">Invalid order.</Typography>;
  }

  if (receivingQ.isLoading || po.isLoading) return <LoadingScreen />;
  if (receivingQ.error || !m) {
    return <Alert severity="error">Could not load receiving.</Alert>;
  }

  const poSurface = po.data ?? undefined;
  if (!mobile && !poSurface) {
    return (
      <Box sx={{ p: 2, bgcolor: rcvSurface.page }}>
        <Alert severity="error">Could not load order details for receiving.</Alert>
        <Button sx={{ mt: 1 }} variant="text" size="small" onClick={() => navigate('/inventory/orders')}>
          Back to orders
        </Button>
      </Box>
    );
  }

  const completeDialog = (
    <ReceivingCompleteDialog
      open={completeOpen}
      receiving={m}
      loading={completeMut.isPending}
      onClose={() => setCompleteOpen(false)}
      onConfirm={(overrides) => completeMut.mutate(overrides)}
    />
  );

  if (mobile) {
    // Phone and tablet (#281): the way back to the order list sits in the top bar, always in the same spot; the
    // order's one header row carries its state, and one fixed line under it says what needs a look.
    const offline = typeof navigator !== 'undefined' && !navigator.onLine;
    const doneAt = po.data?.receiving_done_at ?? m.completed_at;
    const headerNote: ReceivingHeaderNote | null = offline
      ? { text: 'Offline · photos upload when you are back online', tone: 'warning' }
      : pendingUploadsUi > 0
        ? { text: `${pendingUploadsUi} photo${pendingUploadsUi === 1 ? '' : 's'} waiting to upload`, tone: 'muted' }
        : po.data?.intake_dispute_status === 'active'
          ? { text: 'Intake dispute open', tone: 'error' }
          : doneAt
            ? { text: `Received ${format(new Date(doneAt), 'MMM d, yyyy h:mm a')}`, tone: 'muted' }
            : null;
    return (
      <Box
        sx={{ m: -3, flex: 1, display: 'flex', flexDirection: 'column', position: 'relative', bgcolor: rcvSurface.page }}
        data-testid="receiving-order-phone"
      >
        <PageHead>
          <Button
            component={RouterLink}
            to="/inventory/receiving"
            startIcon={<ArrowBack />}
            data-testid="receiving-back-to-list"
            sx={{ minHeight: 40, px: 1, fontSize: 15, fontWeight: 800, textTransform: 'none', whiteSpace: 'nowrap' }}
          >
            Receiving
          </Button>
        </PageHead>
        {patchMut.isPending || completeMut.isPending ? (
          <Box
            sx={{
              position: 'absolute',
              top: 0,
              left: 0,
              right: 0,
              zIndex: 2,
              pointerEvents: 'none',
              '& .MuiLinearProgress-root': { height: 3 },
            }}
            aria-hidden
          >
            <LinearProgress color="primary" />
          </Box>
        ) : null}
        <ReceivingMobileWizard
          receiving={m}
          orderLabel={orderLabel}
          headerNote={headerNote}
          step={wizardStep}
          onStepChange={setWizardStep}
          palletCountInput={palletCountInput}
          issuesDraft={issuesDraft}
          uploadingKey={uploadingKey}
          onReceivedDateChange={(iso) => sendPatch({ received_date: iso })}
          onExpectedChange={onExpectedChange}
          onNextPallet={onNextPallet}
          onRemoveLastPallet={onRemoveLastPallet}
          onConditionChange={(v) => sendPatch({ condition: v })}
          onIssuesDraftChange={setIssuesDraft}
          onIssuesBlur={() => sendPatch({ issues: issuesDraft })}
          onBolTruckPick={onBolTruckPick}
          onDeletePhoto={onDeletePhoto}
          onPalletPick={onPalletPick}
          onDamaged={onDamaged}
          onRequestComplete={() => void openCompleteDialog()}
          disabled={patchMut.isPending || completeMut.isPending}
        />
        {completeDialog}
      </Box>
    );
  }

  return (
    <Box sx={{ position: 'relative', bgcolor: rcvSurface.page }}>
      {po.data ? (
        <Box
          sx={{
            px: { xs: 1.5, md: 3 },
            py: 1,
            display: 'flex',
            gap: 1,
            flexWrap: 'wrap',
            alignItems: 'center',
            borderBottom: `1px solid ${rcvSurface.panel}`,
          }}
        >
          <Chip
            size="small"
            label={`Receiving track: ${po.data.receiving_status ?? 'not_started'}`}
            color={po.data.receiving_status === 'done' ? 'success' : 'default'}
            variant={po.data.receiving_status === 'active' ? 'filled' : 'outlined'}
          />
          {po.data.receiving_done_at ? (
            <Typography variant="caption" color="text.secondary">
              Completed {format(new Date(po.data.receiving_done_at), 'MMM d, yyyy h:mm a')}
            </Typography>
          ) : null}
          <Chip
            size="small"
            variant="outlined"
            label={`Intake disputes: ${po.data.intake_dispute_status ?? 'none'}`}
          />
        </Box>
      ) : null}

      {poSurface != null && oid != null ? (
          <ReceivingDesktopWorkspace
            receiving={m}
            orderId={oid}
            orderNumberMono={poSurface.order_number}
            vendorDisplay={poSurface.vendor_name}
            descriptionLine={poSurface.description ?? ''}
            eligibleOrders={pickerOrdersQ.data?.results ?? []}
            onPickOrder={(nid) => {
              if (nid !== oid) navigate(`/inventory/receiving/${nid}`);
            }}
            onBackToList={() => navigate('/inventory/orders')}
            issuesDraft={issuesDraft}
            palletCountDraftSynced={palletCountInput}
            uploadingKey={uploadingKey}
            onReceivedDateChange={(iso) => sendPatch({ received_date: iso })}
            onStartTimeChange={(hh) => sendPatch({ start_time: hh })}
            onEndTimeChange={(hh) => sendPatch({ end_time: hh })}
            onPalletSet={onPalletSet}
            onConditionChange={(v) => sendPatch({ condition: v })}
            onIssuesDraftChange={setIssuesDraft}
            onIssuesBlur={() => sendPatch({ issues: issuesDraft })}
            onBolTruckPick={onBolTruckPick}
            onDeletePhoto={onDeletePhoto}
            onBulkPalletPhotos={onBulkPalletPhotos}
            onPalletPick={onPalletPick}
            onDamaged={onDamaged}
            onOpenIntakeDisputeForPallet={(palletNumber, subjectPalletId) => {
              if (subjectPalletId == null) return;
              intakeDisputeMut.mutate({ palletNumber, subjectPalletId });
            }}
            onRequestComplete={() => void openCompleteDialog()}
            onReceivingPhotosChanged={async () => {
              await queryClient.refetchQueries({ queryKey: receivingDetailQueryKey(oid) });
            }}
            loadingBar={
              patchMut.isPending || completeMut.isPending || intakeDisputeMut.isPending ? (
                <LinearProgress color="primary" sx={{ flexShrink: 0 }} />
              ) : null
            }
            banners={
              <>
                {pendingUploadsUi > 0 && (
                  <Typography variant="caption" color="text.secondary" sx={{ px: '24px', pt: 0.5 }}>
                    {pendingUploadsUi} photo(s) pending upload
                  </Typography>
                )}
                {!navigator.onLine && (
                  <Typography variant="caption" color="warning.main" sx={{ px: '24px', pt: 0.5 }}>
                    Offline - edits queue locally; photos sync when you are back online.
                  </Typography>
                )}
              </>
            }
            disabled={patchMut.isPending || completeMut.isPending || intakeDisputeMut.isPending}
        />
      ) : null}

      {completeDialog}
    </Box>
  );
}
