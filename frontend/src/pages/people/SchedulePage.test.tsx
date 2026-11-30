import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SnackbarProvider } from 'notistack';
import { addDays, format, parseISO } from 'date-fns';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ScheduleRequest, ScheduleWeek } from '../../api/schedule.api';
import { groupByWeek } from '../../components/hr/MyWeek';
import SchedulePage, { STORE_MIN_W, storeFit, weekLabel } from './SchedulePage';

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

/** An empty week at `start`. */
function emptyWeek(start: string, from: ScheduleWeek): ScheduleWeek {
  const days = [0, 1, 2, 3, 4, 5, 6].map((n) => format(addDays(parseISO(start), n), 'yyyy-MM-dd'));
  return {
    ...from, start, end: days[6], days, shifts: [], actual: [], call_ins: [], requests: [], now: {},
    store_hours: days.map((date, i) => ({ date, open: i < 6, start: '09:00', end: '18:00' })),
    people: from.people.map((p) => ({ ...p, hours: 0, actual_hours: null })),
  };
}

/** The API: each week given at its own start, every other week empty. */
function serve(...weeks: ScheduleWeek[]) {
  api.getScheduleWeek.mockImplementation((start: string) => Promise.resolve({
    data: weeks.find((w) => w.start === start) ?? emptyWeek(start, weeks[0]),
  }));
}

/** What staff get: no call-ins, no counts, and can_edit false. */
const staffWeek = (over: Partial<ScheduleWeek> = {}): ScheduleWeek => ({
  ...WEEK, people: WEEK.people.map(({ call_ins: _c, ...p }) => p), call_ins: [], can_edit: false, ...over,
});

function setToday(when: Date) {
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(when);
}

/** One page for everyone (#239): WEEK is a manager's (can_edit), staffWeek() everyone else's. */
function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <SnackbarProvider>
        <SchedulePage />
      </SnackbarProvider>
    </QueryClientProvider>,
  );
}

describe('SchedulePage', () => {
  beforeEach(() => {
    localStorage.clear();
    Object.values(api).forEach((fn) => fn.mockReset());
    serve(WEEK);
    // Sunday evening of WEEK: the whole week is due.
    setToday(new Date(2026, 9, 25, 20, 0));
    api.createScheduledShift.mockResolvedValue({ data: {} });
    api.copyScheduleWeek.mockResolvedValue({ data: { made: 4 } });
    api.getScheduleRequests.mockResolvedValue({ data: [] });
    setWide(true);
  });
  afterEach(() => vi.useRealTimers());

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
    // The click that ends the drag, landing on the bar, is not a tap: the day stays shut.
    fireEvent.click(screen.getByTestId('bar-11'));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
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
    await user.click(screen.getByRole('button', { name: 'Copy last week' }));
    await waitFor(() => expect(api.copyScheduleWeek).toHaveBeenCalledWith('2026-10-12', '2026-10-19'));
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
  it('whoever may edit gets the builder; the top bar names the page and there is no info button (#239)', async () => {
    renderPage();
    await screen.findByTestId('schedule-row-6');
    expect(screen.queryByRole('heading')).toBeNull();
    expect(screen.queryByTestId('InfoOutlinedIcon')).toBeNull();
    expect(screen.getByRole('button', { name: 'Copy last week' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Fill from usual shifts' })).toBeInTheDocument();
    expect(screen.getByTestId('requests-button')).toHaveTextContent('Requests');
    expect(screen.getByTestId('handle-end-12')).toBeInTheDocument();
  });

  it('everyone else reads the same page: nothing on it changes the week (#239)', async () => {
    serve(staffWeek());
    renderPage();
    const carrie = await screen.findByTestId('schedule-row-5');
    expect(within(carrie).getByTestId('bar-label-11')).toHaveTextContent('9-3');
    for (const name of ['Copy last week', 'Fill from usual shifts', 'Clear week']) expect(screen.queryByText(name)).toBeNull();
    expect(screen.queryByTestId(/^handle-/)).toBeNull();
    expect(screen.queryByTestId('requests-button')).toBeNull();
    // Someone else's shift, an empty day, and the reader's own day: a tap does nothing.
    for (const id of ['bar-12', 'cell-6-2026-10-19', 'cell-5-2026-10-25']) await userEvent.click(screen.getByTestId(id));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(api.getScheduleRequests).not.toHaveBeenCalled();
  });
});

describe('the desk (Bill, Dash Update #239, 2026-11-30)', () => {
  const NEXT: ScheduleWeek = {
    ...emptyWeek('2026-10-26', WEEK),
    shifts: [{ ...WEEK.shifts[0], id: 41, date: '2026-10-27', start_time: '10:00', end_time: '16:00', text: '10am-4pm' }],
  };
  const LAST: ScheduleWeek = {
    ...emptyWeek('2026-10-12', WEEK),
    shifts: [{ ...WEEK.shifts[0], id: 42, date: '2026-10-17', start_time: '05:30', end_time: '12:00', text: '5:30am-12pm' }],
  };
  /** Twelve weeks of days left of this Monday. */
  const MONDAY = 84;
  function setScrollerWidth(width: number) {
    vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(width);
    vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
  }
  const slide = (day: number, dayW = 112) => {
    const el = screen.getByTestId('schedule-scroll');
    el.scrollLeft = day * dayW;
    fireEvent.scroll(el);
  };
  beforeEach(() => {
    localStorage.clear();
    Object.values(api).forEach((fn) => fn.mockReset());
    serve(WEEK, NEXT, LAST);
    api.getScheduleRequests.mockResolvedValue({ data: [] });
    setWide(true);
    setToday(new Date(2026, 9, 20, 10, 0)); // a Tuesday
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    setWide(true);
  });

  // The scroller's own width, measured in a real window: 1366 px wide is 1081, 1536 is 1266, 1920 is 1650.
  it.each([['1366', 1081], ['1536', 1266], ['1920', 1650]] as const)('opens on Monday to Sunday, seven whole days across a %s px window', async (_window, width) => {
    setScrollerWidth(width);
    renderPage();
    await screen.findByTestId('schedule-row-5');
    const { dayW, nameW } = storeFit(width);
    expect(nameW + 138 + dayW * 7).toBe(width); // names, hours, seven days: the whole width, nothing cut
    for (const id of ['schedule-head', 'schedule-grid']) {
      within(screen.getByTestId(id)).getAllByTestId('day-col').forEach((col) => expect(col.style.width).toBe(`${dayW}px`));
    }
    expect(screen.getByTestId('schedule-scroll').scrollLeft).toBe(MONDAY * dayW);
    expect(screen.getByTestId('schedule-week-label')).toHaveTextContent('Oct 19-25');
    expect(screen.getByTestId('hours-5')).toBeInTheDocument();
  });

  it('a window too narrow for seven readable days keeps them readable', () => {
    expect(storeFit(STORE_MIN_W).dayW).toBe(84);
    expect(storeFit(STORE_MIN_W - 200)).toEqual({ dayW: 84, nameW: 156 });
  });

  it('slides forward and backward; the label and hours follow the first day in view', async () => {
    setScrollerWidth(1081);
    renderPage();
    await screen.findByTestId('schedule-row-5');
    expect(screen.getByTestId('so-far-5')).toHaveTextContent('6.3');
    slide(MONDAY + 7);
    expect(await screen.findByText('Oct 26-Nov 1')).toBeInTheDocument();
    expect(await screen.findByTestId('bar-label-41')).toHaveTextContent('10-4');
    await waitFor(() => expect(screen.getByTestId('hours-5')).toHaveTextContent(/6$/)); // next week: 6 planned
    slide(MONDAY - 7);
    expect(await screen.findByText('Oct 12-18')).toBeInTheDocument();
    expect(await screen.findByTestId('bar-label-42')).toHaveTextContent('5:30-12');
  });

  it('has no end either way: near an edge it makes room, and the days in view stay put', async () => {
    setScrollerWidth(1081);
    renderPage();
    await screen.findByTestId('schedule-row-5');
    const el = screen.getByTestId('schedule-scroll');
    const head = () => screen.getByTestId('schedule-week-label').textContent;
    // The scroll is over (the browser says so when the wheel or the scrollbar lets go).
    const letGo = () => act(() => { el.dispatchEvent(new Event('scrollend')); });
    slide(3); // twelve weeks back, the Thursday
    await waitFor(() => expect(head()).toBe('Jul 27-Aug 2'));
    letGo();
    expect(el.scrollLeft).toBe((MONDAY + 3) * 112);
    expect(head()).toBe('Jul 27-Aug 2');
    expect(api.getScheduleWeek).toHaveBeenCalledWith('2026-07-20'); // the week before is there already
    slide(168); // and as far forward as there is, twice
    await waitFor(() => expect(head()).toBe('Oct 19-25'));
    letGo();
    expect(el.scrollLeft).toBe(MONDAY * 112);
    slide(168);
    await waitFor(() => expect(head()).toBe('Jan 11-17'));
    letGo();
    expect(el.scrollLeft).toBe(MONDAY * 112);
    expect(head()).toBe('Jan 11-17');
  });

  it('a notch of the wheel over the days is one day', async () => {
    setScrollerWidth(1081);
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({ left: 0, width: 1081 } as DOMRect);
    renderPage();
    await screen.findByTestId('schedule-row-5');
    const el = screen.getByTestId('schedule-scroll');
    fireEvent.wheel(el, { deltaY: 100, clientX: 600 });
    expect(el.scrollLeft).toBe((MONDAY + 1) * 112);
    // Over the names the page scrolls up and down as usual.
    expect(fireEvent.wheel(el, { deltaY: 100, clientX: 40 })).toBe(true);
    expect(el.scrollLeft).toBe((MONDAY + 1) * 112);
  });

  it('the day arrows step one day, Today puts today first and This week puts Monday first', async () => {
    setScrollerWidth(1081);
    renderPage();
    await screen.findByTestId('schedule-row-5');
    const el = screen.getByTestId('schedule-scroll');
    expect(screen.getByRole('button', { name: 'This week' })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'Today' }));
    expect(el.scrollLeft).toBe((MONDAY + 1) * 112);
    fireEvent.scroll(el);
    await waitFor(() => expect(screen.getByRole('button', { name: 'Today' })).toBeDisabled());
    await userEvent.click(screen.getByRole('button', { name: 'Later day' }));
    expect(el.scrollLeft).toBe((MONDAY + 2) * 112);
    fireEvent.scroll(el);
    await userEvent.click(screen.getByRole('button', { name: 'This week' }));
    expect(el.scrollLeft).toBe(MONDAY * 112);
    fireEvent.scroll(el);
    await userEvent.click(screen.getByRole('button', { name: 'Next week' }));
    expect(el.scrollLeft).toBe((MONDAY + 7) * 112);
  });

  it('each week keeps its own timeline, so a bar never moves when another week loads', async () => {
    setScrollerWidth(1081);
    renderPage();
    const bar = await screen.findByTestId('bar-11');
    const left = getComputedStyle(bar).left;
    await screen.findByTestId('bar-42'); // last week starts at 5:30
    expect(getComputedStyle(screen.getByTestId('bar-11')).left).toBe(left);
    expect(left).toBe('10%'); // 9 on an 8 to 6 week
  });

  it('puts the times on their own line at one size, and a called-in shift keeps its bar', async () => {
    renderPage();
    await screen.findByTestId('schedule-row-5');
    const label = screen.getByTestId('bar-label-11');
    expect(label).toHaveTextContent('9-3');
    expect(getComputedStyle(label.parentElement!).fontSize).toBe('13px');
    expect(getComputedStyle(screen.getByTestId('bar-11')).top).toBe('18px');
    const thu = within(screen.getByTestId('cell-5-2026-10-22'));
    expect(thu.getByTestId('bar-14')).toBeInTheDocument();
    expect(thu.getByTestId('callin-mark-14')).toBeInTheDocument();
  });

  it('a phone gets the phone layout, editors and readers alike', async () => {
    setWide(false);
    const { unmount } = renderPage();
    expect(await screen.findByTestId('schedule-phone')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Week tools' })).toBeInTheDocument();
    expect(screen.queryByTestId('schedule-grid')).toBeNull();
    unmount();
    serve(staffWeek());
    renderPage();
    expect(await screen.findByTestId('schedule-phone')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Week tools' })).toBeNull();
    await userEvent.click(screen.getByRole('button', { name: 'Next week' }));
    expect(await screen.findByText('Oct 26-Nov 1')).toBeInTheDocument();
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

describe('schedule helpers', () => {
  beforeEach(() => {
    Object.values(api).forEach((fn) => fn.mockReset());
    setToday(new Date(2026, 9, 20, 10, 0));
  });
  afterEach(() => vi.useRealTimers());

  it('labels a week and splits my two weeks', () => {
    expect(weekLabel('2026-10-19')).toBe('Oct 19-25');
    expect(weekLabel('2026-10-26')).toBe('Oct 26-Nov 1');
    const weeks = groupByWeek('2026-10-19', [WEEK.shifts[0], { ...WEEK.shifts[0], id: 99, date: '2026-10-27' }]);
    expect(weeks.map((w) => w.shifts.length)).toEqual([1, 1]);
  });

  it('staff see the week read-only, with who is on right now', async () => {
    // Dash Updates #6: no call-ins, no counts, no edit buttons; a chip for each person's state now.
    serve(staffWeek({ now: { '5': 'late', '6': 'on_shift' } }));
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
    serve({ ...WEEK, requests: [ASK] });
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
    serve({ ...WEEK, requests: [ASK] });
    api.decideScheduleRequest.mockResolvedValue({ data: { ...ASK, status: 'declined' } });
    renderPage();
    await userEvent.click(await screen.findByTestId('cell-6-2026-10-23'));
    const box = await screen.findByTestId('dialog-requests');
    await userEvent.click(within(box).getByRole('button', { name: 'Decline' }));
    await waitFor(() => expect(api.decideScheduleRequest).toHaveBeenCalledWith(31, false, ''));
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
    serve({ ...WEEK, requests: [SAME] });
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
    const mine = { ...SAME, employee: 5, employee_name: 'Carrie T', date: '2026-10-23', end_date: '2026-10-23', change: null };
    serve(staffWeek({ requests: [mine] }));
    renderPage();
    const cell = await screen.findByTestId('cell-5-2026-10-23');
    await userEvent.click(await within(cell).findByTestId('answered-mark'));
    const card = await screen.findByTestId('timeline-50');
    expect(card).toHaveTextContent('Not recorded');
    // The dot opens the timeline, not the ask dialog.
    expect(screen.queryByText('Ask for a change')).toBeNull();
  });
});
