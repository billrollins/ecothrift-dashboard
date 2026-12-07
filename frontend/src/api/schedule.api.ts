/** The week schedule and call-ins (owner 2026-10-21). */
import api from './client';

export interface ScheduledShift {
  id: number;
  employee: number;
  employee_name: string;
  date: string;
  start_time: string;
  end_time: string;
  /** "9am-3pm" */
  text: string;
  hours: number;
  department: number | null;
  department_name: string;
  /** Not Retail: the times are the plan; leave early or stay late as the day needs. */
  flexible: boolean;
  note: string;
}

export interface CallInCounts {
  d30: number;
  d90: number;
  no_show_90: number;
}

export interface CallIn {
  id: number;
  employee: number;
  employee_name: string;
  shift_date: string;
  scheduled_shift: number | null;
  shift_text: string;
  kind: 'called_in' | 'no_show';
  kind_label: string;
  called_at: string | null;
  reason: string;
  recorded_by: string;
  created_at: string;
}

/** One usual weekly shift (Admin → Shifts assignments); weekday 0 = Monday. */
export interface UsualShift {
  weekday: number;
  start_time: string;
  end_time: string;
  department: number | null;
  department_name: string;
  flexible: boolean;
}

/** Store hours for one day, from the store hours setting and its overrides. */
export interface StoreDay {
  date: string;
  open: boolean;
  start: string;
  end: string;
}

/** One clock-in to clock-out (local 'HH:MM'); `end` is null while still clocked in. */
export interface ActualSpan {
  employee: number;
  date: string;
  start: string;
  end: string | null;
  open: boolean;
}

/** Someone asks a manager for days off or new times (Dash Updates #60 and #61). */
export interface ScheduleRequest {
  id: number;
  employee: number;
  employee_name: string;
  kind: 'off' | 'times';
  date: string;
  /** Last day off; the same as `date` for new times. */
  end_date: string;
  start_time: string | null;
  end_time: string | null;
  note: string;
  status: 'pending' | 'approved' | 'declined' | 'withdrawn';
  reply: string;
  decided_by_name: string;
  decided_at: string | null;
  created_at: string;
  /** What approving did to the schedule (#181). Null on requests answered before it was kept. */
  change: ScheduleRequestChange | null;
}

/** One shift as it was or became: date, 'HH:MM' start and end. */
export interface ChangedShift {
  date: string;
  start: string;
  end: string;
}

export interface ScheduleRequestChange {
  before: ChangedShift[];
  after: ChangedShift[];
}

export interface ScheduleRequestInput {
  kind: ScheduleRequest['kind'];
  date: string;
  end_date?: string;
  start_time?: string;
  end_time?: string;
  note: string;
}

export type NowState = 'on_shift' | 'on_break' | 'late' | 'off';

export interface ScheduleWeek {
  start: string;
  end: string;
  days: string[];
  store_hours: StoreDay[];
  people: Array<{
    id: number;
    name: string;
    department: number | null;
    department_name: string;
    /** Home department keeps fixed shifts (Retail). */
    fixed: boolean;
    usual: UsualShift[];
    hours: number;
    /** Clocked hours this week: everyone's for managers, only their own for staff (else null). */
    actual_hours?: number | null;
    /** Managers only (Dash Updates #6): staff get the week without call-ins. */
    call_ins?: CallInCounts;
  }>;
  shifts: ScheduledShift[];
  call_ins: CallIn[];
  /** Clock-ins this week: everyone's for managers, only the reader's own for staff. */
  actual: ActualSpan[];
  /** Requests touching this week: everyone's for managers, only the reader's own for staff. */
  requests?: ScheduleRequest[];
  fixed_departments: string[];
  /** Manager or Admin: may change the week. */
  can_edit: boolean;
  /** Each person's state right now (only when the week holds today), by person id. */
  now: Record<string, NowState>;
}

export interface ShiftInput {
  employee: number;
  date: string;
  department: number | null;
  start_time: string;
  end_time: string;
  note: string;
}

export const getScheduleWeek = (start: string) => api.get<ScheduleWeek>('/hr/schedule/week/', { params: { start } });
export const createScheduledShift = (data: ShiftInput) => api.post<ScheduledShift>('/hr/schedule/shifts/', data);
export const updateScheduledShift = (id: number, data: Partial<ShiftInput>) =>
  api.patch<ScheduledShift>(`/hr/schedule/shifts/${id}/`, data);
export const deleteScheduledShift = (id: number) => api.delete(`/hr/schedule/shifts/${id}/`);
export const copyScheduleWeek = (from: string, to: string) =>
  api.post<{ made: number }>('/hr/schedule/copy-week/', { from, to });
export const fillScheduleFromUsual = (start: string) =>
  api.post<{ made: number }>('/hr/schedule/fill-usual/', { start });
/** Empty the week's schedule (Dash Updates #74); the page asks the manager to type to confirm first. */
export const clearScheduleWeek = (start: string) =>
  api.post<{ cleared: number }>('/hr/schedule/clear-week/', { start });
export const getMyWeek = () =>
  api.get<{ start: string; end: string; shifts: ScheduledShift[] }>('/hr/schedule/my-week/');

/** Home > Calendar: a store event (closed day, holiday hours, a sale or event) over one or more days. */
export interface CalendarEvent {
  id: string;
  kind: 'closed' | 'hours' | 'sale' | 'event';
  title: string;
  start: string;
  end: string;
  text: string;
  note: string;
}
/** Home > Calendar: a meeting I am in (about me, run by me, or invited). */
export interface CalendarMeeting {
  id: number;
  date: string;
  kind: 'standard' | 'perf' | 'pip';
  title: string;
  time: string | null;
  text: string;
  with: string;
  location: string;
  status: string;
  /** I may open its Meeting window; otherwise it opens My meetings. */
  can_open: boolean;
}
export interface MyCalendar {
  start: string;
  end: string;
  today: string;
  shifts: ScheduledShift[];
  events: CalendarEvent[];
  meetings: CalendarMeeting[];
}
export const getMyCalendar = (start?: string) =>
  api.get<MyCalendar>('/hr/schedule/my-calendar/', { params: start ? { start } : {} });

export const recordCallIn = (data: {
  employee: number;
  shift_date: string;
  scheduled_shift?: number | null;
  kind: CallIn['kind'];
  reason: string;
}) => api.post<CallIn>('/hr/call-ins/', data);
export const deleteCallIn = (id: number) => api.delete(`/hr/call-ins/${id}/`);

export const getScheduleRequests = (status?: ScheduleRequest['status']) =>
  api.get<ScheduleRequest[]>('/hr/schedule/requests/', { params: status ? { status } : {} });
export const askScheduleChange = (data: ScheduleRequestInput) => api.post<ScheduleRequest>('/hr/schedule/requests/', data);
export const withdrawScheduleRequest = (id: number) => api.delete(`/hr/schedule/requests/${id}/`);
export const decideScheduleRequest = (id: number, approve: boolean, reply: string) =>
  api.post<ScheduleRequest>(`/hr/schedule/requests/${id}/decide/`, { approve, reply });
