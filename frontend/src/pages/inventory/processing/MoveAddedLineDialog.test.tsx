/** Move an Added line to another order (Dash Update #240): the window, the queue's action, and the lists after a move. */
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SnackbarProvider } from 'notistack';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { MoveAddedLineResponse } from '../../../api/moveAddedLine.api';
import { workspaceWithoutRows } from '../../../hooks/useProcessingWorkspace';
import type { ProcessingWorkspaceDTO, ProcessingWorkspaceRowDTO } from '../../../types/inventory.types';
import { MoveAddedLineDialog } from './MoveAddedLineDialog';
import { ProcessingQueueTable } from './ProcessingQueueTable';
import { dropProcessingRecentRows, pushProcessingRecentRow, readProcessingRecentRows } from './processingRecentRows';

const api = vi.hoisted(() => ({ getMoveChoices: vi.fn(), moveAddedLine: vi.fn() }));
vi.mock('../../../api/moveAddedLine.api', () => api);
vi.mock('../../../api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));

const WALMART = { id: 428, order_number: 'WLMRT-O8T-R7L5', vendor: 'Walmart' };
const TARGET = { id: 384, order_number: 'TRGET-OPK-TCUL', vendor: 'Target' };
const COSTCO = { id: 423, order_number: 'C5TC0-O58-C408', vendor: 'Costco' };

const row = (extra: Partial<ProcessingWorkspaceRowDTO> = {}) =>
  ({
    processing_row_id: 27196, rowKind: 'added', manifest_row_id: null, rowNum: 68, productId: 7, product: null,
    title: 'Downy Softener', brand: 'Downy', category: 'Home', qty: 4, qtyDispositioned: 4, unitRetail: '4.97',
    identifiers: {}, status: 'checked_in', likelyDuplicateOf: [], condition: 'New', price: '2.99', dispatch: 'on_shelf',
    sku: 'ITM1', standardizedIdentity: { title: 'Downy Softener', brand: 'Downy', model: '' }, ...extra,
  }) as ProcessingWorkspaceRowDTO;

const moved: MoveAddedLineResponse = {
  processing_row_id: 27196, moved_processing_row_ids: [27196],
  from_order: { id: 462, order_number: 'WAYFR-OC0-F475' }, to_order: { id: 428, order_number: 'WLMRT-O8T-R7L5' },
  row_number: 1535, check_ins: 1, items: 4,
  workspace_patch: {
    progress: { total_units: 33, dispositioned_units: 33, pending_units: 0 }, rows: [], manifest_qty_dispositioned_total: 30,
  },
};

function wrap(node: React.ReactNode, qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })) {
  return render(
    <MemoryRouter>
      <QueryClientProvider client={qc}>
        <SnackbarProvider>{node}</SnackbarProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  );
}

const confirmButton = () => screen.getByRole('button', { name: 'Confirm' });

beforeEach(() => {
  api.getMoveChoices.mockReset();
  api.moveAddedLine.mockReset();
  api.getMoveChoices.mockImplementation((_order: number, _row: number, search: string) =>
    Promise.resolve({ blocked: '', orders: search ? [COSTCO] : [WALMART, TARGET] }));
  api.moveAddedLine.mockResolvedValue(moved);
});
afterEach(() => {
  sessionStorage.clear();
  vi.restoreAllMocks();
});

describe('the window', () => {
  it('offers the orders being processed now; one pick and one Confirm move the line', async () => {
    const user = userEvent.setup();
    const onMoved = vi.fn();
    wrap(<MoveAddedLineDialog orderId={462} row={row()} onClose={vi.fn()} onMoved={onMoved} />);
    expect(screen.getByText('Row 68 · Downy Softener · 4 checked in')).toBeInTheDocument();
    const list = await screen.findByRole('radiogroup', { name: 'Order' });
    expect(within(list).getAllByRole('radio').map((r) => r.closest('label')?.textContent)).toEqual([
      'WLMRT-O8T-R7L5Walmart', 'TRGET-OPK-TCULTarget',
    ]);
    expect(confirmButton()).toBeDisabled();
    await user.click(within(list).getByText('WLMRT-O8T-R7L5'));
    await user.click(confirmButton());
    expect(api.moveAddedLine).toHaveBeenCalledWith(462, 27196, 428);
    expect(api.moveAddedLine).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(onMoved).toHaveBeenCalledWith(moved));
  });

  it('the search finds any other open order by number, and only what is on screen can be confirmed', async () => {
    const user = userEvent.setup();
    wrap(<MoveAddedLineDialog orderId={462} row={row()} onClose={vi.fn()} onMoved={vi.fn()} />);
    await user.click(await screen.findByText('WLMRT-O8T-R7L5'));
    expect(confirmButton()).toBeEnabled();
    await user.type(screen.getByRole('textbox', { name: 'Order number' }), 'c408');
    expect(await screen.findByText('C5TC0-O58-C408')).toBeInTheDocument();
    expect(api.getMoveChoices).toHaveBeenLastCalledWith(462, 27196, 'c408', expect.anything());
    // Walmart is not on the list any more, so it is not picked any more.
    expect(screen.queryByText('WLMRT-O8T-R7L5')).toBeNull();
    expect(confirmButton()).toBeDisabled();
    await user.click(screen.getByText('C5TC0-O58-C408'));
    await user.click(confirmButton());
    expect(api.moveAddedLine).toHaveBeenCalledWith(462, 27196, 423);
  });

  it('the list keeps its height while it loads, when it is empty and when it is full', async () => {
    const user = userEvent.setup();
    api.getMoveChoices.mockImplementation((_o: number, _r: number, search: string) =>
      Promise.resolve({ blocked: '', orders: search ? [] : [WALMART, TARGET] }));
    wrap(<MoveAddedLineDialog orderId={462} row={row()} onClose={vi.fn()} onMoved={vi.fn()} />);
    const height = () => getComputedStyle(screen.getByTestId('move-orders')).height;
    const loading = height();
    expect(Number.parseInt(loading, 10)).toBeGreaterThan(100);
    await screen.findByText('WLMRT-O8T-R7L5');
    expect(height()).toBe(loading);
    await user.type(screen.getByRole('textbox', { name: 'Order number' }), 'zzz');
    expect(await screen.findByText('No other open order has that number.')).toBeInTheDocument();
    expect(height()).toBe(loading);
  });

  it('a closed order says so and offers nothing', async () => {
    api.getMoveChoices.mockResolvedValue({ blocked: 'WAYFR-OC0-F475 is closed, so its lines stay on it.', orders: [] });
    wrap(<MoveAddedLineDialog orderId={462} row={row()} onClose={vi.fn()} onMoved={vi.fn()} />);
    expect(await screen.findByText('WAYFR-OC0-F475 is closed, so its lines stay on it.')).toBeInTheDocument();
    expect(screen.queryByRole('radio')).toBeNull();
    expect(confirmButton()).toBeDisabled();
  });

  it('a move that is refused says why and stays open', async () => {
    const user = userEvent.setup();
    const onMoved = vi.fn();
    api.moveAddedLine.mockRejectedValue({ response: { data: { detail: 'This line is already on TRGET-OPK-TCUL, line 9.' } } });
    wrap(<MoveAddedLineDialog orderId={462} row={row()} onClose={vi.fn()} onMoved={onMoved} />);
    await user.click(await screen.findByText('WLMRT-O8T-R7L5'));
    await user.click(confirmButton());
    expect(await screen.findByText('This line is already on TRGET-OPK-TCUL, line 9.')).toBeInTheDocument();
    expect(onMoved).not.toHaveBeenCalled();
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  it('another line opens a fresh window', async () => {
    const user = userEvent.setup();
    const { rerender } = wrap(<MoveAddedLineDialog orderId={462} row={row()} onClose={vi.fn()} onMoved={vi.fn()} />);
    await user.click(await screen.findByText('WLMRT-O8T-R7L5'));
    rerender(
      <MemoryRouter>
        <QueryClientProvider client={new QueryClient()}>
          <SnackbarProvider>
            <MoveAddedLineDialog orderId={462} row={row({ processing_row_id: 5, rowNum: 70 })} onClose={vi.fn()} onMoved={vi.fn()} />
          </SnackbarProvider>
        </QueryClientProvider>
      </MemoryRouter>,
    );
    await screen.findByText('WLMRT-O8T-R7L5');
    expect(confirmButton()).toBeDisabled();
  });
});

describe('the queue', () => {
  // The list draws only the lines that fit its height: give it one.
  beforeEach(() => {
    vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockReturnValue(600);
    vi.spyOn(HTMLElement.prototype, 'offsetWidth', 'get').mockReturnValue(1200);
    vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
  });
  afterEach(() => vi.unstubAllGlobals());

  it('offers the move on Added lines only', async () => {
    const user = userEvent.setup();
    const onMove = vi.fn();
    const onOpen = vi.fn();
    const added = row();
    const manifest = row({ processing_row_id: 1, rowKind: 'manifest', manifest_row_id: 9, rowNum: 1, qtyDispositioned: 0 });
    wrap(
      <ProcessingQueueTable
        rows={[manifest, added]}
        totalWorkspaceRowCount={2}
        orderId={462}
        orderStatus="delivered"
        detailProcessingRowId={null}
        onOpenDetail={onOpen}
        onDeleteAddedRow={vi.fn()}
        onMoveAddedRow={onMove}
        onDisputeRow={vi.fn()}
      />,
    );
    const moves = screen.getAllByRole('button', { name: /^Move row/ });
    expect(moves.map((b) => b.getAttribute('aria-label'))).toEqual(['Move row 68 to another order']);
    await user.click(moves[0]);
    expect(onMove).toHaveBeenCalledWith(added);
    expect(onOpen).not.toHaveBeenCalled();   // the click does not open the line
    // What was there stays there.
    expect(screen.getByRole('button', { name: 'Delete unmanifested row 68' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Dispute row 1' })).toBeInTheDocument();
  });
});

describe('after a move', () => {
  it('the line leaves the list at once, with the order’s new numbers', () => {
    const workspace = {
      rows: [row({ processing_row_id: 1, rowNum: 1, rowKind: 'manifest' }), row()],
      row_count_filtered: 2, row_count_search_all: 2, row_count_total_po: 68,
      progress: { total_units: 37, dispositioned_units: 37, pending_units: 0 },
    } as unknown as ProcessingWorkspaceDTO;
    const next = workspaceWithoutRows(workspace, [27196], moved.workspace_patch);
    expect(next.rows.map((r) => r.processing_row_id)).toEqual([1]);
    expect([next.row_count_filtered, next.row_count_search_all, next.row_count_total_po]).toEqual([1, 1, 67]);
    expect(next.progress.total_units).toBe(33);
    expect(next.manifest_qty_dispositioned_total).toBe(30);
  });

  it('its Recent chip goes too', () => {
    pushProcessingRecentRow(462, { processingRowId: 1, rowNum: 1, title: 'Kettle' });
    pushProcessingRecentRow(462, { processingRowId: 27196, rowNum: 68, title: 'Downy' });
    expect(dropProcessingRecentRows(462, [27196]).map((r) => r.processingRowId)).toEqual([1]);
    expect(readProcessingRecentRows(462).map((r) => r.processingRowId)).toEqual([1]);
  });
});
