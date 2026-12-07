import { describe, expect, it } from 'vitest';
import type { ProductCheckInOrderOption } from '../../../api/inventory.api';
import { pickInitialCheckInOrder } from './ProductCheckInDialog';

const opt = (id: number, is_default = false): ProductCheckInOrderOption => ({
  id,
  order_number: `PO-${id}`,
  vendor_name: '',
  ordered_date: null,
  is_default,
  hint: '',
});

describe('pickInitialCheckInOrder (#251)', () => {
  const options = [opt(461), opt(1, true), opt(7)];

  it('defaults to the order in context (Processing)', () => {
    expect(pickInitialCheckInOrder(options, 461)?.id).toBe(461);
  });

  it('falls back to the MISFIT default with no order in context', () => {
    expect(pickInitialCheckInOrder(options, null)?.id).toBe(1);
    expect(pickInitialCheckInOrder(options)?.id).toBe(1);
  });

  it('falls back to the default when the order is not listed', () => {
    expect(pickInitialCheckInOrder(options, 999)?.id).toBe(1);
  });

  it('takes the first option when none is the default', () => {
    expect(pickInitialCheckInOrder([opt(5), opt(6)], null)?.id).toBe(5);
  });
});
