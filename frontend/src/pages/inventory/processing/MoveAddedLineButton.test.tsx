/** "Move to another order" on the line's own screen (Dash Update #240). */
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SnackbarProvider } from 'notistack';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import type { ProcessingWorkspaceRowDTO } from '../../../types/inventory.types';
import { ProcessingActiveCard } from './ProcessingActiveCard';

vi.mock('../../../api/client', () => ({
  default: { get: vi.fn(() => Promise.resolve({ data: { results: [] } })), post: vi.fn(), patch: vi.fn() },
}));
vi.mock('./RowDisputeDialog', () => ({
  RowDisputeDialog: ({ open, processingRowId, items }: { open: boolean; processingRowId: number | null; items?: unknown[] }) =>
    (open ? <div role="dialog">{`Dispute ${processingRowId} ${items ? 'items' : 'units'}`}</div> : null),
}));
vi.mock('../../../contexts/AuthContext', () => ({ useAuth: () => ({ user: { id: 1, role: 'Employee', access: [] } }) }));

const row = (extra: Partial<ProcessingWorkspaceRowDTO> = {}) =>
  ({
    processing_row_id: 27196, rowKind: 'added', manifest_row_id: null, rowNum: 68, productId: null, product: null,
    title: 'Downy Softener', brand: 'Downy', category: '', qty: 4, qtyDispositioned: 0, unitRetail: '4.97',
    identifiers: {}, status: 'pending', likelyDuplicateOf: [], condition: 'New', price: '2.99', dispatch: 'on_shelf',
    sku: null, items: [], itemCheckIns: [], standardizedIdentity: { title: 'Downy Softener', brand: 'Downy', model: '' }, ...extra,
  }) as ProcessingWorkspaceRowDTO;

function show(card: Partial<React.ComponentProps<typeof ProcessingActiveCard>>) {
  return render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
        <SnackbarProvider>
          <ProcessingActiveCard
            orderId={462}
            row={row()}
            activeItem={null}
            onSelectItemId={vi.fn()}
            onBackToQueue={vi.fn()}
            onCheckIn={async () => true}
            checkInLoading={false}
            onPatchCheckedIn={vi.fn()}
            patchLoading={false}
            {...card}
          />
        </SnackbarProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  );
}

const button = () => screen.queryByRole('button', { name: 'Move to another order' });

describe('the line’s own screen', () => {
  it('an Added line’s action is Move', async () => {
    const onMoveToOrder = vi.fn();
    show({ onMoveToOrder });
    const action = screen.getByTestId('row-action');
    expect(action).toHaveTextContent(/^Move to another order$/);
    fireEvent.click(action.querySelector('button')!);
    await waitFor(() => expect(onMoveToOrder).toHaveBeenCalledTimes(1));
  });

  it('a manifest line’s action is Dispute, in the same spot', async () => {
    show({ row: row({ rowKind: 'manifest', manifest_row_id: 9 }), onMoveToOrder: vi.fn() });
    const action = screen.getByTestId('row-action');
    expect(action).toHaveTextContent(/^Dispute$/);
    fireEvent.click(action.querySelector('button')!);
    expect(await screen.findByText('Dispute 27196 units')).toBeInTheDocument();
  });

  it('saves what is highlighted before the line leaves, and stays when that fails', async () => {
    const user = userEvent.setup();
    const onMoveToOrder = vi.fn();
    const onPatchRowDefaults = vi.fn().mockResolvedValueOnce(false).mockResolvedValue(true);
    show({ onMoveToOrder, onPatchRowDefaults });
    await user.click(screen.getByTestId('row-field-title'));
    await user.keyboard('Downy 44 oz{Tab}');
    await user.click(button()!);
    await waitFor(() => expect(onPatchRowDefaults).toHaveBeenCalledTimes(1));
    expect(onMoveToOrder).not.toHaveBeenCalled();
    await user.click(button()!);
    await waitFor(() => expect(onMoveToOrder).toHaveBeenCalledTimes(1));
    expect(onPatchRowDefaults).toHaveBeenLastCalledWith({ processing_row_id: 27196, title: 'Downy 44 oz' });
  });
});
