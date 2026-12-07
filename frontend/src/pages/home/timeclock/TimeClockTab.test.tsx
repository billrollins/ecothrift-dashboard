import { ThemeProvider, createTheme } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SnackbarProvider } from 'notistack';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { HoursNag } from '../../../hooks/useHoursNag';
import type { MyPeriod, MyPeriodWorked, TimeEntry, WeeklyHoursStatus } from '../../../types/hr.types';
import TimeClockTab from './TimeClockTab';
import { clockGroupsFromTiles } from '../../../components/hr/ShiftPicker';
import type { ClockTile } from '../../../api/hr.api';
import type { ScheduledShift } from '../../../api/schedule.api';
import { upcomingShifts } from './MySchedule';
import { clockInChoices } from './NowCard';
import { pastRows, shiftRows } from './shifts';
import { weekWarning } from './weekHours';
import { payrollDue } from '../../../hooks/usePayrollCheck';

const state = vi.hoisted(() => ({
  entry: null as TimeEntry | null,
  period: null as MyPeriod | null,
  earlier: null as MyPeriod | null,
  asked: [] as Array<string | null | undefined>,
  weekly: null as WeeklyHoursStatus | null,
  myWeek: { start: '2026-11-09', end: '2026-11-22', shifts: [] as ScheduledShift[] },
  manager: false,
}));

vi.mock('../../../hooks/useAuth', () => ({
  useAuth: () => ({
    user: state.manager
      ? { id: 1, first_name: 'Ashley', language: 'en', access: ['hr.schedule:write'] }
      : { id: 1, first_name: 'Ashley', language: 'en', access: [] },
  }),
}));

vi.mock('../../../api/schedule.api', async (orig) => ({
  ...(await orig<typeof import('../../../api/schedule.api')>()),
  getMyWeek: async () => ({ data: state.myWeek }),
}));

const TILES: ClockTile[] = [
  { id: 1, name: 'Retail Open', department: 'Retail', department_slug: 'retail', department_sort: 1, punch_code: 'retail_open' },
  { id: 2, name: 'Retail Close', department: 'Retail', department_slug: 'retail', department_sort: 1, punch_code: 'retail_close' },
  { id: 3, name: 'Office', department: 'Office', department_slug: 'office', department_sort: 4, punch_code: 'office' },
];

vi.mock('../../../api/hr.api', async (orig) => ({
  ...(await orig<typeof import('../../../api/hr.api')>()),
  getClockTiles: async () => ({ data: TILES }),
}));

vi.mock('../../../hooks/useTimeClock', () => ({
  useWeeklyHoursStatus: () => ({ data: state.weekly, isLoading: false, dataUpdatedAt: Date.now() }),
  useMyPeriod: (date?: string | null) => {
    state.asked.push(date);
    return { data: date ? state.earlier : state.period, isLoading: false, isError: false };
  },
  useMyPay: () => ({ isLoading: false, data: [] }),
  useCurrentEntry: () => ({ data: state.entry, isLoading: false }),
  useClockIn: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useClockOut: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useSetShift: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useStartBreak: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useEndBreak: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useFixForgotten: () => ({ mutateAsync: vi.fn(), isPending: false }),
}));

vi.mock('../../../hooks/useRoutines', () => ({
  useMyRoutineRuns: () => ({ isLoading: false, isError: false, data: { open: [], done: [], drafts: [], on_demand: [], idle_prompt_minutes: 20 } }),
}));

function setDesk(desk: boolean) {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: desk ? query.includes('min-width') : query.includes('max-width'),
    media: query,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchEvent: vi.fn(),
  }));
}

const week = (worked: string, limit = '40.00'): WeeklyHoursStatus => ({
  week_start: '2026-11-09',
  week_end: '2026-11-15',
  hours_worked: worked,
  hours_limit: limit,
  hours_remaining: String(Math.max(parseFloat(limit) - parseFloat(worked), 0)),
  is_at_limit: parseFloat(worked) >= parseFloat(limit),
  is_over_limit: parseFloat(worked) > parseFloat(limit),
  overtime_hours: '0.00',
});

function entry(over: Partial<TimeEntry> = {}): TimeEntry {
  return {
    id: 1, employee: 1, employee_name: 'Ashley Tester', date: '2026-11-12',
    clock_in: '2026-11-12T15:00:00Z', clock_out: '2026-11-12T23:00:00Z', shift: 'retail_open', shift_label: 'Retail Open',
    shift_department: 'Retail', break_minutes: 30, on_break: false, break_started_at: null, total_hours: '7.50',
    status: 'pending', approved_by: null, approved_by_name: null, notes: '', created_at: '', updated_at: '', ...over,
  };
}

const worked = (over: Partial<MyPeriodWorked> = {}): MyPeriodWorked => ({ ...entry(), change: null, ...over });

function period(over: Partial<MyPeriod> = {}): MyPeriod {
  return {
    date_from: '2026-11-09', date_to: '2026-11-22', label: 'Nov 09 - 22, 2026', today: '2026-11-13', is_current: true, payroll: null, days_left: 9,
    on_payroll: true,
    so_far: { hours: '15.50', overtime_hours: '0.00', pending_hours: '15.50', shift_count: 2, pay: '232.50' },
    ahead: { hours: '16.00', shift_count: 2, pay: '240.00' },
    expected: { hours: '31.50', overtime_hours: '0.00', pay: '472.50' },
    weeks: [
      { start: '2026-11-09', end: '2026-11-15', worked: '15.50', ahead: '8.00', limit: '40.00', is_current: true },
      { start: '2026-11-16', end: '2026-11-22', worked: '0.00', ahead: '8.00', limit: '40.00', is_current: false },
    ],
    days: [
      {
        date: '2026-11-11', is_today: false, is_past: true,
        scheduled: [{ id: 5, date: '2026-11-11', start_time: '09:00', end_time: '17:00', text: '9am-5pm', hours: 8, hours_ahead: '0.00', department_name: 'Retail' }],
        worked: [worked({ id: 11, date: '2026-11-11', change: { id: 3, status: 'pending', review_note: '' } })],
        day_off: null,
      },
      { date: '2026-11-12', is_today: false, is_past: true, scheduled: [], worked: [worked({ id: 12, status: 'flagged' })], day_off: null },
      {
        date: '2026-11-14', is_today: false, is_past: false,
        scheduled: [{ id: 6, date: '2026-11-14', start_time: '09:00', end_time: '17:00', text: '9am-5pm', hours: 8, hours_ahead: '8.00', department_name: 'Retail' }],
        worked: [], day_off: null,
      },
    ],
    requests: [{
      id: 21, kind: 'off', date: '2026-11-20', end_date: '2026-11-20', start_time: null, end_time: null, note: 'Dentist',
      status: 'pending', reply: '', decided_by_name: '', decided_at: null, created_at: '2026-11-10T12:00:00Z',
    }],
    ...over,
  };
}

const shift = (id: number, date: string, over: Partial<ScheduledShift> = {}): ScheduledShift => ({
  id, employee: 1, employee_name: 'Ashley Tester', date, start_time: '09:00', end_time: '17:00', text: '9am-5pm', hours: 8,
  department: 1, department_name: 'Retail', flexible: false, note: '', ...over,
});

const tc = (key: string, vars?: Record<string, string | number>) => `${key}${vars ? JSON.stringify(vars) : ''}`;
const NONE: HoursNag = { level: 'none', worked: 0, limit: 40, left: 40, clockOutBy: null };

function Where() {
  const location = useLocation();
  return <div data-testid="where">{location.pathname}{location.search}</div>;
}

function renderTab(path = '/dashboard?tab=myday') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <ThemeProvider theme={createTheme()}>
      <QueryClientProvider client={client}>
        <SnackbarProvider>
          <MemoryRouter initialEntries={[path]}>
            <Routes>
              <Route path="/dashboard" element={<TimeClockTab />} />
              <Route path="*" element={null} />
            </Routes>
            <Where />
          </MemoryRouter>
        </SnackbarProvider>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe('weekWarning (the overtime warning)', () => {
  it('says the hours left, and what the schedule adds this week', () => {
    expect(weekWarning(week('20.00'), NONE, null, undefined, tc, 'en')).toMatchObject({ tone: 'quiet', text: 'hLeft{"left":"20"}' });
    const text = weekWarning(week('20.00'), NONE, null, period(), tc, 'en').text;
    expect(text).toBe('hLeft{"left":"20"} scheduledAhead{"ahead":"8"}');
  });

  it('warns ahead when the schedule takes the week past what they are cleared for', () => {
    const p = period({ weeks: [{ start: '2026-11-09', end: '2026-11-15', worked: '36.00', ahead: '8.00', limit: '40.00', is_current: true }] });
    expect(weekWarning(week('36.00'), NONE, null, p, tc, 'en')).toMatchObject({
      tone: 'wait', text: 'scheduleOver{"total":"44","over":"4","limit":"40"}',
    });
  });

  it('on the clock: the time to clock out by an hour out, clock out now at the limit, the red flag past it', () => {
    const open = entry({ clock_out: null });
    const soft: HoursNag = { level: 'soft', worked: 39.5, limit: 40, left: 0.5, clockOutBy: new Date(2026, 10, 13, 16, 30) };
    expect(weekWarning(week('39.50'), soft, open, undefined, tc, 'en')).toMatchObject({
      tone: 'wait', worked: 39.5, text: 'soonLeft{"left":"30 min","time":"4:30 PM","limit":"40"}',
    });
    const hard: HoursNag = { level: 'hard', worked: 40, limit: 40, left: 0, clockOutBy: null };
    expect(weekWarning(week('40.00'), hard, open, undefined, tc, 'en')).toMatchObject({ tone: 'problem', text: 'atLimit{"limit":"40"}' });
    expect(weekWarning(week('43.20'), NONE, null, undefined, tc, 'en').tone).toBe('problem');
  });

  it('counts the overtime allowance in the limit', () => {
    expect(weekWarning(week('42.00', '45.00'), NONE, null, undefined, tc, 'en')).toMatchObject({ tone: 'quiet', limit: 45 });
  });
});

describe('payroll day (#254)', () => {
  beforeEach(() => {
    setDesk(true);
    state.entry = null;
    state.weekly = week('0.00');
    state.asked = [];
  });

  it('payrollDue is the Monday and Tuesday that open a period, naming the period being paid', () => {
    expect(payrollDue('2026-12-07')).toEqual({ date_from: '2026-11-23', date_to: '2026-12-06' });
    expect(payrollDue('2026-12-08')).toEqual({ date_from: '2026-11-23', date_to: '2026-12-06' });
    expect(payrollDue('2026-12-09')).toBeNull();
    expect(payrollDue('2026-12-06')).toBeNull();
  });

  it('Past shifts opens on the period being paid, with Payroll and its total; › goes back to today\'s', async () => {
    state.period = period({ date_from: '2026-12-07', date_to: '2026-12-20', label: 'Dec 07 - 20, 2026', today: '2026-12-07', days: [],
      payroll: { date_from: '2026-11-23', date_to: '2026-12-06', label: 'Nov 23 - Dec 06, 2026' } });
    state.earlier = period({ date_from: '2026-11-23', date_to: '2026-12-06', label: 'Nov 23 - Dec 06, 2026', is_current: false,
      so_far: { hours: '61.25', overtime_hours: '0.00', pending_hours: '61.25', shift_count: 8, pay: null } });
    renderTab();
    const card = await screen.findByTestId('past-shifts');
    expect(within(card).getByTestId('payroll-period')).toHaveTextContent('Payroll');
    expect(within(card).getByTestId('period-total')).toHaveTextContent('61.25 h');
    expect(state.asked).toContain('2026-11-23');
    expect(within(card).getAllByTestId(/^shift-row-/).length).toBeGreaterThan(0);
    await userEvent.click(within(card).getByTestId('period-later'));
    await waitFor(() => expect(within(screen.getByTestId('past-shifts')).queryByTestId('payroll-period')).toBeNull());
    expect(within(screen.getByTestId('past-shifts')).getByTestId('period-later')).toBeDisabled();
  });
});

describe('shiftRows and pastRows', () => {
  it('one row per shift worked, the schedule on the day, a status that says what needs a look', () => {
    const rows = shiftRows(period(), tc as never, 'en');
    expect(rows.map((r) => [r.day, r.scheduled, r.status?.label ?? null, Boolean(r.fix)])).toEqual([
      ['Wed Nov 11', '9am-5pm Retail', 'fixAsked', false],
      ['Thu Nov 12', '', 'needsFix', true],
      ['Sat Nov 14', '9am-5pm Retail', 'upcoming', false],
    ]);
    expect(rows[1].hours).toBe('7.50 h');
  });

  it('past shifts are newest first and leave out what is still ahead', () => {
    expect(pastRows(period(), tc as never, 'en').map((r) => r.day)).toEqual(['Thu Nov 12', 'Wed Nov 11']);
  });
});

describe('upcomingShifts and clockInChoices', () => {
  it('my shifts from today on, in order, with a line where next week starts', () => {
    const rows = upcomingShifts('2026-11-09', [shift(3, '2026-11-17'), shift(2, '2026-11-14'), shift(1, '2026-11-13'), shift(9, '2026-11-11')], '2026-11-13');
    expect(rows.map((r) => [r.id, r.isToday, r.startsNextWeek])).toEqual([[1, true, false], [2, false, false], [3, false, true]]);
  });

  it("offers today's scheduled department to clock in, every shift when nothing is scheduled", () => {
    const groups = clockGroupsFromTiles(TILES);
    expect(clockInChoices(groups, [shift(1, '2026-11-13', { department_name: 'Office' })], 'en')).toEqual({
      primary: [{ key: 'office', label: 'Office', dept: 'office' }], others: true,
    });
    const none = clockInChoices(groups, [], 'en');
    expect(none.others).toBe(false);
    expect(none.primary.map((c) => c.key)).toEqual(['retail_open', 'retail_close', 'office']);
  });
});

describe('TimeClockTab', () => {
  beforeEach(() => {
    state.myWeek = { start: '2026-11-09', end: '2026-11-22', shifts: [] };
    state.manager = false;
    state.entry = null;
    state.period = period();
    state.weekly = week('15.50');
    setDesk(false);
  });

  it('one screen: Now, My schedule, Pay, Time off and Past shifts; no Mine | Everyone switch', async () => {
    renderTab();
    for (const id of ['time-clock-card', 'my-schedule', 'pay-card', 'time-off-card', 'past-shifts']) {
      expect(screen.getByTestId(id)).toBeInTheDocument();
    }
    expect(screen.queryByTestId('time-clock-everyone-tab')).not.toBeInTheDocument();
    expect(screen.getByTestId('week-warning')).toHaveTextContent('24.5 h left');
    expect(await screen.findByText('Nothing scheduled yet')).toBeInTheDocument();
  });

  it('pay stays hidden until the eye; then so far and expected', async () => {
    const user = userEvent.setup();
    renderTab();
    const pay = screen.getByTestId('pay-card');
    expect(within(pay).getByText('15.50 h · 2 shifts')).toBeInTheDocument();
    expect(within(pay).queryByText('$232.50')).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Show pay' }));
    expect(within(pay).getByText('$232.50')).toBeInTheDocument();
    expect(within(pay).getByText('$472.50')).toBeInTheDocument();
    expect(within(pay).getByText('Expected Nov 22')).toBeInTheDocument();
  });

  it('off payroll: hours, no dollars and no eye', () => {
    state.period = period({
      on_payroll: false,
      so_far: { hours: '15.50', overtime_hours: '0.00', pending_hours: '0.00', shift_count: 2, pay: null },
      ahead: { hours: '16.00', shift_count: 2, pay: null },
      expected: { hours: '31.50', overtime_hours: '0.00', pay: null },
    });
    renderTab();
    const pay = screen.getByTestId('pay-card');
    expect(within(pay).getByText('31.50 h')).toBeInTheDocument();
    expect(within(pay).queryByText(/\$|••/)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Show pay' })).not.toBeInTheDocument();
  });

  it('Fix on a past shift opens a time change request; Request opens the time off ask', async () => {
    const user = userEvent.setup();
    renderTab();
    const past = screen.getByTestId('past-shifts');
    expect(within(past).getByText('Fix asked')).toBeInTheDocument();
    expect(within(past).getByText('Needs a fix')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Fix this shift: Thu Nov 12' }));
    expect(await screen.findByText('Request time change')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(within(screen.getByTestId('time-off-card')).getByText('Day off Fri Nov 20')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Request time off' }));
    expect(await screen.findByText('Days off are unpaid.')).toBeInTheDocument();
  });

  it.each([false, true])('Store schedule is the one link to the Schedule page (manager: %s, #239)', async (manager) => {
    state.manager = manager;
    const user = userEvent.setup();
    renderTab();
    const links = within(screen.getByTestId('my-schedule')).getAllByRole('link');
    expect(links).toHaveLength(1);
    expect(links[0]).toHaveAttribute('href', '/people/schedule');
    await user.click(links[0]);
    expect(screen.getByTestId('where')).toHaveTextContent(/^\/people\/schedule$/);
  });

  it('an old store schedule link goes to the page and draws none of the tab (#239)', () => {
    renderTab('/dashboard?tab=myday&view=everyone');
    expect(screen.getByTestId('where')).toHaveTextContent(/^\/people\/schedule$/);
    expect(screen.queryByTestId('time-clock-mine')).not.toBeInTheDocument();
  });

  it("clocked out with a shift today: one Clock in button for that department, the rest under Other shift", async () => {
    const today = new Date();
    const ymd = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
    state.myWeek = { start: ymd, end: ymd, shifts: [shift(1, ymd, { department_name: 'Office' })] };
    renderTab();
    expect(await screen.findByTestId('clock-in-primary')).toHaveTextContent('Clock in · Office');
    expect(screen.getByText('Scheduled 9am-5pm')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Other shift' })).toBeInTheDocument();
    expect(await screen.findByTestId('my-shift-1')).toHaveTextContent('Today');
  });

  it('on the clock: break and clock out; Clock out waits while on break', () => {
    state.entry = entry({ clock_out: null, on_break: true, break_started_at: new Date().toISOString(), clock_in: new Date().toISOString() });
    renderTab();
    expect(screen.getByRole('button', { name: 'Clock out' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'End break' })).toBeEnabled();
  });

  it('on a desk the band names the tab once and the body does not repeat it', () => {
    setDesk(true);
    renderTab();
    expect(screen.getAllByRole('heading', { level: 1 }).map((h) => h.textContent)).toEqual(['TimeClock']);
  });
});
