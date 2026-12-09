import { describe, expect, it } from 'vitest';
import type { OrderForReceivingRow } from '../../../types/inventory.types';
import {
  receivingDateLine,
  receivingListSections,
  receivingPalletLine,
  receivingRowState,
  relativeDay,
} from './receivingListRules';
import { receivingTouchLayout } from './useReceivingTouchLayout';

/** Wednesday Dec 9, 2026, mid-morning local time. */
const TODAY = new Date(2026, 11, 9, 10, 30);

function order(id: number, extra: Partial<OrderForReceivingRow> = {}): OrderForReceivingRow {
  return {
    id,
    order_number: `ORD-${id}`,
    status: 'paid',
    pallet_count: 6,
    has_receiving_draft: false,
    has_receiving_complete: false,
    receiving_status: 'not_started',
    ...extra,
  } as OrderForReceivingRow;
}

describe('receivingTouchLayout (phones and tablets get the list; a mouse never does)', () => {
  it('a touch screen gets the touch layout at any width, desktop-site mode included', () => {
    expect(receivingTouchLayout(true, false, false)).toBe(true);
    expect(receivingTouchLayout(true, false, true)).toBe(true);
  });

  it('a computer with a mouse keeps the desktop workspace even in a narrow window', () => {
    expect(receivingTouchLayout(false, true, true)).toBe(false);
    expect(receivingTouchLayout(false, true, false)).toBe(false);
  });

  it('a narrow screen that reports no mouse is treated as a phone', () => {
    expect(receivingTouchLayout(false, false, true)).toBe(true);
    expect(receivingTouchLayout(false, false, false)).toBe(false);
  });
});

describe('relativeDay', () => {
  it('says today, yesterday, tomorrow, then a short date', () => {
    expect(relativeDay('2026-12-09', TODAY)).toBe('today');
    expect(relativeDay('2026-12-08', TODAY)).toBe('yesterday');
    expect(relativeDay('2026-12-10', TODAY)).toBe('tomorrow');
    expect(relativeDay('2026-11-25', TODAY)).toBe('Nov 25');
    expect(relativeDay('2025-11-25', TODAY)).toBe('Nov 25, 2025');
    expect(relativeDay(null, TODAY)).toBe('');
  });
});

describe('receivingRowState', () => {
  it('a finished receiving is Received', () => {
    expect(receivingRowState(order(1, { receiving_status: 'done', status: 'delivered' }), TODAY)).toBe('received');
    expect(receivingRowState(order(2, { has_receiving_complete: true, status: 'complete' }), TODAY)).toBe('received');
  });

  it('a draft worked on in the last two weeks is In progress', () => {
    const o = order(3, { receiving_status: 'active', has_receiving_draft: true, receiving_updated_at: '2026-12-01T15:00:00Z' });
    expect(receivingRowState(o, TODAY)).toBe('in_progress');
  });

  it('a draft nobody touched for two weeks falls back to the order status', () => {
    const paid = order(4, { receiving_status: 'active', has_receiving_draft: true, received_pallet_count: 4,
      receiving_updated_at: '2026-09-23T15:00:00Z' });
    expect(receivingRowState(paid, TODAY)).toBe('paid');
    const delivered = order(5, { status: 'delivered', delivered_date: '2026-09-23', receiving_status: 'active',
      has_receiving_draft: true, receiving_updated_at: '2026-09-23T15:00:00Z' });
    expect(receivingRowState(delivered, TODAY)).toBeNull();
  });

  it('paid and shipped trucks are listed; a delivered one only for two weeks', () => {
    expect(receivingRowState(order(6, { status: 'shipped' }), TODAY)).toBe('shipped');
    expect(receivingRowState(order(7), TODAY)).toBe('paid');
    expect(receivingRowState(order(8, { status: 'delivered', delivered_date: '2026-12-01' }), TODAY)).toBe('delivered');
    expect(receivingRowState(order(9, { status: 'delivered', delivered_date: '2026-11-01' }), TODAY)).toBeNull();
    expect(receivingRowState(order(10, { status: 'processing' }), TODAY)).toBeNull();
  });
});

describe('row words', () => {
  it('pallets: expected before the truck, counted once receiving starts', () => {
    expect(receivingPalletLine(order(1), 'paid')).toBe('6 pallets');
    expect(receivingPalletLine(order(2, { received_pallet_count: 2 }), 'in_progress')).toBe('2 of 6 pallets');
    expect(receivingPalletLine(order(3, { pallet_count: 1, received_pallet_count: 0 }), 'in_progress')).toBe('0 of 1 pallet');
    expect(receivingPalletLine(order(4, { received_pallet_count: 6 }), 'received')).toBe('6 of 6 pallets');
  });

  it('pallets: an order closed before the phone flow shows what was expected, not "0 of"', () => {
    expect(receivingPalletLine(order(1, { pallet_count: 24, received_pallet_count: 0 }), 'received')).toBe('24 pallets');
    expect(receivingPalletLine(order(2, { pallet_count: null, received_pallet_count: null }), 'paid')).toBe('');
  });

  it('dates: the one that matters for the state', () => {
    expect(receivingDateLine(order(1, { expected_delivery: '2026-12-10', paid_date: '2026-11-18' }), 'paid', TODAY))
      .toBe('Expected tomorrow');
    expect(receivingDateLine(order(2, { paid_date: '2026-11-18' }), 'paid', TODAY)).toBe('Paid Nov 18');
    expect(receivingDateLine(order(3, { receiving_done_at: '2026-11-25T15:00:00Z' }), 'received', TODAY))
      .toBe('Received Nov 25');
  });
});

describe('receivingListSections (the truck at the dock on top)', () => {
  const rows = [
    order(1, { paid_date: '2026-11-01' }),
    order(2, { status: 'shipped', shipped_date: '2026-12-05', expected_delivery: '2026-12-09' }),
    order(3, { receiving_status: 'active', has_receiving_draft: true, receiving_updated_at: '2026-12-08T15:00:00Z' }),
    order(4, { receiving_status: 'active', has_receiving_draft: true, receiving_updated_at: '2026-12-09T14:00:00Z' }),
    order(5, { status: 'shipped', expected_delivery: '2026-12-12' }),
    order(6, { status: 'delivered', receiving_status: 'done', receiving_done_at: '2026-11-20T15:00:00Z' }),
    order(7, { status: 'complete', receiving_status: 'done', receiving_done_at: '2026-12-02T15:00:00Z' }),
    order(8, { status: 'processing' }),
  ];

  it('in progress first (latest work on top), then the due date nearest today', () => {
    const { toReceive } = receivingListSections(rows, TODAY);
    expect(toReceive.map((r) => r.order.id)).toEqual([4, 3, 2, 5, 1]);
  });

  it('received newest first', () => {
    const { received } = receivingListSections(rows, TODAY);
    expect(received.map((r) => r.order.id)).toEqual([7, 6]);
  });

  it('every other order lands in Older, latest date first, with its own status (never In progress)', () => {
    const more = [
      ...rows,
      order(9, { status: 'delivered', delivered_date: '2026-09-23', receiving_status: 'active', has_receiving_draft: true,
        received_pallet_count: 4, receiving_updated_at: '2026-09-23T15:00:00Z' }),
      order(10, { status: 'complete', delivered_date: '2026-10-01' }),
    ];
    const { toReceive, received, older } = receivingListSections(more, TODAY);
    expect(older.map((r) => [r.order.id, r.state])).toEqual([[10, 'complete'], [9, 'delivered'], [8, 'processing']]);
    expect(older[1].palletLine).toBe('4 of 6 pallets');
    expect(older[1].dateLine).toBe('Delivered Sep 23');
    expect(toReceive.length + received.length + older.length).toBe(more.length);
  });
});
