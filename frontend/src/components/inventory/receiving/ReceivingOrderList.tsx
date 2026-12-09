import { useMemo } from 'react';
import { Link as RouterLink } from 'react-router-dom';
import { Alert, Box, Button, ButtonBase, Skeleton, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';

import { fetchOrdersForReceiving } from '../../../api/inventory.api';
import { PageHead } from '../../layout/PageHead';
import { FLOOR_ORDER_PICKER_PARAMS, orderPickerVendorGlyph } from '../../../utils/orderPickerDisplay';
import { RECEIVING_STATE_LOOK, receivingListSections, type ReceivingListRow } from './receivingListRules';
import { rcvBorder, rcvSurface, rcvText } from './receivingTheme';

export const receivingPhoneListKey = ['ordersForReceiving', 'phone-list', FLOOR_ORDER_PICKER_PARAMS.page_size] as const;

const MONO = "'DM Mono', ui-monospace, monospace";
/** Every chip is this wide, so the seller names line up row after row. */
const CHIP_WIDTH = 92;
/** Every row and every loading placeholder is this tall (four lines) at normal text size, so nothing moves when the list loads. */
export const RECEIVING_ROW_HEIGHT = 106;
const NBSP = ' ';

function OrderRow({ row }: { row: ReceivingListRow }) {
  const { order, state, palletLine, dateLine } = row;
  const look = RECEIVING_STATE_LOOK[state];
  const detail = [palletLine, dateLine].filter(Boolean).join(' · ');
  const seller = order.vendor_name || 'Order';
  return (
    <ButtonBase
      component={RouterLink}
      to={`/inventory/receiving/${order.id}`}
      data-testid={`receiving-order-${order.id}`}
      aria-label={[seller, order.order_number, look.label, palletLine, dateLine].filter(Boolean).join(', ')}
      sx={{
        width: '100%',
        display: 'flex',
        alignItems: 'flex-start',
        justifyContent: 'flex-start',
        gap: 1.5,
        p: 1.5,
        // At least this tall, never clipped: a phone set to bigger text grows every row the same way.
        minHeight: RECEIVING_ROW_HEIGHT,
        boxSizing: 'border-box',
        textAlign: 'left',
        bgcolor: rcvSurface.card,
        border: `1px solid ${rcvBorder.hairline}`,
        borderRadius: '12px',
        color: rcvText.body,
        '&:active': { bgcolor: rcvSurface.well },
        '&.Mui-focusVisible': { outline: `2px solid ${look.fg}`, outlineOffset: 1 },
      }}
    >
      <Box
        aria-hidden
        sx={{
          width: 40,
          height: 40,
          flexShrink: 0,
          borderRadius: '10px',
          bgcolor: look.bg,
          color: look.fg,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontSize: 13,
          fontWeight: 800,
        }}
      >
        {orderPickerVendorGlyph(order.vendor_code || order.vendor_name)}
      </Box>
      <Box sx={{ flex: 1, minWidth: 0 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <Typography noWrap sx={{ flex: 1, minWidth: 0, fontSize: 15, fontWeight: 800, lineHeight: 1.3 }}>
            {seller}
          </Typography>
          <Box
            component="span"
            sx={{
              width: CHIP_WIDTH,
              flexShrink: 0,
              textAlign: 'center',
              borderRadius: 999,
              py: 0.25,
              fontSize: 12,
              fontWeight: 700,
              lineHeight: 1.5,
              bgcolor: look.bg,
              color: look.fg,
            }}
          >
            {look.label}
          </Box>
        </Box>
        <Typography noWrap sx={{ fontFamily: MONO, fontSize: 14, fontWeight: 700, lineHeight: 1.4, mt: 0.25 }}>
          {order.order_number}
        </Typography>
        <Typography noWrap sx={{ fontSize: 13, color: rcvText.fieldLabel, lineHeight: 1.4 }}>
          {detail || NBSP}
        </Typography>
        <Typography noWrap sx={{ fontSize: 12, color: rcvText.muted, lineHeight: 1.4 }}>
          {order.description?.trim() || NBSP}
        </Typography>
      </Box>
    </ButtonBase>
  );
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <Typography
      component="h2"
      sx={{
        fontSize: 12,
        fontWeight: 800,
        letterSpacing: '0.06em',
        textTransform: 'uppercase',
        color: rcvText.sectionLabel,
        mt: 2,
        mb: 1,
      }}
    >
      {children}
    </Typography>
  );
}

/**
 * Receiving on a phone or tablet (Dash Update #281): every truck to choose from, the one at the dock on top.
 * Tapping a row opens that order; the order's back button returns here.
 */
export default function ReceivingOrderList() {
  const list = useQuery({
    queryKey: receivingPhoneListKey,
    queryFn: async () =>
      (await fetchOrdersForReceiving({ page: 1, page_size: FLOOR_ORDER_PICKER_PARAMS.page_size })).data,
    // Coming back from an order must show what was just recorded there, so always refetch on open.
    staleTime: 0,
    refetchOnMount: 'always',
  });
  const sections = useMemo(() => receivingListSections(list.data?.results ?? [], new Date()), [list.data]);

  return (
    <Box sx={{ m: -3, flex: 1, bgcolor: rcvSurface.page, pb: 3 }} data-testid="receiving-order-list">
      <PageHead>
        <Typography component="h1" noWrap sx={{ fontSize: 16, fontWeight: 800 }}>
          Receiving
        </Typography>
      </PageHead>
      <Box sx={{ maxWidth: 720, mx: 'auto', px: 1.5, pt: 0.5 }}>
        {list.isError ? (
          <Alert
            severity="error"
            sx={{ mt: 2 }}
            action={
              <Button color="inherit" size="small" onClick={() => void list.refetch()}>
                Try again
              </Button>
            }
          >
            Could not load the orders.
          </Alert>
        ) : (
          <>
            <SectionLabel>To receive{list.data ? ` · ${sections.toReceive.length}` : ''}</SectionLabel>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              {list.isLoading
                ? [0, 1, 2].map((n) => (
                    <Skeleton key={n} variant="rounded" height={RECEIVING_ROW_HEIGHT} sx={{ borderRadius: '12px' }} />
                  ))
                : sections.toReceive.map((row) => <OrderRow key={row.order.id} row={row} />)}
              {list.data && sections.toReceive.length === 0 ? (
                <Typography
                  sx={{
                    py: 2.5,
                    textAlign: 'center',
                    fontSize: 14,
                    color: rcvText.fieldLabel,
                    border: `1px dashed ${rcvBorder.input}`,
                    borderRadius: '12px',
                  }}
                >
                  Nothing to receive
                </Typography>
              ) : null}
            </Box>
            {sections.received.length > 0 ? (
              <>
                <SectionLabel>Received · {sections.received.length}</SectionLabel>
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                  {sections.received.map((row) => (
                    <OrderRow key={row.order.id} row={row} />
                  ))}
                </Box>
              </>
            ) : null}
            {sections.older.length > 0 ? (
              <>
                <SectionLabel>Older · {sections.older.length}</SectionLabel>
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                  {sections.older.map((row) => (
                    <OrderRow key={row.order.id} row={row} />
                  ))}
                </Box>
              </>
            ) : null}
          </>
        )}
      </Box>
    </Box>
  );
}
