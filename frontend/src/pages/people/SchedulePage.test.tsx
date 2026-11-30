import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SnackbarProvider } from 'notistack';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ScheduleRequest, ScheduleWeek } from '../../api/schedule.api';
import { groupByWeek } from '../../components/hr/MyWeek';
import SchedulePage, { STORE_MIN_W, weekLabel } from './SchedulePage';

const api = vi.hoisted(() => ({
  getScheduleWeek: vi.fn(),
  createScheduledShift: vi.fn(),
  updateScheduledShift: vi.fn(),
  deleteScheduledShift: vi.fn(),
  copyScheduleWeek: vi.fn(),
  fillScheduleFromUsual: vi.fn(),
  clearScheduleWeek: vi.fn(),
  recordCallIn: vi.fn(),
  getScheduleRequests: vi.fn(),
  askScheduleChange: vi.fn(),
  withdrawScheduleRequest: vi.fn(),
  decideScheduleRequest: vi.fn(),
}));
vi.mock('../../api/schedule.api', () => api);
// The reader is Carrie (id 5): staff ask about their own days only.
vi.mock('../../contexts/AuthContext', () => ({ useAuth: () => ({ user: { id: 5 } }) }));
vi.mock('../../api/hr.api', () => ({
  getDepartments: vi.fn().mockResolvedValue({ data: [{ id: 1, name: 'Retail' }, { id: 2, name: 'Processing' }] }),
}));

const WEEK: ScheduleWeek = {
  start: '2026-10-19', end: '2026-10-25',
  days: ['2026-10-19', '2026-10-20', '2026-10-21', '2026-10-22', '2026-10-23', '2026-10-24', '2026-10-25'],
  people: [
    { id: 6, name: 'Dave T', department: 2, department_name: 'Processing', fixed: false, hours: 8, call_ins: { d30: 0, d90: 0, no_show_90: 0 },
      usual: [0, 1, 2, 3, 4].map((weekday) => ({ weekday, start_time: '09:00', end_time: '17:00', department: 2, department_name: 'Processing', flexible: true })) },
    { id: 5, name: 'Carrie T', department: 1, department_name: 'Retail', fixed: true, usual: [], hours: 6, actual_hours: 6.25, call_ins: { d30: 2, d90: 3, no_show_90: 0 } },
  ],
  shifts: [
    { id: 11, employee: 5, employee_name: 'Carrie T', date: '2026-10-20', start_time: '09:00', end_time: '15:00', text: '9am-3pm', hours: 6, department: 1, department_name: 'Retail', flexible: false, note: '' },
    { id: 12, employee: 6, employee_name: 'Dave T', date: '2026-10-21', start_time: '08:00', end_time: '16:00', text: '8am-4pm', hours: 8, department: 2, department_name: 'Processing', flexible: true, note: 'Truck day' },
    { id: 13, employee: 6, employee_name: 'Dave T', date: '2026-10-22', start_time: '09:00', end_time: '17:00', text: '9am-5pm', hours: 8, department: 2, department_name: 'Processing', flexible: true, note: '' },
    { id: 14, employee: 5, employee_name: 'Carrie T', date: '2026-10-22', start_time: '09:00', end_time: '15:00', text: '9am-3pm', hours: 6, department: 1, department_name: 'Retail', flexible: false, note: '' },
  ],
  actual: [{ employee: 5, date: '2026-10-20', start: '08:55', end: '15:10', open: false }],
  store_hours: ['2026-10-19', '2026-10-20', '2026-10-21', '2026-10-22', '2026-10-23', '2026-10-24', '2026-10-25']
    .map((date, i) => ({ date, open: i < 6, start: '09:00', end: '18:00' })),
  call_ins: [
    { id: 21, employee: 5, employee_name: 'Carrie T', shift_date: '2026-10-22', scheduled_shift: null, shift_text: '', kind: 'called_in', kind_label: 'Called in', called_at: null, reason: 'Sick', recorded_by: 'M', created_at: '' },
  ],
  fixed_departments: ['retail-operations'],
  can_edit: true,
  now: {},
};

/** MUI useMediaQuery reads matchMedia: true makes every min-width query match (a 1440 px desk), false a phone. */
function setWide(wide: boolean) {
  window.matchMedia = ((query: string) => ({
    matches: wide && query.includes('min-width'), media: query, onchange: null,
    addListener: () => {}, removeListener: () => {}, addEventListener: () => {}, removeEventListener: () => {},
    dispatchEvent: () => false,
  })) as unknown as typeof window.matchMedia;
}

/** The Schedule builder by default (#140: the only place the week changes); `build: false` is the Store schedule (#239). */
function renderPage({ build = true }: { build?: boolean } = {}) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <SnackbarProvider>
        <SchedulePage build={build} />
      </SnackbarProvider>
    </QueryClientProvider>,
  );
}

describe('SchedulePage', () => {
  beforeEach(() => {
    localStorage.clear();
    Object.values(api).forEach((fn) => fn.mockReset());
    api.getScheduleWeek.mockResolvedValue({ data: WEEK });
    api.createScheduledShift.mockResolvedValue({ data: {} });
    api.copyScheduleWeek.mockResolvedValue({ data: { made: 4 } });
    api.getScheduleRequests.mockResolvedValue({ data: [] });
    setWide(true);
  });

  it('groups by department, Retail first, and every department draws green bars', async () => {
    renderPage();
    const carrie = await screen.findByTestId('schedule-row-5');
    const sections = screen.getAllByTestId(/^section-/).map((el) => el.dataset.testid);
    expect(sections).toEqual(['section-1', 'section-2']);
    // Retail: a bar on the timeline with its times inside; a call-in keeps the bar and adds a red line (Bill 11-05).
    expect(within(carrie).getByTestId('bar-label-11')).toHaveTextContent('9-3');
    const thu = screen.getByTestId('cell-5-2026-10-22');
    expect(within(thu).getByTestId('bar-14')).toBeInTheDocument();
    expect(within(thu).getByTestId('callin-mark-14')).toHaveAttribute('aria-label', 'Called in: Sick');
    expect(within(thu).queryByTestId('callin-cell')).toBeNull();
    expect(within(carrie).getByTestId('callins-5')).toHaveAttribute('aria-label', expect.stringContaining('2 call-ins in 30 days'));
    expect(carrie).not.toHaveTextContent('2 / 3');
    // Processing (Dash Updates #74): bars like Retail on every day with a shift, even one that matches the usual week;
    // a day without a shift is empty (no "Off" chips, no usual-week line).
    const dave = screen.getByTestId('schedule-row-6');
    expect(screen.queryByTestId('usual-6')).toBeNull();
    expect(within(screen.getByTestId('cell-6-2026-10-21')).getByTestId('bar-label-12')).toHaveTextContent('8-4');
    expect(within(screen.getByTestId('cell-6-2026-10-22')).getByTestId('bar-label-13')).toHaveTextContent('9-5');
    expect(screen.getByTestId('cell-6-2026-10-19')).toHaveTextContent('');
    expect(screen.getByTestId('cell-6-2026-10-24')).toHaveTextContent('');
    expect(dave).not.toHaveTextContent('call-in');
    // Coverage: Carrie called in Thursday, so nobody is on the floor; Tuesday she covers 9-3 alone.
    expect(screen.getByTestId('coverage-1-2026-10-22')).toHaveTextContent('Gap 9-6');
    expect(screen.getByTestId('coverage-1-2026-10-20')).toHaveTextContent('Gap 3-6 +1');
    expect(screen.getByTestId('coverage-1-2026-10-19')).toHaveTextContent('Gap 9-6');
    expect(screen.getByTestId('section-1')).toHaveTextContent('Closed');
    // Part A: every department has coverage (no flags outside Retail); Sunday is a full day.
    // Lean (11-05): a count without a thin spot is the strip, its words on hover; the day names are said once.
    expect(screen.getByTestId('coverage-2-2026-10-21')).toHaveAttribute('aria-label', '1 on 8-4');
    expect(screen.getAllByRole('columnheader').map((th) => th.textContent)).toContain('Sun 25');
    // Actual clock times: a purple strip under the bar.
    expect(within(screen.getByTestId('cell-5-2026-10-20')).getByTestId('actual-strip')).toBeInTheDocument();
    // Hours on one line (11-05): worked / planned, amber with how far off the plan so far (a past week: all of it).
    // Worked | Due | Week (Bill 11-05: labelled columns); a past week is due in full.
    expect(within(screen.getByTestId('hours-5')).getAllByText(/./).map((el) => el.textContent)).toEqual(['6.3', '12', '12']);
    expect(screen.getByTestId('hours-5')).toHaveAttribute('aria-label', expect.stringContaining('Worked 6.3 of 12 h so far: 5.7 h behind'));
    expect(screen.getByTestId('hours-6')).toHaveTextContent('--16'); // no clock times to compare
    expect(screen.getByTestId('so-far-6')).toHaveTextContent('-');
  });

  it('hovering the shift bar shows the clocked times, not the scheduled ones', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByTestId('schedule-row-5');
    const cell = screen.getByTestId('cell-5-2026-10-20');
    const bar = within(cell).getAllByTestId(/^bar-/)[0];
    expect(bar).not.toHaveAttribute('title');
    await user.hover(bar);
    expect(await screen.findByRole('tooltip')).toHaveTextContent('Clocked 8:55 am-3:10 pm');
  });

  it('adds a shift on an empty day', async () => {
    const user = userEvent.setup();
    renderPage();
    const row = await screen.findByTestId('schedule-row-6');
    await user.click(screen.getByTestId('cell-6-2026-10-19')); // Monday
    await user.click(await screen.findByRole('button', { name: 'Add shift' }));
    await waitFor(() => expect(api.createScheduledShift).toHaveBeenCalledWith({
      employee: 6, date: '2026-10-19', department: 2, start_time: '09:00', end_time: '15:00', note: '',
    }));
  });

  it('opens the shift when a usual day is tapped', async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByTestId('cell-6-2026-10-22'));
    expect(await screen.findByRole('button', { name: 'Save' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Remove' })).toBeInTheDocument();
  });

  it('drags the end of a bar to new times, 15 minutes at a time', async () => {
    api.updateScheduledShift.mockResolvedValue({ data: {} });
    // The week's timeline is 8am-6pm (600 minutes) over 900 px: 1.5 px a minute.
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({ width: 900 } as DOMRect);
    renderPage();
    const handle = within(await screen.findByTestId('cell-5-2026-10-20')).getByTestId('handle-end-11');
    fireEvent.pointerDown(handle, { clientX: 100 });
    window.dispatchEvent(new MouseEvent('pointermove', { clientX: 140 })); // +26.7 min → snaps to +30
    window.dispatchEvent(new MouseEvent('pointerup', { clientX: 140 }));
    // The change waits, orange, until Save (Bill 11-05): nothing is sent yet.
    const bar = await screen.findByTestId('save-bar');
    expect(bar).toHaveTextContent('1 change not saved');
    expect(api.updateScheduledShift).not.toHaveBeenCalled();
    expect(screen.getByTestId('bar-label-11')).toHaveTextContent('9-3:30');
    fireEvent.click(within(bar).getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(api.updateScheduledShift).toHaveBeenCalledWith(11, { start_time: '09:00', end_time: '15:30' }));
    await waitFor(() => expect(screen.queryByTestId('save-bar')).not.toBeInTheDocument());
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    vi.restoreAllMocks();
  });

  it('a tap opens the day enlarged with its start and end', async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByTestId('bar-11'));
    const editor = await screen.findByTestId('day-editor');
    expect(within(editor).getByTestId('edge-start')).toHaveTextContent('9 am');
    expect(within(editor).getByTestId('edge-end')).toHaveTextContent('3 pm');
    expect(editor).toHaveTextContent('Clocked 8:55 am-3:10 pm');
  });

  it('on a phone shows one day at a time, everyone as bars', async () => {
    setWide(false);
    const user = userEvent.setup();
    renderPage();
    expect(await screen.findByTestId('schedule-phone')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Tue\s*20/ }));
    expect(within(screen.getByTestId('schedule-card-5')).getByTestId('bar-11')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Wed\s*21/ }));
    expect(within(screen.getByTestId('schedule-card-6')).getByTestId('bar-12')).toBeInTheDocument();
    expect(screen.getByTestId('coverage-2-2026-10-21')).toHaveAttribute('aria-label', '1 on 8-4');
  });

  it('collapses a flexible department', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByTestId('schedule-row-6');
    expect(screen.getByRole('button', { name: 'Hide Retail' })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Hide Processing' }));
    expect(screen.queryByTestId('schedule-row-6')).toBeNull();
    expect(screen.getByTestId('schedule-row-5')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Show Processing' }));
    expect(screen.getByTestId('schedule-row-6')).toBeInTheDocument();
  });

  it('copies last week onto this one', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByTestId('schedule-row-5');
    const start = api.getScheduleWeek.mock.calls[0][0] as string;
    await user.click(screen.getByRole('button', { name: 'Copy last week' }));
    await waitFor(() => expect(api.copyScheduleWeek).toHaveBeenCalled());
    const [from, to] = api.copyScheduleWeek.mock.calls[0];
    expect(to).toBe(start);
    // UTC, so a week with a clock change (Nov 1) is still 7 days.
    expect(new Date(`${to}T12:00Z`).getTime() - new Date(`${from}T12:00Z`).getTime()).toBe(7 * 86_400_000);
  });

  it('clears the week only after the manager types the word', async () => {
    // Dash Updates #74: no browser confirm(); the dialog says what goes and waits for "clear".
    api.clearScheduleWeek.mockResolvedValue({ data: { cleared: 4 } });
    const user = userEvent.setup();
    renderPage();
    await screen.findByTestId('schedule-row-5');
    await user.click(screen.getByRole('button', { name: 'Clear week' }));
    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveTextContent('removes all 4 shifts');
    const go = within(dialog).getByRole('button', { name: 'Clear week' });
    expect(go).toBeDisabled();
    await user.type(within(dialog).getByTestId('clear-week-confirm'), 'clea');
    expect(go).toBeDisabled();
    await user.type(within(dialog).getByTestId('clear-week-confirm'), 'r');
    await user.click(go);
    await waitFor(() => expect(api.clearScheduleWeek).toHaveBeenCalledWith('2026-10-19'));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });
  it('the Store schedule is read-only for a manager too, and the top bar names it (#140, #239)', async () => {
    // can_edit is true (a manager), but only the HR workspace's Schedule builder changes the week.
    renderPage({ build: false });
    const dave = await screen.findByTestId('schedule-row-6');
    expect(screen.queryByRole('heading')).toBeNull();
    expect(screen.queryByText('Copy last week')).not.toBeInTheDocument();
    expect(screen.queryByText('Clear week')).not.toBeInTheDocument();
    expect(screen.queryByTestId('handle-end-12')).toBeNull();
    // TimeClock has the requests.
    expect(screen.queryByTestId('requests-button')).toBeNull();
    await userEvent.click(dave.querySelectorAll('td')[2]);
    // The reader's own day asks for nothing here either.
    await userEvent.click(screen.getByTestId('cell-5-2026-10-24'));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('the builder leaves its name to the top bar (kit page)', async () => {
    renderPage();
    await screen.findByTestId('schedule-row-6');
    expect(screen.queryByRole('heading', { name: 'Schedule' })).toBeNull();
    expect(screen.getByRole('button', { name: 'Copy last week' })).toBeInTheDocument();
  });
});

describe('two weeks in one scroll (Bill, Dash Updates #74, 2026-11-05)', () => {
  const NEXT_DAYS = ['2026-10-26', '2026-10-27', '2026-10-28', '2026-10-29', '2026-10-30', '2026-10-31', '2026-11-01'];
  const NEXT: ScheduleWeek = {
    ...WEEK, start: '2026-10-26', end: '2026-11-01',
    days: NEXT_DAYS,
    store_hours: WEEK.store_hours.map((h, i) => ({ ...h, date: NEXT_DAYS[i] })),
    people: WEEK.people.map((p) => ({ ...p, actual_hours: null })),
    shifts: [{ ...WEEK.shifts[0], id: 41, date: '2026-10-27', start_time: '10:00', end_time: '16:00', text: '10am-4pm' }],
    actual: [], call_ins: [], requests: [],
  };
  beforeEach(() => {
    localStorage.clear();
    Object.values(api).forEach((fn) => fn.mockReset());
    api.getScheduleWeek.mockImplementation((start: string) => Promise.resolve({ data: start === '2026-10-26' ? NEXT : WEEK }));
    api.getScheduleRequests.mockResolvedValue({ data: [] });
    setWide(true);
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2026, 9, 20, 10, 0));
  });
  afterEach(() => vi.useRealTimers());

  it('runs on into next week; the header and hours follow once next Monday is reached', async () => {
    renderPage();
    expect(await screen.findByTestId('cell-5-2026-10-27')).toBeInTheDocument(); // next Tuesday, same scroll
    expect(screen.getByTestId('schedule-week-label')).toHaveTextContent('Oct 19-25');
    expect(screen.getByTestId('so-far-5')).toHaveTextContent('6.3');
    const scroller = screen.getByTestId('schedule-scroll');
    scroller.scrollLeft = 7 * 220;
    fireEvent.scroll(scroller);
    expect(await screen.findByText('Oct 26-Nov 1')).toBeInTheDocument();
    expect(screen.getByTestId('hours-5')).toHaveTextContent(/6$/); // next week: 6 planned
  });

  it('Cancel drops every unsaved change', async () => {
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({ width: 900 } as DOMRect);
    renderPage();
    const handle = within(await screen.findByTestId('cell-5-2026-10-20')).getByTestId('handle-end-11');
    fireEvent.pointerDown(handle, { clientX: 100 });
    window.dispatchEvent(new MouseEvent('pointermove', { clientX: 140 }));
    window.dispatchEvent(new MouseEvent('pointerup', { clientX: 140 }));
    const bar = await screen.findByTestId('save-bar');
    fireEvent.click(within(bar).getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByTestId('save-bar')).toBeNull();
    expect(screen.getByTestId('bar-label-11')).toHaveTextContent('9-3');
    expect(api.updateScheduledShift).not.toHaveBeenCalled();
    vi.restoreAllMocks();
  });
});

describe('the Store schedule on a desk (Bill, Dash Update #239, 2026-11-30)', () => {
  const NEXT: ScheduleWeek = {
    ...WEEK, start: '2026-10-26', end: '2026-11-01',
    days: ['2026-10-26', '2026-10-27', '2026-10-28', '2026-10-29', '2026-10-30', '2026-10-31', '2026-11-01'],
    shifts: [], actual: [], call_ins: [], requests: [],
  };
  /** The scroller's own width, measured in a real window: 1366 px wide is 1081, 1536 is 1266, 1920 is 1650. */
  function setScrollerWidth(width: number) {
    vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(width);
    vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
  }
  beforeEach(() => {
    localStorage.clear();
    Object.values(api).forEach((fn) => fn.mockReset());
    api.getScheduleWeek.mockImplementation((start: string) => Promise.resolve({ data: start === '2026-10-26' ? NEXT : WEEK }));
    setWide(true);
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2026, 9, 20, 10, 0));
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    setWide(true);
  });

  it.each([[1366, 1081], [1536, 1266], [1920, 1650]])('lays out Monday to Sunday inside a %i px window, hours kept', async (_window, width) => {
    setScrollerWidth(width);
    renderPage({ build: false });
    await screen.findByTestId('schedule-row-5');
    expect(screen.getAllByRole('columnheader').map((th) => th.textContent)).toEqual([
      '', 'WorkedDueWeek', 'Mon 19', 'Tue 20', 'Wed 21', 'Thu 22', 'Fri 23', 'Sat 24', 'Sun 25',
    ]);
    expect(screen.getByTestId('hours-5')).toBeInTheDocument();
    for (const id of ['schedule-head', 'schedule-grid']) {
      const table = screen.getByTestId(id);
      // As wide as the scroller, the seven day columns sharing what the name and hours leave: they fit by construction.
      expect(getComputedStyle(table).width).toBe('100%');
      expect(getComputedStyle(table).tableLayout).toBe('fixed');
      expect(parseFloat(getComputedStyle(table).minWidth)).toBe(STORE_MIN_W);
      expect(STORE_MIN_W).toBeLessThanOrEqual(width);
      const days = within(table).getAllByTestId('day-col');
      expect(days).toHaveLength(7);
      days.forEach((col) => expect(col.style.width).toBe(''));
    }
    // Nothing to slide: no day arrows, no Today button.
    expect(screen.queryByRole('button', { name: 'Later day' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Today' })).toBeNull();
  });

  it('a window too narrow for seven readable days keeps them all and slides them with the arrows', async () => {
    setScrollerWidth(STORE_MIN_W - 1);
    renderPage({ build: false });
    await screen.findByTestId('schedule-row-5');
    expect(within(screen.getByTestId('schedule-grid')).getAllByTestId('day-col')).toHaveLength(7);
    expect(await screen.findByRole('button', { name: 'Later day' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Today' })).toBeInTheDocument();
  });

  it('puts the times on their own line at one size, and a called-in shift keeps its bar', async () => {
    renderPage({ build: false });
    await screen.findByTestId('schedule-row-5');
    const label = screen.getByTestId('bar-label-11');
    expect(label).toHaveTextContent('9-3');
    expect(getComputedStyle(label.parentElement!).fontSize).toBe('13px');
    expect(getComputedStyle(screen.getByTestId('bar-11')).top).toBe('18px');
    const thu = within(screen.getByTestId('cell-5-2026-10-22'));
    expect(thu.getByTestId('bar-14')).toBeInTheDocument();
    expect(thu.getByTestId('callin-mark-14')).toBeInTheDocument();
  });

  it('next week is one click away', async () => {
    renderPage({ build: false });
    await screen.findByTestId('schedule-row-5');
    expect(screen.queryByTestId('cell-5-2026-10-27')).toBeNull();
    await userEvent.click(screen.getByRole('button', { name: 'Next week' }));
    expect(await screen.findByTestId('cell-5-2026-10-27')).toBeInTheDocument();
    expect(screen.getByTestId('schedule-week-label')).toHaveTextContent('Oct 26-Nov 1');
    expect(screen.queryByTestId('cell-5-2026-10-20')).toBeNull();
  });

  it('a phone gets the phone layout', async () => {
    setWide(false);
    renderPage({ build: false });
    expect(await screen.findByTestId('schedule-phone')).toBeInTheDocument();
    expect(screen.queryByTestId('schedule-grid')).toBeNull();
  });
});

describe('schedule helpers', () => {
  it('labels a week and splits my two weeks', () => {
    expect(weekLabel('2026-10-19')).toBe('Oct 19-25');
    expect(weekLabel('2026-10-26')).toBe('Oct 26-Nov 1');
    const weeks = groupByWeek('2026-10-19', [WEEK.shifts[0], { ...WEEK.shifts[0], id: 99, date: '2026-10-27' }]);
    expect(weeks.map((w) => w.shifts.length)).toEqual([1, 1]);
  });

  it('staff see the week read-only, with who is on right now', async () => {
    // Dash Updates #6: no call-ins, no counts, no edit buttons; a chip for each person's state now.
    const people = WEEK.people.map(({ call_ins: _c, ...p }) => p);
    api.getScheduleWeek.mockResolvedValue({
      data: { ...WEEK, people, call_ins: [], can_edit: false, now: { '5': 'late', '6': 'on_shift' } },
    });
    renderPage();
    const carrie = await screen.findByTestId('schedule-row-5');
    expect(within(carrie).getByTestId('now-late')).toHaveAttribute('aria-label', 'Late');
    expect(within(screen.getByTestId('schedule-row-6')).getByTestId('now-on_shift')).toHaveAttribute('aria-label', 'On shift');
    expect(screen.queryByText('Copy last week')).not.toBeInTheDocument();
    expect(screen.queryByText('Clear week')).not.toBeInTheDocument();
    expect(screen.queryByText('Call-ins')).not.toBeInTheDocument();
    expect(screen.queryByTestId('callin-cell')).toBeNull();
    await userEvent.click(carrie.querySelectorAll('td')[2]);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

});

const ASK: ScheduleRequest = {
  id: 31, employee: 6, employee_name: 'Dave T', kind: 'off', date: '2026-10-23', end_date: '2026-10-24', start_time: null,
  end_time: null, note: 'Wedding', status: 'pending', reply: '', decided_by_name: '', decided_at: null, created_at: '2026-10-19T10:00:00Z', change: null,
};

describe('schedule requests (Dash Updates #60, #61)', () => {
  beforeEach(() => {
    localStorage.clear();
    Object.values(api).forEach((fn) => fn.mockReset());
    api.getScheduleRequests.mockResolvedValue({ data: [] });
    setWide(true);
    // Only the clock is faked: "today" is Tue Oct 20, 2026.
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2026, 9, 20, 10, 0));
  });
  afterEach(() => vi.useRealTimers());

  it('a manager sees a waiting request on the week and approves it', async () => {
    api.getScheduleWeek.mockResolvedValue({ data: { ...WEEK, requests: [ASK] } });
    api.getScheduleRequests.mockResolvedValue({ data: [ASK] });
    api.decideScheduleRequest.mockResolvedValue({ data: { ...ASK, status: 'approved' } });
    renderPage();
    // Both days off carry the dashed mark; nothing else in the cell changes.
    expect(await within(await screen.findByTestId('cell-6-2026-10-23')).findByTestId('request-mark')).toBeInTheDocument();
    expect(within(screen.getByTestId('cell-6-2026-10-24')).getByTestId('request-mark')).toBeInTheDocument();
    expect(within(screen.getByTestId('cell-6-2026-10-22')).queryByTestId('request-mark')).toBeNull();
    const button = await screen.findByRole('button', { name: 'Requests (1)' });
    await userEvent.click(button);
    const row = await screen.findByTestId('request-31');
    expect(row).toHaveTextContent('Dave T');
    expect(row).toHaveTextContent('Day off Oct 23-Oct 24');
    expect(row).toHaveTextContent('Wedding');
    await userEvent.type(within(row).getByLabelText('Reply (optional)'), 'Congrats');
    await userEvent.click(within(row).getByRole('button', { name: 'Approve' }));
    await waitFor(() => expect(api.decideScheduleRequest).toHaveBeenCalledWith(31, true, 'Congrats'));
  });

  it('a manager answers a request from the day it is on', async () => {
    api.getScheduleWeek.mockResolvedValue({ data: { ...WEEK, requests: [ASK] } });
    api.decideScheduleRequest.mockResolvedValue({ data: { ...ASK, status: 'declined' } });
    renderPage();
    await userEvent.click(await screen.findByTestId('cell-6-2026-10-23'));
    const box = await screen.findByTestId('dialog-requests');
    await userEvent.click(within(box).getByRole('button', { name: 'Decline' }));
    await waitFor(() => expect(api.decideScheduleRequest).toHaveBeenCalledWith(31, false, ''));
  });

  it('staff ask for new times on a day of their own, today or later', async () => {
    const people = WEEK.people.map(({ call_ins: _c, ...p }) => p);
    api.getScheduleWeek.mockResolvedValue({ data: { ...WEEK, people, call_ins: [], can_edit: false, requests: [] } });
    api.askScheduleChange.mockResolvedValue({ data: {} });
    renderPage();
    // Yesterday, and someone else's day, do nothing.
    await userEvent.click(await screen.findByTestId('cell-5-2026-10-19'));
    await userEvent.click(screen.getByTestId('cell-6-2026-10-23'));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    // Thursday: her 9-3 shift fills the times.
    await userEvent.click(screen.getByTestId('cell-5-2026-10-22'));
    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveTextContent('Ask for a change');
    await userEvent.click(within(dialog).getByRole('button', { name: 'New times' }));
    expect(within(dialog).getByLabelText('Start')).toHaveValue('09:00');
    fireEvent.change(within(dialog).getByLabelText('End'), { target: { value: '13:00' } });
    await userEvent.type(within(dialog).getByLabelText('Note for your manager'), 'Class at 2');
    await userEvent.click(within(dialog).getByRole('button', { name: 'Send' }));
    await waitFor(() => expect(api.askScheduleChange).toHaveBeenCalledWith({
      kind: 'times', date: '2026-10-22', start_time: '09:00', end_time: '13:00', note: 'Class at 2',
    }));
  });

  it('staff see their own requests with the answer, and withdraw one that waits', async () => {
    const people = WEEK.people.map(({ call_ins: _c, ...p }) => p);
    api.getScheduleWeek.mockResolvedValue({ data: { ...WEEK, people, call_ins: [], can_edit: false } });
    api.getScheduleRequests.mockResolvedValue({ data: [
      { ...ASK, id: 40, employee: 5, employee_name: 'Carrie T', status: 'declined', reply: 'Short that day', decided_by_name: 'Bill R', decided_at: '2026-10-19T12:00:00Z' },
      { ...ASK, id: 41, employee: 5, employee_name: 'Carrie T', created_at: '2026-10-20T09:00:00Z' },
    ] });
    api.withdrawScheduleRequest.mockResolvedValue({ data: {} });
    renderPage();
    await userEvent.click(await screen.findByRole('button', { name: 'My requests' }));
    const answered = await screen.findByTestId('request-40');
    expect(answered).toHaveTextContent('Declined');
    expect(answered).toHaveTextContent('Bill R');
    expect(answered).toHaveTextContent('Short that day');
    expect(within(answered).queryByRole('button', { name: 'Withdraw' })).toBeNull();
    await userEvent.click(within(screen.getByTestId('request-41')).getByRole('button', { name: 'Withdraw' }));
    await waitFor(() => expect(api.withdrawScheduleRequest).toHaveBeenCalledWith(41));
  });
});

// Bill's 11-17 case (#181): approved new times that left the shift as it was, the hours off in the note.
const SAME: ScheduleRequest = {
  ...ASK, id: 50, kind: 'times', date: '2026-10-22', end_date: '2026-10-22', start_time: '09:00', end_time: '17:00',
  note: 'Doctor 10:30-12:30', status: 'approved', reply: 'OK', decided_by_name: 'Bill R', decided_at: '2026-10-19T14:00:00Z',
  change: { before: [{ date: '2026-10-22', start: '09:00', end: '17:00' }], after: [{ date: '2026-10-22', start: '09:00', end: '17:00' }] },
};

describe('request timelines on the schedule (Dash Update #181)', () => {
  beforeEach(() => {
    localStorage.clear();
    Object.values(api).forEach((fn) => fn.mockReset());
    api.getScheduleRequests.mockResolvedValue({ data: [] });
    setWide(true);
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2026, 9, 20, 10, 0));
  });
  afterEach(() => vi.useRealTimers());

  it('an answered request leaves a dot on its day, and the day shows its timeline', async () => {
    api.getScheduleWeek.mockResolvedValue({ data: { ...WEEK, requests: [SAME] } });
    renderPage();
    const cell = await screen.findByTestId('cell-6-2026-10-22');
    expect(await within(cell).findByTestId('answered-mark')).toBeInTheDocument();
    expect(within(cell).queryByTestId('request-mark')).toBeNull();
    await userEvent.click(cell);
    const card = within(await screen.findByTestId('dialog-answered')).getByTestId('timeline-50');
    expect(card).toHaveTextContent('Asked');
    expect(card).toHaveTextContent('Doctor 10:30-12:30');
    expect(card).toHaveTextContent('Approved');
    expect(card).toHaveTextContent('Bill R');
    expect(card).toHaveTextContent('9-5 (no change)');
  });

  it('staff open their own answered request from its dot; an old one says the change was not recorded', async () => {
    const people = WEEK.people.map(({ call_ins: _c, ...p }) => p);
    const mine = { ...SAME, employee: 5, employee_name: 'Carrie T', date: '2026-10-23', end_date: '2026-10-23', change: null };
    api.getScheduleWeek.mockResolvedValue({ data: { ...WEEK, people, call_ins: [], can_edit: false, requests: [mine] } });
    renderPage();
    const cell = await screen.findByTestId('cell-5-2026-10-23');
    await userEvent.click(await within(cell).findByTestId('answered-mark'));
    const card = await screen.findByTestId('timeline-50');
    expect(card).toHaveTextContent('Not recorded');
    // The dot opens the timeline, not the ask dialog.
    expect(screen.queryByText('Ask for a change')).toBeNull();
  });
});
