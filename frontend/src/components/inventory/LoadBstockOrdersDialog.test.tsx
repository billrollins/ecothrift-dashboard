import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { SnackbarProvider } from 'notistack';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import LoadBstockOrdersDialog from './LoadBstockOrdersDialog';

const fetchBstockOrders = vi.hoisted(() => vi.fn());
vi.mock('../../api/buying.api', () => ({ fetchBstockOrders, createBstockOrderPo: vi.fn() }));

function open() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <SnackbarProvider><MemoryRouter><LoadBstockOrdersDialog open onClose={() => {}} /></MemoryRouter></SnackbarProvider>
    </QueryClientProvider>,
  );
}

describe('Load B-Stock orders', () => {
  beforeEach(() => fetchBstockOrders.mockReset());

  it('says every order is a PO only when all of them were read', async () => {
    fetchBstockOrders.mockResolvedValue({ orders: [], already_pos: 12, more: 0, unread: '' });
    open();
    expect(await screen.findByText('Every B-Stock order is already a PO.')).toBeTruthy();
    expect(screen.getByText('12 already POs')).toBeTruthy();
  });

  it('says so when B-Stock did not return the older orders', async () => {
    const unread = 'B-Stock did not return the older orders this time.';
    fetchBstockOrders.mockResolvedValue({ orders: [], already_pos: 12, more: 0, unread });
    open();
    expect(await screen.findByText(`12 already POs · ${unread}`)).toBeTruthy();
    expect(screen.queryByText('Every B-Stock order is already a PO.')).toBeNull();
  });
});
