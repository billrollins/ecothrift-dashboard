/** The Store schedule's address and the old links that land on it (Dash Update #239), through the real routes. */
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Outlet, useLocation } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
// The pages the old links pass through, loaded up front so a cold start is not counted against a test.
import './pages/DashboardPage';
import './pages/home/timeclock/TimeClockTab';
import './pages/hr/HrPage';

const state = vi.hoisted(() => ({ access: [] as string[] }));
const auth = vi.hoisted(() => ({
  useAuth: () => ({
    isAuthenticated: true,
    isLoading: false,
    user: { id: 1, role: 'Employee', is_superuser: false, language: 'en', access: state.access },
  }),
}));
vi.mock('./contexts/AuthContext', () => auth);
vi.mock('./hooks/useAuth', () => auth);
vi.mock('./components/layout/MainLayout', () => ({ default: () => <Outlet /> }));
vi.mock('./pages/routines/runners/PendingBstockLoginNotice', () => ({ PendingBstockLoginNotice: () => null }));
vi.mock('./pages/people/SchedulePage', () => ({
  default: ({ build }: { build?: boolean }) => <div>{build ? 'the builder' : 'the store schedule'}</div>,
}));

function Where() {
  const { pathname, search } = useLocation();
  return <div data-testid="where">{pathname}{search}</div>;
}

function open(path: string) {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[path]}>
        <App />
        <Where />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Store schedule routes', () => {
  beforeEach(() => { state.access = []; });

  it('opens for every staff login at its own address', async () => {
    open('/schedule');
    expect(await screen.findByText('the store schedule')).toBeInTheDocument();
  });

  it.each(['/dashboard?tab=myday&view=everyone', '/today?view=everyone', '/people/schedule', '/hr/schedule'])('a staff login opening %s lands on it', async (path) => {
    open(path);
    expect(await screen.findByText('the store schedule', {}, { timeout: 15_000 })).toBeInTheDocument();
    expect(screen.getByTestId('where')).toHaveTextContent(/^\/schedule$/);
  });

  it('a manager still builds the week at /people/schedule, and reads the Store schedule like everyone', async () => {
    state.access = ['hr.schedule:write'];
    const { unmount } = open('/people/schedule');
    expect(await screen.findByText('the builder')).toBeInTheDocument();
    unmount();
    open('/schedule');
    expect(await screen.findByText('the store schedule')).toBeInTheDocument();
  });
});
