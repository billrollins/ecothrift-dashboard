import { useEffect, useState } from 'react';
import {
  Box, Button, Chip, CircularProgress, Link, Stack, TextField, Typography,
} from '@mui/material';
import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { getAddItemPrice } from '../../../api/addItem.api';
import { useDebouncedValue } from '../../../hooks/useDebouncedValue';
import { IconPrint } from '../../../icons/ecoIcons';
import type { ItemCondition } from '../../../types/inventory.types';
import { CheckInQtyStepper, CompactMoneyField, SegmentedOptionButtons } from '../workbench/CheckInDetailsLayout';
import { PROCESSING_ITEM_CONDITION_OPTIONS } from '../processing/processingItemFormOptions';
import { MAX_CHECK_IN_QUANTITY } from '../processing/largeCheckIn';
import { Age18Toggle } from '../../../components/inventory/Age18Toggle';
import { ProductPhoto } from './AddItemFindStep';
import { RestorationRequestFields } from '../restorationRequest/RestorationRequestFields';
import {
  checkInProblems, DESTINATION_OPTIONS, formatMoney, money, pctOfRetail, productName, quantityOf,
  type CheckInForm, type PickedProduct,
} from './addItemModel';

// Salvage is not something we add for sale.
const CONDITIONS = PROCESSING_ITEM_CONDITION_OPTIONS.filter((o) => o.value !== 'salvage');

function Label({ children }: { children: React.ReactNode }) {
  return (
    <Typography variant="caption" sx={{ display: 'block', fontWeight: 800, letterSpacing: '0.05em', textTransform: 'uppercase',
      fontSize: '0.62rem', color: 'text.secondary', mb: 0.5 }}>
      {children}
    </Typography>
  );
}

function PickedSummary({ picked, onChange }: { picked: PickedProduct; onChange: () => void }) {
  const p = picked.kind === 'existing' ? picked.product : null;
  const spec = picked.kind === 'new' ? picked.spec : null;
  const first = picked.kind === 'new' ? picked.photos[0] ?? null : null;
  const [photoUrl, setPhotoUrl] = useState<string | null>(null);
  useEffect(() => {
    if (!first) {
      setPhotoUrl(null);
      return undefined;
    }
    const url = URL.createObjectURL(first);
    setPhotoUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [first]);
  const name = p ? productName(p) : spec?.short_name || spec?.title || '';
  const line = p ? [p.brand, p.model].filter(Boolean).join(' · ') : [spec?.brand, spec?.model].filter(Boolean).join(' · ');
  const place = p ? [p.category, p.subcategory].filter(Boolean).join(' › ') : [spec?.category, spec?.subcategory].filter(Boolean).join(' › ');
  return (
    <Stack direction="row" spacing={1.5} alignItems="center" sx={{ p: 1.25, borderRadius: 1.5, border: 1, borderColor: 'divider' }}>
      <ProductPhoto url={p ? p.photo_url : photoUrl} size={64} />
      <Box sx={{ minWidth: 0, flex: 1 }}>
        <Typography variant="body1" sx={{ fontWeight: 800, lineHeight: 1.2 }} noWrap title={p?.title ?? spec?.title}>{name}</Typography>
        {line && <Typography variant="caption" color="text.secondary" noWrap component="div">{line}</Typography>}
        {place && <Typography variant="caption" color="text.disabled" noWrap component="div">{place}</Typography>}
        <Stack direction="row" spacing={0.75} sx={{ mt: 0.5 }} flexWrap="wrap" useFlexGap>
          {spec && <Chip size="small" color="success" variant="outlined" label="New product" />}
          {p && <Chip size="small" variant="outlined" label={`${p.sold} sold · ${p.on_shelf} on shelf`} />}
          <Chip size="small" variant="outlined" label="Misfit · no order" />
        </Stack>
      </Box>
      <Link component="button" type="button" onClick={onChange} sx={{ alignSelf: 'flex-start', fontSize: 13 }}>Change</Link>
    </Stack>
  );
}

/**
 * Step 3: check in. Quantity, condition and where it goes (Floor, Back stock, Restoration); the price comes with what
 * this product, or similar ones, sold for; the retail goes through the same retail check as Processing.
 */
export function AddItemCheckInStep({
  picked,
  form,
  onFormChange,
  busy,
  onChangeProduct,
  onSubmit,
}: {
  picked: PickedProduct;
  form: CheckInForm;
  onFormChange: (next: CheckInForm) => void;
  busy: boolean;
  onChangeProduct: () => void;
  onSubmit: (printLabels: boolean) => void;
}) {
  const set = (patch: Partial<CheckInForm>) => onFormChange({ ...form, ...patch });
  // Similar items are matched at a similar retail, so the suggestion follows the retail box (once typing stops).
  const typedRetail = money(useDebouncedValue(form.retail, 600));
  const retail = typedRetail ? typedRetail.toFixed(2) : undefined;
  const params = picked.kind === 'existing'
    ? { product: picked.product.product_id, retail }
    : { title: picked.spec.title, category: picked.spec.category, subcategory: picked.spec.subcategory, retail };
  const price = useQuery({
    queryKey: ['add-item-price', params],
    queryFn: ({ signal }) => getAddItemPrice(params, signal),
    staleTime: 60_000,
    placeholderData: keepPreviousData,
  });
  const comps = price.data?.basis === 'similar items' ? price.data.comps : [];
  const suggested = price.data?.price ?? null;
  // The suggestion fills an empty price once; the person can always change it.
  useEffect(() => {
    if (suggested && !form.price) onFormChange({ ...form, price: Number(suggested).toFixed(2) });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [suggested]);

  const restoration = form.destination === 'restoration';
  const qty = quantityOf(form);
  const problems = checkInProblems(form);
  const pct = pctOfRetail(form.price, form.retail);
  const retailNote = form.retailFrom === 'estimate'
    ? (picked.kind === 'new' && picked.spec.how === 'ai' ? 'The AI’s estimate: you will be asked to confirm it.' : 'An estimate from a similar product: you will be asked to confirm it.')
    : form.retailFrom === 'product' ? 'What this product usually carries.' : 'Optional. It prints on the tag when it passes the retail check.';

  return (
    <Box sx={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
      <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto', px: { xs: 2, sm: 3 }, py: 2 }}>
        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: 'minmax(0, 1fr)', md: 'minmax(0, 1fr) minmax(0, 1fr)' }, gap: { xs: 2, md: 3 } }}>
          <Stack spacing={2}>
            <PickedSummary picked={picked} onChange={onChangeProduct} />
            <Box>
              <Label>Goes to</Label>
              <SegmentedOptionButtons
                label=""
                value={form.destination}
                options={DESTINATION_OPTIONS}
                onChange={(v) => set({ destination: v as CheckInForm['destination'] })}
                disabled={busy}
                fill
              />
            </Box>
            <Stack direction="row" spacing={2} alignItems="flex-end">
              <Box>
                <Label>Quantity</Label>
                <CheckInQtyStepper
                  quantity={form.quantity}
                  disabled={busy}
                  onChange={(v) => set({ quantity: v })}
                  onBlur={() => set({ quantity: String(Math.min(MAX_CHECK_IN_QUANTITY, qty)) })}
                  onBump={(d) => set({ quantity: String(Math.max(1, Math.min(MAX_CHECK_IN_QUANTITY, qty + d))) })}
                />
              </Box>
            </Stack>
            <Box>
              <Label>Condition</Label>
              <SegmentedOptionButtons
                label=""
                value={form.condition}
                options={CONDITIONS}
                onChange={(v) => set({ condition: v as ItemCondition })}
                disabled={busy}
              />
            </Box>
          </Stack>

          <Stack spacing={2}>
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5 }}>
              <CompactMoneyField label="Price" required value={form.price} onChange={(v) => set({ price: v })}
                error={!form.price.trim() ? false : money(form.price) == null} disabled={busy} />
              <CompactMoneyField label="Retail" value={form.retail}
                onChange={(v) => set({ retail: v, retailFrom: v.trim() ? 'typed' : '' })} disabled={busy} />
            </Box>
            <Box sx={{ minHeight: 64 }}>
              {price.isFetching && !price.data ? (
                <Typography variant="caption" color="text.secondary"><CircularProgress size={10} sx={{ mr: 0.75 }} />Looking up what it sold for…</Typography>
              ) : suggested ? (
                <Typography variant="body2">
                  Suggested <b>{formatMoney(suggested)}</b>
                  <Typography component="span" variant="caption" color="text.secondary">
                    {price.data?.basis === 'similar items'
                      ? ` · ${price.data.sold_count} similar sold at a median ${price.data.share_of_retail}% of their retail`
                      : ` · median of ${price.data?.sold_count} sold (this product)`}
                  </Typography>
                  {form.price !== Number(suggested).toFixed(2) && (
                    <Link component="button" type="button" sx={{ ml: 1, fontSize: 13 }}
                      onClick={() => set({ price: Number(suggested).toFixed(2) })}>Use it</Link>
                  )}
                </Typography>
              ) : (
                <Typography variant="caption" color="text.secondary">
                  {price.data?.missing === 'retail'
                    ? 'Type the retail to see what similar items sold for.'
                    : 'No sales of this or of items like it at a similar retail yet: price it by eye.'}
                </Typography>
              )}
              {comps.length > 0 && (
                <Box component="ul" sx={{ m: 0, mt: 0.25, pl: 2, color: 'text.secondary' }}
                  title={comps.map((c) => `${c.title}: sold ${formatMoney(c.typical_price)}, retail ${formatMoney(c.typical_retail ?? null)} (${c.sold} sold)`).join('\n')}>
                  {comps.slice(0, 4).map((c) => (
                    <Typography key={c.product_id} component="li" variant="caption" noWrap sx={{ display: 'list-item' }}>
                      {c.title} · sold {formatMoney(c.typical_price)}{c.typical_retail ? ` of ${formatMoney(c.typical_retail)} retail` : ''}
                      {c.sold > 1 ? ` (${c.sold})` : ''}
                    </Typography>
                  ))}
                  {comps.length > 4 && (
                    <Typography component="li" variant="caption" sx={{ display: 'list-item', listStyle: 'none' }}>
                      and {comps.length - 4} more
                    </Typography>
                  )}
                </Box>
              )}
              <Typography variant="caption" color="text.secondary" component="div">
                {pct != null ? `Price is ${pct}% of retail. ` : ''}{retailNote}
              </Typography>
            </Box>

            {restoration && (
              <RestorationRequestFields value={form} onChange={(next) => set(next)} disabled={busy} price={form.price} />
            )}

            <TextField size="small" label="Notes" placeholder="Optional"
              value={form.notes} onChange={(e) => set({ notes: e.target.value })} multiline minRows={2} disabled={busy} />
          </Stack>
        </Box>
      </Box>
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        spacing={1}
        alignItems={{ xs: 'stretch', sm: 'center' }}
        sx={{ px: { xs: 2, sm: 3 }, py: 1.25, borderTop: 1, borderColor: 'divider', bgcolor: 'background.paper' }}
      >
        <Typography variant="caption" color={problems.length ? 'warning.main' : 'text.secondary'} sx={{ flex: 1, minHeight: 18 }}>
          {problems[0] ?? `${qty} item${qty === 1 ? '' : 's'} · Misfit · tags print the Processing way`}
        </Typography>
        {picked.kind === 'existing'
          ? <Age18Toggle productId={picked.product.product_id} disabled={busy} />
          : <Age18Toggle value={!!form.age18} onChange={(on) => set({ age18: on })} disabled={busy} />}
        <Button variant="outlined" disabled={busy || problems.length > 0} onClick={() => onSubmit(false)}>
          Check in without printing
        </Button>
        <Button
          variant="contained"
          startIcon={busy ? <CircularProgress size={16} color="inherit" /> : <IconPrint />}
          disabled={busy || problems.length > 0}
          onClick={() => onSubmit(true)}
        >
          Check in & print
        </Button>
      </Stack>
    </Box>
  );
}
