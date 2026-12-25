import { ThemeProvider, createTheme } from '@mui/material/styles';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import PrFixitPage from './PrFixitPage';

const api = vi.hoisted(() => ({ listFixIssues: vi.fn(), listFixitInventories: vi.fn(), scanFix: vi.fn() }));
vi.mock('../../../api/stocktake.api', () => ({ ...api, apiMessage: (_err: unknown, fallback: string) => fallback }));
vi.mock('../../../api/badTags.api', () => ({ fetchBadTagPhoto: vi.fn() }));
vi.mock('../../../printing/printTags', () => ({ printPriceTags: vi.fn() }));

async function openPage() {
  render(
    <ThemeProvider theme={createTheme()}>
      <MemoryRouter><PrFixitPage /></MemoryRouter>
    </ThemeProvider>,
  );
  expect(await screen.findByText('Nothing waiting. Good.')).toBeInTheDocument();
  return screen.getByRole('textbox', { name: 'Scan a tag to fix it' });
}

describe('PR Fix-it, since Quick reprice is its own page (2026-12-24)', () => {
  beforeEach(() => {
    api.listFixIssues.mockReset().mockResolvedValue([]);
    api.listFixitInventories.mockReset().mockResolvedValue([]);
    api.scanFix.mockReset();
  });

  it('has three tabs', async () => {
    await openPage();
    expect(screen.getAllByRole('button', { pressed: true }).map((b) => b.textContent)).toEqual(['To fix (0)']);
    expect(screen.getAllByRole('button', { pressed: false }).map((b) => b.textContent)).toEqual(['To relocate (0)', 'Fixed']);
  });

  it('a tag with nothing to fix goes to Quick reprice with its SKU', async () => {
    api.scanFix.mockResolvedValue({ status: 'no_problem', message: 'Nothing to fix.', item: { sku: 'ITM0000007', title: 'Brass lamp' } });
    const box = await openPage();
    fireEvent.change(box, { target: { value: 'ITM0000007' } });
    fireEvent.keyDown(box, { key: 'Enter' });
    expect(await screen.findByRole('link', { name: 'Quick reprice' })).toHaveAttribute('href', '/retail/quick-reprice?sku=ITM0000007');
  });

  it('so does a SKU typed that is not in the list', async () => {
    const box = await openPage();
    fireEvent.change(box, { target: { value: 'itm0000008' } });
    expect(screen.getByRole('link', { name: 'Quick reprice ITM0000008' })).toHaveAttribute('href', '/retail/quick-reprice?sku=ITM0000008');
  });
});
