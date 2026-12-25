import { ThemeProvider, createTheme } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SnackbarProvider } from 'notistack';
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, useLocation, useNavigate } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { NotificationBell } from './NotificationBell';

const state = vi.hoisted(() => ({
  superuser: false,
  unread: 0,
  approvals: 0,
  work: { count: 0, nagCount: 0, nagTone: 'none', owed: [], next: null } as Record<string, unknown>,
  hours: 'none' as string,
  buying: { ending: [], buy_now: [], unrecorded: [], count: 0, tone: 'none' } as Record<string, unknown>,
  safe: false,
  texts: 0,
}));

vi.mock('../../hooks/useAuth', () => ({
  useAuth: () => ({
    user: { id: 1, first_name: 'Bill', role: 'Admin', is_superuser: state.superuser, language: 'en' },
    logout: vi.fn(),
    hasRole: () => false,
  }),
}));
// Payroll day depends on the calendar; the bell's other rows are tested without it (#254).
vi.mock('../../hooks/usePayrollCheck', () => ({
  usePayrollCheck: () => ({ due: null, checked: true, markChecked: () => {} }),
}));
vi.mock('../../api/texting.api', () => ({
  useUnreadTexts: (enabled: boolean) => (enabled ? state.texts : 0),
}));
vi.mock('../../hooks/useSafe', () => ({
  useSafe: () => ({ data: state.safe ? { needs_swap: true } : undefined }),
}));
vi.mock('../../api/messages.api', () => ({
  getUnread: async () => ({ data: { unread: state.unread } }),
}));
vi.mock('../../api/approvalRequests.api', () => ({
  fetchApprovalRequests: async () => Array.from({ length: state.approvals }, (_, i) => ({ id: i + 1, status: 'pending' })),
}));
vi.mock('../../hooks/useMyWork', () => ({
  useMyWork: () => ({ work: state.work, isLoading: false }),
}));
vi.mock('../../hooks/useHoursNag', () => ({
  useHoursNag: () => ({ level: state.hours, worked: 20, limit: 40, left: 20, clockOutBy: null }),
}));
vi.mock('../../hooks/useBuyingNags', () => ({
  useBuyingNags: () => state.buying,
}));
vi.mock('../routines/NagMessages', () => ({
  useNagMessages: () => ({ messages: [], busy: false, firstName: 'Bill', heard: vi.fn(), notMe: vi.fn() }),
  NagMessages: () => null,
}));

const theme = createTheme();

let goBack: () => void;
function Where() {
  const location = useLocation();
  const navigate = useNavigate();
  goBack = () => navigate(-1);
  return <div data-testid="where">{location.pathname}{location.search}</div>;
}

function renderBell(path = '/inventory/search') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <ThemeProvider theme={theme}>
        <SnackbarProvider>
          <MemoryRouter initialEntries={[path]}>
            <NotificationBell />
            <Where />
          </MemoryRouter>
        </SnackbarProvider>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

function count(testId: string) {
  return screen.getByTestId(`${testId}-count`).textContent;
}

describe('NotificationBell', () => {
  beforeEach(() => {
    state.superuser = false;
    state.unread = 0;
    state.approvals = 0;
    state.texts = 0;
    state.work = { count: 0, nagCount: 0, nagTone: 'none', owed: [], next: null };
    state.hours = 'none';
    state.buying = { ending: [], buy_now: [], unrecorded: [], count: 0, tone: 'none' };
    localStorage.clear();
  });

  it('badge is the total of messages, routines due and (owner) approvals', async () => {
    state.superuser = true;
    state.unread = 3;
    state.approvals = 2;
    state.work = { count: 4, nagCount: 5, nagTone: 'amber', owed: [], next: null };
    renderBell();
    await waitFor(() => expect(screen.getByTestId('notification-bell-badge')).toHaveTextContent('10'));
    expect(screen.getByTestId('notification-bell')).toHaveAccessibleName('Notifications: 10');
  });

  it('lists each row with its own count', async () => {
    const user = userEvent.setup();
    state.superuser = true;
    state.unread = 3;
    state.approvals = 2;
    state.work = { count: 4, nagCount: 5, nagTone: 'amber', owed: [], next: null };
    renderBell();
    await waitFor(() => expect(screen.getByTestId('notification-bell-badge')).toHaveTextContent('10'));
    await user.click(screen.getByTestId('notification-bell'));
    expect(count('bell-row-messages')).toBe('3');
    expect(count('bell-row-routines')).toBe('5');
    expect(count('bell-row-approvals')).toBe('2');
  });

  it('leaves out Approvals waiting for anyone but a superuser, and does not add them to the total', async () => {
    const user = userEvent.setup();
    state.approvals = 4;
    state.unread = 1;
    renderBell();
    await waitFor(() => expect(screen.getByTestId('notification-bell-badge')).toHaveTextContent('1'));
    await user.click(screen.getByTestId('notification-bell'));
    expect(screen.queryByTestId('bell-row-approvals')).not.toBeInTheDocument();
  });

  it('has no badge and says so when nothing is waiting', async () => {
    const user = userEvent.setup();
    renderBell();
    await user.click(screen.getByTestId('notification-bell'));
    expect(screen.getByText('Nothing new.')).toBeInTheDocument();
    expect(screen.getByTestId('notification-bell-badge').querySelector('.MuiBadge-badge')).toHaveClass('MuiBadge-invisible');
  });

  it('opens Messages, Routines, and Requests from their rows', async () => {
    const user = userEvent.setup();
    state.superuser = true;
    state.unread = 1;
    renderBell();
    await user.click(screen.getByTestId('notification-bell'));
    await user.click(screen.getByTestId('bell-row-messages'));
    expect(screen.getByTestId('where')).toHaveTextContent('/messages');

    await user.click(screen.getByTestId('notification-bell'));
    // Routines waiting open the Routines tab, where they run now (#137).
    await user.click(screen.getByTestId('bell-row-routines'));
    expect(screen.getByTestId('where')).toHaveTextContent('/dashboard?tab=routines');
    expect(localStorage.getItem('ecothrift.dashboard.tab.v1.1')).toBe('routines');

    await user.click(screen.getByTestId('notification-bell'));
    await user.click(screen.getByTestId('bell-row-approvals'));
    expect(screen.getByTestId('where')).toHaveTextContent('/owner/approvals');
  });

  it('tells the owner and managers when the office cash needs a swap with the safe (2026-11-02)', async () => {
    state.safe = true;
    renderBell();
    await userEvent.setup().click(await screen.findByTestId('notification-bell'));
    expect(await screen.findByTestId('bell-row-safe')).toHaveTextContent('Office cash: swap with the safe');
    state.safe = false;
  });

  it('shows the owner and managers new texts to our number and opens Texts (#132)', async () => {
    const user = userEvent.setup();
    state.superuser = true;
    state.texts = 2;
    renderBell();
    await waitFor(() => expect(screen.getByTestId('notification-bell-badge')).toHaveTextContent('2'));
    await user.click(screen.getByTestId('notification-bell'));
    expect(count('bell-row-texts')).toBe('2');
    await user.click(screen.getByTestId('bell-row-texts'));
    expect(screen.getByTestId('where')).toHaveTextContent('/texts');
  });

  it('has no Texts row for staff who are not managers', async () => {
    const user = userEvent.setup();
    state.texts = 2;
    renderBell();
    await user.click(screen.getByTestId('notification-bell'));
    expect(screen.queryByTestId('bell-row-texts')).not.toBeInTheDocument();
  });

  const closing = () => {
    const ends = new Date(Date.now() + 4 * 60_000).toISOString();
    state.buying = {
      ending: [{ id: 7, title: 'Oral Care', marketplace: 'Costco', end_time: ends, current_price: 1525, minutes_left: 4,
        max_bid: 6050, max_is_buyer: true, room: 4525, rough: false, tone: 'red' }],
      buy_now: [], unrecorded: [], count: 1, tone: 'red',
    };
  };

  it("opens its panel by itself when one of the buyer's lots has five minutes left", async () => {
    closing();
    renderBell();
    await userEvent.setup().click(await screen.findByText('Ends in 4 min · $4,525 under your max'));
    expect(screen.getByTestId('where')).toHaveTextContent('/buying/auctions/7');
  });

  it('says so in a toast on Auctions, where the panel would take the cursor from his bid', async () => {
    closing();
    renderBell('/buying/auctions/3');
    expect(await screen.findByText(/^Ends \d+:\d\d [AP]M: Costco Oral Care · \$4,525 under your max$/)).toBeInTheDocument();
    expect(screen.queryByText('Notifications')).toBeNull();
    await userEvent.setup().click(screen.getByRole('button', { name: 'Open' }));
    expect(screen.getByTestId('where')).toHaveTextContent('/buying/auctions/7');
    act(() => goBack());
    expect(screen.getByTestId('where')).toHaveTextContent('/buying/auctions/7'); // it took the place of lot 3: nothing before it
  });

  it('only rings when he already has that lot open', async () => {
    closing();
    renderBell('/buying/auctions/7');
    await waitFor(() => expect(localStorage.getItem('buying_alarms')).toContain('"7"'));
    expect(screen.queryByText(/^Ends /)).toBeNull();
    expect(screen.queryByText('Notifications')).toBeNull();
  });
});
