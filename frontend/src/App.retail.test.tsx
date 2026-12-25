/** Retail's three new addresses and the old links that land on Quick reprice (2026-12-24), through the real routes. */
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Outlet, useLocation } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import App from './App';

const auth = vi.hoisted(() => ({
  useAuth: () => ({
    isAuthenticated: true,
    isLoading: false,
    user: { id: 1, role: 'Employee', is_superuser: false, language: 'en', access: [] },
  }),
}));
vi.mock('./contexts/AuthContext', () => auth);
vi.mock('./hooks/useAuth', () => auth);
vi.mock('./components/layout/MainLayout', () => ({ default: () => <Outlet /> }));
vi.mock('./pages/routines/runners/PendingBstockLoginNotice', () => ({ PendingBstockLoginNotice: () => null }));
vi.mock('./pages/retail/AttentionPage', () => ({ default: () => <div>needs attention</div> }));
vi.mock('./pages/retail/QuickRepricePage', () => ({ default: () => <div>quick reprice</div> }));
vi.mock('./pages/retail/ArchivePage', () => ({ default: () => <div>the archive</div> }));
vi.mock('./pages/inventory/count/PrFixitPage', () => ({ default: () => <div>pr fix-it</div> }));

function Where() {
  const { pathname, search } = useLocation();
  return <div data-testid="where">{pathname}{search}</div>;
}

async function opens(path: string, page: string, at: string) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[path]}>
        <App />
        <Where />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  expect(await screen.findByText(page, {}, { timeout: 15_000 })).toBeInTheDocument();
  expect(screen.getByTestId('where').textContent).toBe(at);
}

describe('Retail routes', () => {
  it.each([
    ['/retail/attention', 'needs attention'],
    ['/retail/quick-reprice', 'quick reprice'],
    ['/retail/quick-reprice?mode=ai&sku=ITM0000011', 'quick reprice'],
    ['/retail/archive', 'the archive'],
  ])('%s opens for any staff login', (path, page) => opens(path, page, path));

  it.each([
    ['/inventory/quick-reprice', '/retail/quick-reprice'],
    ['/inventory/quick-reprice?sku=ITM0000011', '/retail/quick-reprice?sku=ITM0000011'],
    ['/inventory/pr-fixit?tab=reprice', '/retail/quick-reprice'],
    ['/inventory/pr-fixit?tab=reprice&sku=ITM0000011', '/retail/quick-reprice?sku=ITM0000011'],
  ])('%s lands on Quick reprice with its item', (path, at) => opens(path, 'quick reprice', at));

  it.each(['/inventory/pr-fixit', '/inventory/pr-fixit?count=4', '/inventory/pr-fixit?tab=fix'])(
    '%s still opens PR Fix-it',
    (path) => opens(path, 'pr fix-it', path),
  );
});
