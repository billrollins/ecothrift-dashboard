/**
 * The Meeting window (#243, Bill 2026-12-02): Standard, Perf and PIP meetings, made, run and read in one modal (the
 * object modal's `type: 'meeting'`, or `NewMeetingDialog`), shaped like a calendar meeting: type, title, who, when,
 * where, a day calendar of everyone's shifts and meetings, then Prep (private), Meeting (the type's sections) and
 * Summary. Private: only the owner, the organizer and the people invited reach it; anyone else sees "Busy".
 */
import {
  Alert, Autocomplete, Box, Button, Checkbox, Chip, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle,
  Divider, FormControlLabel, IconButton, InputBase, Menu, MenuItem, Stack, Tab, Tabs, TextField, ToggleButton,
  ToggleButtonGroup, Tooltip, Typography, useMediaQuery, useTheme,
} from '@mui/material';
import AccessTimeRounded from '@mui/icons-material/AccessTimeRounded';
import ChevronLeft from '@mui/icons-material/ChevronLeft';
import ChevronRight from '@mui/icons-material/ChevronRight';
import CloseRounded from '@mui/icons-material/CloseRounded';
import KeyboardDoubleArrowLeftRounded from '@mui/icons-material/KeyboardDoubleArrowLeftRounded';
import KeyboardDoubleArrowRightRounded from '@mui/icons-material/KeyboardDoubleArrowRightRounded';
import EventRepeatOutlined from '@mui/icons-material/EventRepeatOutlined';
import GroupAddOutlined from '@mui/icons-material/GroupAddOutlined';
import LockOutlined from '@mui/icons-material/LockOutlined';
import MoreVertRounded from '@mui/icons-material/MoreVertRounded';
import OpenInNewRounded from '@mui/icons-material/OpenInNewRounded';
import PersonOutline from '@mui/icons-material/PersonOutline';
import PlaceOutlined from '@mui/icons-material/PlaceOutlined';
import PrintOutlined from '@mui/icons-material/PrintOutlined';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import {
  bookFollowUp,
  createMeeting,
  finishMeeting,
  getAvailability,
  getCheckin,
  getCheckinPrint,
  getNextFree,
  getOnboardingPeople,
  saveCheckin,
  sendMeeting,
  signCheckin,
  skipCheckin,
  type CheckInAnswers,
  type CheckInDetail,
  type CheckInPay,
  type MeetingKind,
  type StaffEntry,
} from '../../api/hiring.api';
import { PayLevelField } from '../hr/PayLevelField';
import { useAuth } from '../../hooks/useAuth';
import { usePayLevels } from '../../hooks/usePayLevels';
import { levelLabel } from '../../utils/payLevels';
import { ccTokens } from '../../theme';
import { CheckInReadout, openCheckinPdf } from '../../pages/people/checkinUi';
import { errorText, shortDate } from '../../pages/people/peopleUi';
import { SignaturePad } from '../../pages/people/SignaturePad';
import { useObjectModal } from '../objects/ObjectModal';
import { RecordPanel } from './RecordPanel';
import { StaffLink } from '../staff/StaffLink';

const EMPTY: CheckInAnswers = { questions: {}, areas: {} };
const EMPTY_PAY: CheckInPay = { decision: '', current: '', new_rate: '', effective: '', note: '' };

/** The pay decision on a pay-review check-in (the 90-day one): a raise from a date, or no change yet. */
function PayReview({ pay, current, onChange, error }: {
  pay: CheckInPay;
  current: string;
  onChange: (next: CheckInPay) => void;
  error?: string;
}) {
  const set = (part: Partial<CheckInPay>) => onChange({ ...pay, ...part });
  return (
    <Box sx={{ p: 2, borderRadius: ccTokens.r, border: `1px solid ${error ? '#e2b4ae' : '#c4dcbd'}`, bgcolor: ccTokens.goodTint }}>
      <Typography sx={{ fontWeight: 700 }}>Pay review</Typography>
      <Typography variant="body2" sx={{ color: ccTokens.ink2, mb: 1.25 }}>
        Today: {current ? `$${current} an hour` : 'no rate in Dash'}. Decide it together before signing.
      </Typography>
      <Box sx={{ display: 'flex', gap: 0.75, flexWrap: 'wrap', mb: 1.5 }}>
        <Chip label="Give a raise" color={pay.decision === 'raise' ? 'primary' : 'default'}
          variant={pay.decision === 'raise' ? 'filled' : 'outlined'} onClick={() => set({ decision: 'raise' })} />
        <Chip label="No change yet" color={pay.decision === 'no_change' ? 'primary' : 'default'}
          variant={pay.decision === 'no_change' ? 'filled' : 'outlined'} onClick={() => set({ decision: 'no_change' })} />
      </Box>
      {pay.decision === 'raise' && (
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 1.5 }}>
          <TextField size="small" label="New rate ($ an hour)" value={pay.new_rate} inputMode="decimal"
            onChange={(e) => set({ new_rate: e.target.value })} sx={{ bgcolor: '#fff' }} />
          <TextField size="small" type="date" label="Starts" value={pay.effective} InputLabelProps={{ shrink: true }}
            onChange={(e) => set({ effective: e.target.value })} sx={{ bgcolor: '#fff' }} />
        </Stack>
      )}
      {pay.decision && (
        <TextField
          size="small"
          label={pay.decision === 'raise' ? 'What the raise is for' : 'What would earn a raise'}
          value={pay.note}
          onChange={(e) => set({ note: e.target.value })}
          multiline
          minRows={2}
          fullWidth
          sx={{ bgcolor: '#fff' }}
        />
      )}
      {pay.decision === 'raise' && (
        <Typography variant="caption" sx={{ display: 'block', mt: 1, color: ccTokens.ink2 }}>
          Signing updates the rate in Dash. Change it in QuickBooks too, which runs payroll.
        </Typography>
      )}
      {error && <Alert severity="error" sx={{ mt: 1.5 }}>{error}</Alert>}
    </Box>
  );
}

// ── Time helpers ─────────────────────────────────────────────────────────────────────────────────────────────────
const toMin = (hhmm: string) => {
  const [h, m] = hhmm.split(':').map(Number);
  return h * 60 + m;
};
const toHHMM = (min: number) => `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;
const clock = (min: number) => {
  const h = Math.floor(min / 60) % 24;
  const m = min % 60;
  return `${h % 12 || 12}${m ? `:${String(m).padStart(2, '0')}` : ''} ${h < 12 ? 'AM' : 'PM'}`;
};
const span = (start: string | null, minutes: number) => (start ? `${clock(toMin(start))} – ${clock(toMin(start) + minutes)}` : 'No time set');
const shiftDay = (iso: string, by: number) => {
  const d = new Date(`${iso}T12:00`);
  d.setDate(d.getDate() + by);
  return d.toISOString().slice(0, 10);
};
const todayIso = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
/** "Today", "Tomorrow", "In 3 days", "In 1 week", "In 2 weeks", "In 1 month" (so a date is never set far by mistake). */
const fromNow = (iso: string) => {
  const days = Math.round((new Date(`${iso}T12:00`).getTime() - new Date(`${todayIso()}T12:00`).getTime()) / 86_400_000);
  if (days < 0) return days === -1 ? 'Yesterday' : `${-days} days ago`;
  if (days === 0) return 'Today';
  if (days === 1) return 'Tomorrow';
  if (days < 7) return `In ${days} days`;
  if (days < 28) return `In ${Math.round(days / 7)} week${Math.round(days / 7) > 1 ? 's' : ''}`;
  const months = Math.round(days / 30);
  return `In ${months} month${months > 1 ? 's' : ''}`;
};
const longDay = (iso: string) => new Date(`${iso}T12:00`).toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' });

const KIND_COLOR: Record<MeetingKind, 'default' | 'primary' | 'warning'> = { standard: 'default', perf: 'primary', pip: 'warning' };
const KINDS: { value: MeetingKind; label: string; title: string }[] = [
  { value: 'standard', label: 'Standard', title: 'Meeting' },
  { value: 'perf', label: 'Perf', title: 'Performance talk' },
  { value: 'pip', label: 'PIP', title: 'Performance improvement plan' },
];
const LENGTHS = [15, 30, 45, 60, 90, 120];
const PLACES = ['Office', 'Break room', 'Sales floor', 'Back room', 'Phone call', 'Video call'];
const lengthText = (m: number) => (m < 60 ? `${m} min` : `${m / 60} hr`.replace('.5 hr', '½ hr'));

/** The editable part of a meeting: what the window shows and saves. */
interface Draft {
  kind: MeetingKind;
  topic: string;
  user: number | null;
  invitees: number[];
  due_date: string;
  meet_time: string | null;
  minutes: number;
  location: string;
  follow_up_date: string | null;
}

/** The meeting as the window edits it. A meeting still to happen opens on max(its day, today) (Bill 2026-12-02): an
 * overdue one is planned from today, and that day is saved with the first change. */
function draftOf(c: CheckInDetail): Draft {
  const due = String(c.due_date).slice(0, 10);
  return {
    kind: c.kind, topic: c.topic, user: c.user.id, invitees: c.invitees.map((p) => p.id),
    due_date: c.status === 'scheduled' && due < todayIso() ? todayIso() : due,
    meet_time: c.meet_time, minutes: c.minutes, location: c.location, follow_up_date: c.follow_up_date ? String(c.follow_up_date).slice(0, 10) : null,
  };
}

// ── Day calendar: free and busy for everyone in the meeting ─────────────────────────────────────────────────────────
const DAY_START = 7 * 60;
const DAY_END = 21 * 60;
const PX_PER_MIN = 0.8; // 48 px an hour

function DayCalendar({ date, people, names, exclude, start, minutes, editable, onPick, onDay, onNextFree, finding }: {
  date: string;
  people: number[];
  names: Record<number, string>;
  exclude: number | null;
  start: string | null;
  minutes: number;
  editable: boolean;
  onPick: (hhmm: string) => void;
  onDay: (iso: string) => void;
  /** Move to the nearest time, before or after this one, when everyone is on the schedule and free. */
  onNextFree: (back: boolean) => void;
  finding: boolean;
}) {
  const ids = people.filter((p, i) => p && people.indexOf(p) === i);
  const days = useQuery({
    queryKey: ['hiring', 'availability', date, ids.join(','), exclude],
    queryFn: async () => (await getAvailability(date, ids, exclude)).data,
    enabled: ids.length > 0 && !!date,
  });
  const scroller = useRef<HTMLDivElement>(null);
  // Keep this meeting in view: on a new day, or when its time moves out of sight (never a jump on a click in view).
  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const top = ((start ? toMin(start) : 9 * 60) - DAY_START) * PX_PER_MIN;
    if (top < el.scrollTop || top + minutes * PX_PER_MIN > el.scrollTop + el.clientHeight) {
      el.scrollTop = Math.max(0, top - 60 * PX_PER_MIN);
    }
  }, [date, start]); // eslint-disable-line react-hooks/exhaustive-deps
  const [nowMin, setNowMin] = useState(() => new Date().getHours() * 60 + new Date().getMinutes());
  useEffect(() => {
    const t = setInterval(() => setNowMin(new Date().getHours() * 60 + new Date().getMinutes()), 60_000);
    return () => clearInterval(t);
  }, []);
  const isToday = date === todayIso();
  const height = (DAY_END - DAY_START) * PX_PER_MIN;
  const mine = start ? { top: (toMin(start) - DAY_START) * PX_PER_MIN, h: minutes * PX_PER_MIN } : null;
  const cols = days.data ?? ids.map((id) => ({ id, name: names[id] ?? '', shifts: [], meetings: [] }));
  const hours = Array.from({ length: (DAY_END - DAY_START) / 60 }, (_, i) => DAY_START + i * 60);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0, border: 1, borderColor: 'divider', borderRadius: 3, bgcolor: 'background.paper', overflow: 'hidden' }}>
      {/* ‹ Free  ‹  Wed, Dec 9  ›  Free ›: step a day, or jump to the free time before or after this one. */}
      <Stack direction="row" alignItems="center" spacing={0.25} sx={{ px: 0.75, py: 0.5, borderBottom: 1, borderColor: 'divider' }}>
        <Tooltip title="Free time before this one (everyone on the schedule)">
          <span>
            <Button size="small" disabled={!editable || finding || ids.length === 0 || (date <= todayIso() && !start)}
              onClick={() => onNextFree(true)} startIcon={<KeyboardDoubleArrowLeftRounded fontSize="small" />}
              sx={{ textTransform: 'none', fontWeight: 700, minWidth: 0, px: 1 }}>Free</Button>
          </span>
        </Tooltip>
        <IconButton size="small" aria-label="Day before" disabled={!editable || date <= todayIso()} onClick={() => onDay(shiftDay(date, -1))}><ChevronLeft fontSize="small" /></IconButton>
        <Typography noWrap sx={{ flex: 1, textAlign: 'center', fontWeight: 700, fontSize: 14 }}>{finding ? 'Looking…' : longDay(date)}</Typography>
        <IconButton size="small" aria-label="Day after" disabled={!editable} onClick={() => onDay(shiftDay(date, 1))}><ChevronRight fontSize="small" /></IconButton>
        <Tooltip title="Next free time (everyone on the schedule)">
          <span>
            <Button size="small" disabled={!editable || finding || ids.length === 0}
              onClick={() => onNextFree(false)} endIcon={<KeyboardDoubleArrowRightRounded fontSize="small" />}
              sx={{ textTransform: 'none', fontWeight: 700, minWidth: 0, px: 1 }}>Free</Button>
          </span>
        </Tooltip>
      </Stack>
      {/* Names: one column per person, the same widths as the grid below. */}
      <Box sx={{ display: 'flex', pl: '44px', borderBottom: 1, borderColor: 'divider' }}>
        {cols.map((p) => (
          <Typography key={p.id} noWrap title={p.name} sx={{ flex: 1, minWidth: 0, px: 0.5, py: 0.5, fontSize: 11.5, fontWeight: 700, textAlign: 'center' }}>
            {(p.name || '').split(' ')[0]}
          </Typography>
        ))}
      </Box>
      <Box ref={scroller} sx={{ flex: 1, minHeight: 0, overflowY: 'auto', position: 'relative' }}>
        <Box sx={{ position: 'relative', height, display: 'flex' }}>
          {/* Hour lines and labels; a fainter line on the half hour */}
          {hours.map((h) => (
            <Box key={`half${h}`} sx={{ position: 'absolute', left: 44, right: 0, top: (h + 30 - DAY_START) * PX_PER_MIN, borderTop: '1px dashed', borderColor: 'divider', opacity: 0.6, pointerEvents: 'none' }} />
          ))}
          {hours.map((h) => (
            <Box key={h} sx={{ position: 'absolute', left: 0, right: 0, top: (h - DAY_START) * PX_PER_MIN, borderTop: 1, borderColor: 'divider', pointerEvents: 'none' }}>
              <Typography sx={{ width: 40, fontSize: 10.5, color: 'text.secondary', textAlign: 'right', pr: 0.5, mt: '-1px' }}>{clock(h)}</Typography>
            </Box>
          ))}
          <Box sx={{ width: 44, flexShrink: 0 }} />
          {cols.map((p) => (
            <Box
              key={p.id}
              onClick={(e) => {
                if (!editable) return;
                const box = (e.currentTarget as HTMLElement).getBoundingClientRect();
                const min = DAY_START + Math.floor((e.clientY - box.top) / PX_PER_MIN / 15) * 15;
                onPick(toHHMM(Math.min(Math.max(min, DAY_START), DAY_END - 15)));
              }}
              sx={{ flex: 1, minWidth: 0, position: 'relative', borderLeft: 1, borderColor: 'divider', cursor: editable ? 'pointer' : 'default' }}
            >
              {p.shifts.map((s, i) => (
                <Box key={`s${i}`} title={`On shift ${clock(toMin(s.start))} – ${clock(toMin(s.end))} (${s.label})`}
                  sx={{ position: 'absolute', left: 2, right: 2, top: (toMin(s.start) - DAY_START) * PX_PER_MIN, height: (toMin(s.end) - toMin(s.start)) * PX_PER_MIN, bgcolor: 'info.light', opacity: 0.16, borderRadius: 1 }} />
              ))}
              {p.meetings.filter((m) => m.start).map((m, i) => {
                const top = (toMin(m.start!) - DAY_START) * PX_PER_MIN;
                const clash = mine && top < mine.top + mine.h && mine.top < top + m.minutes * PX_PER_MIN;
                return (
                  <Box key={`m${i}`} title={`${m.title} ${span(m.start, m.minutes)}`}
                    sx={{ position: 'absolute', left: 4, right: 4, top, height: Math.max(m.minutes * PX_PER_MIN, 14), bgcolor: 'grey.300', borderRadius: 1, px: 0.5, overflow: 'hidden', border: clash ? 2 : 0, borderColor: 'error.main' }}>
                    <Typography noWrap sx={{ fontSize: 10.5, fontWeight: 700 }}>{m.title}</Typography>
                  </Box>
                );
              })}
            </Box>
          ))}
          {/* Now, on today */}
          {isToday && nowMin >= DAY_START && nowMin <= DAY_END && (
            <Box sx={{ position: 'absolute', left: 40, right: 0, top: (nowMin - DAY_START) * PX_PER_MIN, borderTop: 2, borderColor: 'error.main', zIndex: 2, pointerEvents: 'none',
              '&::before': { content: '""', position: 'absolute', left: -4, top: -5, width: 8, height: 8, borderRadius: '50%', bgcolor: 'error.main' } }} />
          )}
          {/* This meeting, across everyone's column */}
          {mine && (
            <Box sx={{ position: 'absolute', left: 48, right: 4, top: mine.top, height: Math.max(mine.h, 14), bgcolor: 'primary.main', opacity: 0.85, borderRadius: 1, px: 1, pointerEvents: 'none' }}>
              <Typography noWrap sx={{ fontSize: 11, fontWeight: 700, color: 'primary.contrastText' }}>{span(start, minutes)}</Typography>
            </Box>
          )}
        </Box>
      </Box>
      <Stack direction="row" spacing={1.5} alignItems="center" sx={{ px: 1, py: 0.25, borderTop: 1, borderColor: 'divider' }}>
        <Legend color="info.light" label="On shift" />
        <Legend color="grey.300" label="Busy" />
        <Legend color="primary.main" label="This meeting" />
        <Box sx={{ flex: 1 }} />
        <Tooltip title="Open the Schedule in a new tab">
          <Button size="small" color="inherit" endIcon={<OpenInNewRounded sx={{ fontSize: '14px !important' }} />}
            onClick={() => window.open('/people/schedule', '_blank', 'noopener')}
            sx={{ textTransform: 'none', color: 'text.secondary', fontSize: 11.5, py: 0, minWidth: 0 }}>
            Schedule
          </Button>
        </Tooltip>
      </Stack>
    </Box>
  );
}

function Legend({ color, label }: { color: string; label: string }) {
  return (
    <Stack direction="row" spacing={0.5} alignItems="center">
      <Box sx={{ width: 10, height: 10, borderRadius: 0.5, bgcolor: color }} />
      <Typography sx={{ fontSize: 11, color: 'text.secondary' }}>{label}</Typography>
    </Stack>
  );
}

/** A section: its heading, then a soft panel to write in. */
function Labeled({ label, children, onRemove }: { label: ReactNode; children: ReactNode; onRemove?: () => void }) {
  return (
    <Box sx={{ '&:hover .remove-section, & .remove-section:focus-visible': { opacity: 1 } }}>
      <Stack direction="row" alignItems="center" spacing={0.5} sx={{ mb: 0.75, minHeight: 22 }}>
        <Typography sx={{ fontSize: 13, fontWeight: 700, color: 'text.secondary' }}>{label}</Typography>
        {/* Always there (no shift), shown on hover: remove this section from the meeting. */}
        {onRemove && (
          <Tooltip title="Remove this section">
            <IconButton className="remove-section" size="small" aria-label={`Remove ${typeof label === 'string' ? label : 'section'}`}
              onClick={onRemove} sx={{ p: 0.25, opacity: 0.35, transition: 'opacity 120ms', color: 'text.secondary' }}>
              <CloseRounded sx={{ fontSize: 15 }} />
            </IconButton>
          </Tooltip>
        )}
      </Stack>
      {children}
    </Box>
  );
}

/** Fields with no box: they show a soft background on hover and while typing (Outlook style). */
const BARE = {
  '& .MuiOutlinedInput-notchedOutline': { border: 'none' },
  '& .MuiOutlinedInput-root': { borderRadius: 1.5, transition: 'background-color 120ms' },
  '& .MuiOutlinedInput-root:hover, & .MuiOutlinedInput-root.Mui-focused': { bgcolor: 'grey.100' },
} as const;
const PANEL = {
  '& .MuiOutlinedInput-notchedOutline': { border: 'none' },
  '& .MuiOutlinedInput-root': { bgcolor: 'grey.50', borderRadius: 2, alignItems: 'flex-start' },
  '& .MuiOutlinedInput-root.Mui-focused': { bgcolor: 'grey.100' },
} as const;

/** One details row: an icon, then the field (Outlook's left column). */
function Row({ icon, children }: { icon: ReactNode; children: ReactNode }) {
  return (
    <Stack direction="row" spacing={1.5} alignItems="center" sx={{ minHeight: 50, borderBottom: 1, borderColor: 'divider' }}>
      <Box sx={{ width: 24, display: 'grid', placeItems: 'center', color: 'text.secondary', flexShrink: 0 }}>{icon}</Box>
      <Box sx={{ flex: 1, minWidth: 0 }}>{children}</Box>
    </Stack>
  );
}

async function openPrint(id: number, copy: 'staff' | 'full', onError: (msg: string) => void) {
  const popup = window.open('', '_blank');
  try {
    const { data } = await getCheckinPrint(id, copy);
    const url = URL.createObjectURL(data);
    if (popup) popup.location.href = url;
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  } catch (err) {
    popup?.close();
    onError(errorText(err, 'Could not open the printout.'));
  }
}

function errorsFrom(err: unknown): Record<string, string> {
  const body = (err as { response?: { data?: Record<string, string | string[]> } }).response?.data ?? {};
  return Object.fromEntries(Object.entries(body).map(([k, v]) => [k, Array.isArray(v) ? v[0] : String(v)]));
}

/** The right panel: the day (to plan it) or the private notes (to run it). */
type Side = 'day' | 'notes';
type ReviewTab = 'record' | 'talk' | 'pay' | 'wrap';

/** Each kind's sections, as the server makes them (`checkins.SECTIONS`), for a meeting not yet created. */
const NEW_SECTIONS: Record<MeetingKind, { key: string; label: string; type: 'long_text' }[]> = {
  pip: [
    { key: 'issue', label: 'The issue', type: 'long_text' },
    { key: 'happening', label: 'What is happening', type: 'long_text' },
    { key: 'expectations', label: 'What we expect', type: 'long_text' },
  ],
  perf: [
    { key: 'going_well', label: 'What is going well', type: 'long_text' },
    { key: 'focus', label: 'What to focus on', type: 'long_text' },
    { key: 'specifics', label: 'Anything specific', type: 'long_text' },
  ],
  standard: [
    { key: 'agenda', label: 'Agenda', type: 'long_text' },
    { key: 'notes', label: 'Notes', type: 'long_text' },
  ],
};

/**
 * The Meeting window (#243, Bill 2026-12-02: "more like you would think for Outlook"). One window to make, run and
 * read a meeting: the type (Standard, Perf, PIP), a title, who, when, where, a day calendar of everyone's shifts and
 * meetings (click a free time to move it), then the content: Prep (private), Meeting (the type's sections) and
 * Summary. It saves as you go. `id` null makes a new one (Create opens it).
 */
export function MeetingWindow({ id, onCreated, onClose, mode = 'meeting' }: {
  id: number | null;
  onCreated?: (id: number) => void;
  onClose?: () => void;
  /** meeting: the invite (who, when, where, the day, private notes). review: a Perf or PIP's own window. */
  mode?: 'meeting' | 'review';
}) {
  const objects = useObjectModal();
  const queryClient = useQueryClient();
  const { enqueueSnackbar, closeSnackbar } = useSnackbar();
  const { user: me } = useAuth();
  const payLevels = usePayLevels();
  const theme = useTheme();
  const phone = useMediaQuery(theme.breakpoints.down('md'));
  const detail = useQuery({ queryKey: ['hiring', 'checkin', id], queryFn: async () => (await getCheckin(id!)).data, enabled: id != null });
  const staff = useQuery({ queryKey: ['hiring', 'onboarding-people'], queryFn: async () => (await getOnboardingPeople()).data });
  const c = detail.data;

  const [draft, setDraft] = useState<Draft>(() => ({
    kind: 'standard', topic: '', user: null, invitees: [], due_date: todayIso(), meet_time: null, minutes: 30, location: '', follow_up_date: null,
  }));
  const [side, setSide] = useState<Side | null>(id == null ? 'day' : null);
  const [answers, setAnswers] = useState<CheckInAnswers>(EMPTY);
  const [comments, setComments] = useState('');
  const [prep, setPrep] = useState('');
  const [highlights, setHighlights] = useState('');
  const [close, setClose] = useState(false);
  const [saving, setSaving] = useState<'idle' | 'saving' | 'saved'>('idle');
  const [menuAt, setMenuAt] = useState<HTMLElement | null>(null);
  const [moreAt, setMoreAt] = useState<HTMLElement | null>(null);
  const [finding, setFinding] = useState(false);
  const [sectionsAt, setSectionsAt] = useState<HTMLElement | null>(null);
  const [reviewTab, setReviewTab] = useState<ReviewTab | null>(null);
  const [sendEmail, setSendEmail] = useState(false);
  const [sendText, setSendText] = useState(false);
  const [sending, setSending] = useState(false);
  /** Sections removed while making a new meeting (sent with Create). */
  const [hiddenNew, setHiddenNew] = useState<string[]>([]);
  const [signing, setSigning] = useState(false);
  const [ack, setAck] = useState(false);
  const [managerName, setManagerName] = useState('');
  const [employeeName, setEmployeeName] = useState('');
  const [managerSig, setManagerSig] = useState('');
  const [employeeSig, setEmployeeSig] = useState('');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [skipReason, setSkipReason] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const dirty = useRef(false);

  // Load the meeting into the window (again when it changes kind, sections or status on the server; never on an
  // ordinary save, which would drop what was typed while it saved).
  const sectionsKey = c ? JSON.stringify([c.form.questions.map((q) => q.key), c.form.areas]) : '';
  useEffect(() => {
    if (!c) return;
    setDraft(draftOf(c));
    // Planning (no time yet) opens on the day; a meeting with its time set, or done, opens on the notes.
    setSide((v) => v ?? (c.status === 'scheduled' && !c.meet_time ? 'day' : 'notes'));
    // The review opens on what is next: the record before anything is written, the talk once it has started, the
    // wrap-up once it is done.
    setReviewTab((t) => t ?? (c.status !== 'scheduled' ? 'wrap' : Object.values(c.answers.questions ?? {}).some(Boolean) ? 'talk' : 'record'));
    setAnswers({
      questions: { ...(c.answers.questions ?? {}) },
      areas: { ...(c.answers.areas ?? {}) },
      ...(c.form.pay_review ? { pay: { ...EMPTY_PAY, ...(c.answers.pay ?? {}) } } : {}),
      ...(c.form.level_review ? { level: c.answers.level || c.current_level || 'entry' } : {}),
    });
    setComments(c.employee_comments);
    setPrep(c.prep_notes ?? '');
    setHighlights(c.highlights ?? '');
    setClose(c.close_onboarding);
    setManagerName(c.manager?.name || me?.full_name || '');
    setEmployeeName(c.user.name);
    dirty.current = false;
  }, [c?.id, c?.status, c?.kind, sectionsKey]); // eslint-disable-line react-hooks/exhaustive-deps

  async function commit(next: CheckInDetail) {
    queryClient.setQueryData(['hiring', 'checkin', next.id], next);
    await queryClient.invalidateQueries({ queryKey: ['hiring', 'checkins'] });
    await queryClient.invalidateQueries({ queryKey: ['hiring', 'availability'] });
  }

  async function patch(data: Parameters<typeof saveCheckin>[1]) {
    if (id == null) return;
    setSaving('saving');
    try {
      await commit((await saveCheckin(id, data)).data);
      setSaving('saved');
    } catch (err) {
      setSaving('idle');
      enqueueSnackbar(Object.values(errorsFrom(err)).join(' ') || errorText(err, 'Could not save.'), { variant: 'error' });
    }
  }

  /** A detail changed: kept in the window, and saved at once on a meeting that exists. */
  function setDetail<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((d) => ({ ...d, [key]: value }));
    if (id == null) return;
    // An overdue meeting opened on today: its new day goes with the first change.
    const moved = c && key !== 'due_date' && draft.due_date !== String(c.due_date).slice(0, 10) ? { due_date: draft.due_date } : {};
    void patch({ ...moved, [key]: value } as Parameters<typeof saveCheckin>[1]);
  }

  // The content saves itself a second after typing stops.
  useEffect(() => {
    if (id == null || !c || c.status !== 'scheduled' || !dirty.current) return;
    const t = setTimeout(() => {
      dirty.current = false;
      void patch({ answers, employee_comments: comments, close_onboarding: close, prep_notes: prep, highlights });
    }, 1000);
    return () => clearTimeout(t);
  }, [answers, comments, close, prep, highlights]); // eslint-disable-line react-hooks/exhaustive-deps
  const touch = () => { dirty.current = true; };

  async function create() {
    if (!draft.user) {
      setErrors({ user: 'Pick who it is with.' });
      return;
    }
    setBusy(true);
    try {
      let { data } = await createMeeting({
        user: draft.user, kind: draft.kind, due_date: draft.due_date, meet_time: draft.meet_time, minutes: draft.minutes,
        location: draft.location, topic: draft.topic, invitees: draft.invitees,
      });
      const written = Object.values(answers.questions).some((v) => v?.trim());
      if (hiddenNew.length) {
        ({ data } = await saveCheckin(data.id, {
          questions_shown: NEW_SECTIONS[draft.kind].map((q) => q.key).filter((k) => !hiddenNew.includes(k)),
        }));
      }
      if (prep.trim() || highlights.trim() || written) {
        ({ data } = await saveCheckin(data.id, {
          prep_notes: prep, highlights, ...(written ? { answers: { questions: answers.questions, areas: {} } } : {}),
        }));
      }
      await commit(data);
      onCreated?.(data.id);
    } catch (err) {
      setErrors(errorsFrom(err));
    } finally {
      setBusy(false);
    }
  }

  async function sign() {
    setBusy(true);
    setErrors({});
    try {
      const { data } = await signCheckin(id!, {
        answers, employee_comments: comments, close_onboarding: close, manager_name: managerName, manager_signature: managerSig,
        employee_name: employeeName, employee_signature: employeeSig, acknowledged: ack,
      });
      await commit(data);
      setSigning(false);
      if (data.answers.pay?.decision === 'raise') {
        enqueueSnackbar(`Raise to $${data.answers.pay.new_rate} saved in Dash. Change it in QuickBooks too.`, { variant: 'info' });
      }
    } catch (err) {
      const found = errorsFrom(err);
      setErrors(found);
      if (found.pay) setSigning(false);
    } finally {
      setBusy(false);
    }
  }

  async function finish() {
    setBusy(true);
    setErrors({});
    try {
      await commit((await finishMeeting(id!, { answers, employee_comments: comments, close_onboarding: close })).data);
    } catch (err) {
      const found = errorsFrom(err);
      setErrors(found);
      enqueueSnackbar(Object.values(found).join(' ') || errorText(err, 'Could not finish.'), { variant: 'error' });
    } finally {
      setBusy(false);
    }
  }

  /** Move the meeting to the first time everyone in it is on the schedule and free. */
  async function nextFree(people: number[], back: boolean) {
    setFinding(true);
    try {
      const from = draft.due_date < todayIso() ? todayIso() : draft.due_date;
      // Step a whole meeting at a time: the next slot after this one ends, or the last that ends before it starts.
      const at = draft.meet_time
        ? toHHMM(Math.max(0, Math.min(23 * 60 + 45, toMin(draft.meet_time) + (back ? 15 - draft.minutes : draft.minutes - 15))))
        : back ? '23:59' : null;
      const { data } = await getNextFree(people, draft.minutes, from, id, at, back);
      setDraft((d) => ({ ...d, due_date: data.date, meet_time: data.time }));
      if (id != null) await patch({ due_date: data.date, meet_time: data.time });
    } catch (err) {
      enqueueSnackbar(errorText(err, back ? 'No earlier time when everyone is on the schedule.' : 'No time when everyone is on the schedule in the next three weeks.'), { variant: 'info' });
    } finally {
      setFinding(false);
    }
  }

  /** Send the invite: a Dash message always; email (with the calendar file) and text when ticked. */
  async function send() {
    setSending(true);
    try {
      const { data } = await sendMeeting(id!, { email: sendEmail, text: sendText });
      await commit(data.meeting);
      const r = data.result;
      const parts = [`${r.alerts} in Dash`];
      if (sendEmail) parts.push(`${r.emails} email${r.emails === 1 ? '' : 's'}`);
      if (sendText) parts.push(r.texts_held ? `${r.texts} texts sent, ${r.texts_held} held` : `${r.texts} text${r.texts === 1 ? '' : 's'}`);
      const missing = [...r.no_email.map((n) => `${n}: no email`), ...r.no_phone.map((n) => `${n}: no phone`)];
      enqueueSnackbar(`Sent: ${parts.join(', ')}${missing.length ? `. ${missing.join('; ')}` : ''}`, { variant: 'success' });
    } catch (err) {
      enqueueSnackbar(errorText(err, 'Could not send it.'), { variant: 'error' });
    } finally {
      setSending(false);
    }
  }

  async function followUp() {
    try {
      const { data } = await bookFollowUp(id!);
      await commit(data);
      enqueueSnackbar(`Follow-up booked for ${longDay(String(data.due_date))}.`, { variant: 'success' });
    } catch (err) {
      enqueueSnackbar(Object.values(errorsFrom(err)).join(' ') || errorText(err, 'Could not book it.'), { variant: 'error' });
    }
  }

  if (id != null && (detail.isLoading || !c || !side)) {
    return (
      <Box sx={{ display: 'grid', placeItems: 'center', height: { md: WINDOW_HEIGHT }, minHeight: 320 }}>
        {detail.isError ? <Alert severity="error">Could not load this meeting.</Alert> : <CircularProgress />}
      </Box>
    );
  }

  const isNew = id == null;
  const open = isNew || c!.status === 'scheduled';
  const people = staff.data ?? [];
  const nameOf: Record<number, string> = Object.fromEntries(people.map((p) => [p.id, p.name]));
  if (c) {
    nameOf[c.user.id] = c.user.name;
    if (c.manager) nameOf[c.manager.id] = c.manager.name;
    c.invitees.forEach((p) => { nameOf[p.id] = p.name; });
  }
  const organizer = c?.manager?.id ?? me?.id ?? null;
  const inIt = [draft.user, organizer, ...draft.invitees].filter((x): x is number => !!x);
  const kindInfo = KINDS.find((k) => k.value === draft.kind)!;
  const signs = draft.kind !== 'standard';
  /** Perf and PIP are run in a Review window of their own (Bill 2026-12-02); Standard stays in the meeting. */
  const reviewKind = signs;
  const onError = (m: string) => enqueueSnackbar(m, { variant: 'error' });
  const setQ = (key: string, value: string) => { touch(); setAnswers((a) => ({ ...a, questions: { ...a.questions, [key]: value } })); };
  const setArea = (area: string, part: 'rating' | 'note', value: string) => {
    touch();
    setAnswers((a) => ({ ...a, areas: { ...a.areas, [area]: { rating: a.areas[area]?.rating ?? '', note: a.areas[area]?.note ?? '', [part]: value } } }));
  };
  const standard = c?.standard ?? { areas: c?.form.areas ?? [], questions: c?.form.questions ?? [] };
  const shownAreas = new Set(c?.form.areas ?? []);
  const shownQuestions = new Set((c?.form.questions ?? []).map((q) => q.key));

  // ── The header: type, status, saving, the main action ────────────────────────────────────────────────────────────
  const personName = people.find((p) => p.id === draft.user)?.name ?? c?.user.name ?? '';
  const statusChip = c && c.status !== 'scheduled'
    ? <Chip size="small" color={c.status === 'done' ? 'success' : 'default'} label={c.status === 'skipped' ? 'Cancelled' : c.manager_name && c.employee_name ? 'Signed' : 'Done'} />
    : null;
  const tint = mode === 'review'
    ? { accent: '#6b4fbb', bar: '#f3effb', row: '#faf8fe' }
    : { accent: '#2f6fb3', bar: '#edf4fc', row: '#f7fafe' };
  const header = (
    <Box sx={{ mx: { xs: -1.5, md: -3 }, mt: { xs: -1.5, md: -3 } }}>
      {/* 1 The title bar: "30-day check-in (Ray Phillip)"; the title is typed right here. */}
      <Stack direction="row" spacing={1} alignItems="center" sx={{ px: { xs: 1.5, md: 3 }, py: 1.25, borderBottom: 1, borderColor: 'divider', bgcolor: tint.bar, borderTop: `4px solid ${tint.accent}` }}>
        <Typography sx={{ fontSize: 11, fontWeight: 800, letterSpacing: 0.8, textTransform: 'uppercase', color: tint.accent, flexShrink: 0, mr: 0.5 }}>
          {mode === 'review' ? 'Review' : 'Meeting'}
        </Typography>
        <Stack direction="row" alignItems="baseline" sx={{ flex: 1, minWidth: 0 }}>
          <InputBase
            value={draft.topic}
            placeholder={c?.is_checkin ? `${c.day}-day check-in` : isNew ? `New ${kindInfo.title.toLowerCase()}` : kindInfo.title}
            disabled={!open}
            onChange={(e) => setDraft((d) => ({ ...d, topic: e.target.value }))}
            onBlur={() => { if (!isNew && c && draft.topic !== c.topic) void patch({ topic: draft.topic }); }}
            inputProps={{ 'aria-label': 'Title', maxLength: 160, size: Math.max(4, (draft.topic || (c?.is_checkin ? `${c.day}-day check-in` : kindInfo.title)).length) }}
            sx={{ fontSize: { xs: 18, md: 21 }, fontWeight: 800, maxWidth: '70%', '& input': { p: 0, fieldSizing: 'content' }, '& input::placeholder': { color: 'text.primary', opacity: 1 } }}
          />
          {personName && (
            <Typography noWrap sx={{ fontSize: { xs: 18, md: 21 }, fontWeight: 500, color: 'text.secondary', ml: 1, minWidth: 0 }}>
              ({draft.user ? <StaffLink userId={draft.user}>{personName}</StaffLink> : personName})
            </Typography>
          )}
        </Stack>
        <IconButton size="small" aria-label="Close" onClick={onClose}><CloseRounded fontSize="small" /></IconButton>
      </Stack>
      {/* 2 Badges, then the actions (one main button) */}
      <Stack direction="row" spacing={1} alignItems="center" useFlexGap flexWrap="wrap"
        sx={{ px: { xs: 1.5, md: 3 }, py: 1, borderBottom: 1, borderColor: 'divider', bgcolor: tint.row, minHeight: 52 }}>
        {isNew ? (
          <ToggleButtonGroup
            exclusive size="small" value={draft.kind}
            onChange={(_, v: MeetingKind | null) => v && setDraft((d) => ({ ...d, kind: v }))}
            sx={{ '& .MuiToggleButton-root': { px: 1.5, py: 0.25, textTransform: 'none', fontWeight: 700 } }}
          >
            {KINDS.map((k) => <ToggleButton key={k.value} value={k.value}>{k.label}</ToggleButton>)}
          </ToggleButtonGroup>
        ) : (
          <Chip size="small" label={kindInfo.label} color={KIND_COLOR[draft.kind]} variant={draft.kind === 'standard' ? 'outlined' : 'filled'} sx={{ fontWeight: 700 }} />
        )}
        {statusChip}
        {c?.overdue && <Chip size="small" color="error" label="Overdue" />}
        {mode === 'review' && c && (
          <Stack direction="row" spacing={0.5} alignItems="center" sx={{ color: 'text.secondary' }}>
            <AccessTimeRounded sx={{ fontSize: 15 }} />
            <Typography noWrap sx={{ fontSize: 12.5, fontWeight: 600 }}>
              {longDay(draft.due_date)}{draft.meet_time ? ` · ${clock(toMin(draft.meet_time))}` : ''}{draft.location ? ` · ${draft.location}` : ''}
            </Typography>
          </Stack>
        )}
        {mode === 'meeting' && c?.sent_at && (
          <Typography noWrap sx={{ fontSize: 12.5, color: 'text.secondary' }}>· Sent {shortDate(c.sent_at)}</Typography>
        )}
        <Stack direction="row" spacing={0.5} alignItems="center" sx={{ color: 'text.secondary', minWidth: 0 }}>
          <LockOutlined sx={{ fontSize: 14 }} />
          <Typography noWrap sx={{ fontSize: 12.5 }}>
            Private · Organizer: {c?.manager?.name ?? me?.full_name ?? ''}
            {c && c.status === 'done' ? ` · ${shortDate(c.signed_at)}` : ''}
          </Typography>
        </Stack>
        <Box sx={{ flex: 1 }} />
        <Typography sx={{ fontSize: 12, color: 'text.secondary', minWidth: 52, textAlign: 'right' }}>
          {saving === 'saving' ? 'Saving…' : saving === 'saved' ? 'Saved' : ''}
        </Typography>
        {c && (
          <>
            <Tooltip title="Print">
              <IconButton size="small" aria-label="Print" onClick={(e) => setMenuAt(e.currentTarget)}><PrintOutlined fontSize="small" /></IconButton>
            </Tooltip>
            <Menu anchorEl={menuAt} open={menuAt != null} onClose={() => setMenuAt(null)}>
              <MenuItem onClick={() => { setMenuAt(null); void openPrint(c.id, 'staff', onError); }}>Print their copy (highlights and goals)</MenuItem>
              <MenuItem onClick={() => { setMenuAt(null); void openPrint(c.id, 'full', onError); }}>Print our copy (with prep)</MenuItem>
              {c.has_pdf && <MenuItem onClick={() => { setMenuAt(null); void openCheckinPdf(c.id, onError); }}>Signed PDF</MenuItem>}
            </Menu>
          </>
        )}
        {c && open && (
          <>
            <Tooltip title="More">
              <IconButton size="small" aria-label="More" onClick={(e) => setMoreAt(e.currentTarget)}><MoreVertRounded fontSize="small" /></IconButton>
            </Tooltip>
            <Menu anchorEl={moreAt} open={moreAt != null} onClose={() => setMoreAt(null)}>
              {signs && mode === 'review' && <MenuItem onClick={() => { setMoreAt(null); setSigning(true); }}>Sign together on this device…</MenuItem>}
              <MenuItem onClick={() => { setMoreAt(null); setSkipReason(''); }}>Cancel this meeting…</MenuItem>
            </Menu>
          </>
        )}
        {isNew && <Button variant="contained" size="small" disabled={busy} onClick={create}>Create</Button>}
        {/* Meeting ⇄ Review: one button, the same spot in both windows. */}
        {!isNew && reviewKind && (
          <Button variant="outlined" size="small" sx={{ bgcolor: 'background.paper' }}
            onClick={() => objects.showObject({ type: mode === 'meeting' ? 'review' : 'meeting', id: id! })}>
            {mode === 'meeting' ? 'Open review' : 'Open meeting'}
          </Button>
        )}
        {/* Send the invite: a Dash message always; email and text when ticked. */}
        {!isNew && open && mode === 'meeting' && (
          <Stack direction="row" alignItems="center" spacing={0.25} sx={{ pl: 1, borderLeft: 1, borderColor: 'divider' }}>
            {[['Email', sendEmail, setSendEmail], ['Text', sendText, setSendText]].map(([label, value, set]) => (
              <FormControlLabel key={label as string}
                sx={{ m: 0, mr: 1, height: 32, alignItems: 'center', '& .MuiFormControlLabel-label': { fontSize: 13, lineHeight: 1 } }}
                control={<Checkbox size="small" checked={value as boolean} onChange={(e) => (set as (v: boolean) => void)(e.target.checked)} sx={{ p: 0.5 }} />}
                label={label as string} />
            ))}
            <Tooltip title={c?.sent_at ? `Sent ${shortDate(c.sent_at)}` : 'Dash message to everyone in it, plus email and text if ticked'}>
              <span>
                <Button variant="contained" size="small" disabled={sending} onClick={send}>
                  {sending ? 'Sending…' : c?.sent_at ? 'Send again' : 'Send'}
                </Button>
              </span>
            </Tooltip>
          </Stack>
        )}
        {!isNew && open && draft.due_date <= todayIso() && (mode === 'review' || !reviewKind) && (
          <Button variant="contained" size="small" disabled={busy} onClick={finish}>Mark done</Button>
        )}
      </Stack>
    </Box>
  );

  // ── Details: with, invite, when, where (PIP: follow-up) ──────────────────────────────────────────────────────────
  const clashes = c?.clashes ?? [];
  const details = (
    <Stack sx={BARE}>
      <Row icon={<PersonOutline fontSize="small" />}>
        <Autocomplete
          size="small" options={people} disabled={!open}
          value={people.find((p) => p.id === draft.user) ?? (c ? { id: c.user.id, name: c.user.name, email: c.user.email, role: '' } : null)}
          getOptionLabel={(p: StaffEntry) => p.name}
          isOptionEqualToValue={(a, b) => a.id === b.id}
          onChange={(_, p) => { setErrors((e) => ({ ...e, user: '' })); if (p) setDetail('user', p.id); }}
          renderInput={(params) => <TextField {...params} placeholder="With" error={!!errors.user} helperText={errors.user} />}
        />
      </Row>
      <Row icon={<GroupAddOutlined fontSize="small" />}>
        <Autocomplete
          multiple size="small" disabled={!open}
          options={people.filter((p) => p.id !== draft.user && p.id !== organizer)}
          value={draft.invitees.map((pid) => people.find((p) => p.id === pid) ?? { id: pid, name: nameOf[pid] ?? '', email: '', role: '' })}
          getOptionLabel={(p: StaffEntry) => p.name}
          isOptionEqualToValue={(a, b) => a.id === b.id}
          onChange={(_, picked) => setDetail('invitees', picked.map((p) => p.id))}
          renderInput={(params) => <TextField {...params} placeholder={draft.invitees.length ? '' : 'Invite (Carrie, a lead…)'} />}
        />
      </Row>
      <Row icon={<AccessTimeRounded fontSize="small" />}>
        <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
          <TextField size="small" type="date" value={draft.due_date} disabled={!open} sx={{ width: 172, flexShrink: 0 }}
            inputProps={{ min: todayIso() }}
            onChange={(e) => e.target.value && e.target.value >= todayIso() && setDetail('due_date', e.target.value)} />
          <TextField size="small" type="time" value={draft.meet_time ?? ''} disabled={!open} sx={{ width: 152, flexShrink: 0 }} inputProps={{ step: 900 }}
            onChange={(e) => setDetail('meet_time', e.target.value || null)} />
          <TextField size="small" select value={draft.minutes} disabled={!open} sx={{ width: 112, flexShrink: 0 }}
            onChange={(e) => setDetail('minutes', Number(e.target.value))}>
            {LENGTHS.map((m) => <MenuItem key={m} value={m}>{lengthText(m)}</MenuItem>)}
          </TextField>
          {/* The time it runs, or who is double-booked: the same slot, so nothing moves when a clash appears. */}
          <Typography noWrap title={clashes.join('; ')}
            sx={{ flex: 1, minWidth: 170, fontSize: 13, color: clashes.length ? 'error.main' : 'text.secondary', fontWeight: clashes.length ? 700 : 400 }}>
            {clashes.length
              ? `Clash: ${clashes.join('; ')}`
              : [fromNow(draft.due_date), draft.meet_time ? span(draft.meet_time, draft.minutes) : ''].filter(Boolean).join(' · ')}
          </Typography>
        </Stack>
      </Row>
      <Row icon={<PlaceOutlined fontSize="small" />}>
        <Autocomplete
          freeSolo size="small" options={PLACES} disabled={!open} value={draft.location}
          onChange={(_, v) => setDetail('location', v ?? '')}
          onBlur={(e) => {
            const v = (e.target as HTMLInputElement).value;
            if (v !== draft.location) setDetail('location', v);
          }}
          renderInput={(params) => <TextField {...params} placeholder="Where" />}
        />
      </Row>
      {draft.kind === 'pip' && !isNew && (
        <Row icon={<EventRepeatOutlined fontSize="small" />}>
          <Stack direction="row" spacing={1} alignItems="center">
            <TextField size="small" type="date" label="Follow-up" InputLabelProps={{ shrink: true }} value={draft.follow_up_date ?? ''}
              sx={{ width: 180, flexShrink: 0 }} inputProps={{ min: todayIso() }} onChange={(e) => setDetail('follow_up_date', e.target.value || null)} />
            <Button size="small" disabled={!draft.follow_up_date} onClick={followUp}>Book it</Button>
          </Stack>
        </Row>
      )}
    </Stack>
  );

  // ── The meeting document (left): shared with the employee once it is done ────────────────────────────────────
  // One page in meeting order: the kind's sections, the areas (Perf), the pay and level review, their comments,
  // then the takeaways that go on their copy. The same page before, during and after; done, it reads as text.
  const questions = c ? c.form.questions : NEW_SECTIONS[draft.kind].filter((q) => !hiddenNew.includes(q.key));
  /** Remove a section in one click, with Undo; "Sections" brings any back. */
  const removeQuestion = (key: string, label: string) => {
    if (!c) {
      setHiddenNew((h) => [...h, key]);
      enqueueSnackbar(`Removed ${label}`, {
        variant: 'info',
        action: (snack) => <Button color="inherit" size="small" onClick={() => { setHiddenNew((h) => h.filter((k) => k !== key)); closeSnackbar(snack); }}>Undo</Button>,
      });
      return;
    }
    const keep = c.form.questions.map((q) => q.key).filter((k) => k !== key);
    const back = c.form.questions.map((q) => q.key);
    void patch({ questions_shown: keep });
    enqueueSnackbar(`Removed ${label}`, {
      variant: 'info',
      action: (snack) => <Button color="inherit" size="small" onClick={() => { void patch({ questions_shown: back }); closeSnackbar(snack); }}>Undo</Button>,
    });
  };
  const removeAreas = () => {
    const back = c!.form.areas;
    void patch({ areas_shown: [] });
    enqueueSnackbar('Removed Areas', {
      variant: 'info',
      action: (snack) => <Button color="inherit" size="small" onClick={() => { void patch({ areas_shown: back }); closeSnackbar(snack); }}>Undo</Button>,
    });
  };
  const first = personName.split(' ')[0];
  const whose = personName ? `${first}'s` : 'their';
  const editing = isNew || c!.status === 'scheduled';
  const sectionsMenu = c && editing && (
    <>
      <Button size="small" onClick={(e) => setSectionsAt(e.currentTarget)} sx={{ textTransform: 'none' }}>Sections</Button>
      <Menu anchorEl={sectionsAt} open={sectionsAt != null} onClose={() => setSectionsAt(null)}>
        {standard.questions.map((q) => (
          <MenuItem key={q.key} dense onClick={() => void patch({ questions_shown: standard.questions.map((x) => x.key).filter((k) => (k === q.key ? !shownQuestions.has(k) : shownQuestions.has(k))) })}>
            <Checkbox size="small" checked={shownQuestions.has(q.key)} sx={{ p: 0.25, mr: 1 }} />{q.label}
          </MenuItem>
        ))}
        {standard.areas.length > 0 && <Divider />}
        {standard.areas.map((a) => (
          <MenuItem key={a} dense onClick={() => void patch({ areas_shown: standard.areas.filter((x) => (x === a ? !shownAreas.has(x) : shownAreas.has(x))) })}>
            <Checkbox size="small" checked={shownAreas.has(a)} sx={{ p: 0.25, mr: 1 }} />{a}
          </MenuItem>
        ))}
      </Menu>
    </>
  );

  const written = (key: string) => (
    <Typography sx={{ whiteSpace: 'pre-wrap', fontSize: 14.5, color: answers.questions[key] ? 'text.primary' : 'text.disabled' }}>
      {answers.questions[key] || 'Nothing written'}
    </Typography>
  );
  const questionBlocks = questions.map((q) => (
    <Labeled key={q.key} label={q.label} onRemove={editing && questions.length > 1 ? () => removeQuestion(q.key, q.label) : undefined}>
      {editing ? (
        <TextField value={answers.questions[q.key] ?? ''} onChange={(e) => setQ(q.key, e.target.value)}
          multiline minRows={q.type === 'long_text' ? 3 : 1} fullWidth />
      ) : written(q.key)}
    </Labeled>
  ));

  // Talk (a review's sections, the Perf areas and their comments)
  const talk = (
    <Stack spacing={3} sx={PANEL}>
      {questionBlocks}
      {c && c.form.areas.length > 0 && (
        <Labeled label="Areas" onRemove={editing ? removeAreas : undefined}>
          <Box>
            {c.form.areas.map((area) => (
              <Stack key={area} direction={{ xs: 'column', sm: 'row' }} spacing={1.5} alignItems={{ sm: 'center' }} sx={{ py: 1, borderBottom: `1px solid ${ccTokens.line}` }}>
                <Typography sx={{ fontSize: 14, fontWeight: 600, flex: '0 0 230px' }}>{area}</Typography>
                <Stack direction="row" spacing={0.5} sx={{ flexShrink: 0 }}>
                  {c.form.area_ratings.map((r) => (
                    <Chip key={r} size="small" label={r} disabled={!editing && answers.areas[area]?.rating !== r}
                      color={answers.areas[area]?.rating === r ? 'primary' : 'default'}
                      variant={answers.areas[area]?.rating === r ? 'filled' : 'outlined'}
                      onClick={editing ? () => setArea(area, 'rating', answers.areas[area]?.rating === r ? '' : r) : undefined} />
                  ))}
                </Stack>
                {editing ? (
                  <TextField size="small" placeholder="Note" value={answers.areas[area]?.note ?? ''}
                    onChange={(e) => setArea(area, 'note', e.target.value)} sx={{ flex: 1, '& .MuiOutlinedInput-root': { bgcolor: 'transparent' } }} />
                ) : (
                  <Typography sx={{ fontSize: 13.5, color: 'text.secondary', flex: 1 }}>{answers.areas[area]?.note}</Typography>
                )}
              </Stack>
            ))}
          </Box>
        </Labeled>
      )}
      {c && (
        <Labeled label={personName ? `${first}'s comments` : 'Their comments'}>
          {editing ? (
            <TextField value={comments} onChange={(e) => { touch(); setComments(e.target.value); }} multiline minRows={2} fullWidth />
          ) : (
            <Typography sx={{ whiteSpace: 'pre-wrap', fontSize: 14.5, color: comments ? 'text.primary' : 'text.disabled' }}>{comments || 'None'}</Typography>
          )}
        </Labeled>
      )}
    </Stack>
  );

  // Pay & level (the 90-day review)
  const payLevel = c && (
    <Stack spacing={3} sx={PANEL}>
      {c.form.pay_review && editing && (
        <PayReview pay={answers.pay ?? EMPTY_PAY} current={c.current_pay} error={errors.pay}
          onChange={(pay) => { touch(); setAnswers((a) => ({ ...a, pay })); setErrors((e) => ({ ...e, pay: '' })); }} />
      )}
      {c.form.level_review && editing && (
        <Labeled label={`Level after this review (now ${levelLabel(c.current_level, payLevels) || 'not set'})`}>
          <Box sx={{ maxWidth: 360 }}>
            <PayLevelField size="medium" label="Level" value={answers.level ?? 'entry'}
              pay={c.answers.pay?.decision === 'raise' && c.answers.pay.new_rate ? c.answers.pay.new_rate : c.current_pay}
              onChange={(level) => { touch(); setAnswers((a) => ({ ...a, level })); }} />
          </Box>
        </Labeled>
      )}
      {!editing && (
        <Labeled label="Pay and level">
          <Typography sx={{ fontSize: 14.5 }}>
            {c.answers.pay?.decision === 'raise' ? `Raise to $${c.answers.pay.new_rate} an hour from ${c.answers.pay.effective}. ` : c.answers.pay?.decision ? 'No pay change yet. ' : ''}
            {c.answers.pay?.note ?? ''}
            {c.answers.level ? ` Level: ${levelLabel(c.answers.level, payLevels)}.` : ''}
          </Typography>
        </Labeled>
      )}
    </Stack>
  );

  // Wrap-up: what they take away, and closing onboarding on the last check-in
  const takeaways = (
    <Labeled label={`Takeaways · on ${whose} copy`}>
      {editing ? (
        <TextField value={highlights} onChange={(e) => { touch(); setHighlights(e.target.value); }} multiline minRows={4} fullWidth />
      ) : (
        <Typography sx={{ whiteSpace: 'pre-wrap', fontSize: 14.5, color: highlights ? 'text.primary' : 'text.disabled' }}>{highlights || 'None'}</Typography>
      )}
    </Labeled>
  );
  const wrap = (
    <Stack spacing={3} sx={PANEL}>
      {c?.status === 'skipped' && <Alert severity="info">Cancelled: {c.skipped_reason}</Alert>}
      {takeaways}
      {c?.can_close_onboarding && editing && (
        <FormControlLabel control={<Checkbox checked={close} onChange={(e) => { touch(); setClose(e.target.checked); }} />}
          label="This closes onboarding (anything still open is marked not needed)" />
      )}
      {c && editing && (
        <Stack direction="row" spacing={1}>
          <Button variant="outlined" size="small" startIcon={<PrintOutlined />} onClick={() => void openPrint(c.id, 'staff', onError)}>Their copy</Button>
          <Button variant="outlined" size="small" startIcon={<PrintOutlined />} onClick={() => void openPrint(c.id, 'full', onError)}>Our copy</Button>
        </Stack>
      )}
    </Stack>
  );

  // A Standard meeting: its notes are the agenda and notes, plus the takeaways
  const meetingDoc = (
    <Box sx={{ display: 'flex', flexDirection: 'column', minHeight: 0, flex: 1 }}>
      <Stack direction="row" alignItems="center" spacing={1} sx={{ pb: 1, borderBottom: 1, borderColor: 'divider', minHeight: 36 }}>
        <Typography sx={{ fontWeight: 800, fontSize: 15 }}>Meeting notes</Typography>
        <Typography sx={{ fontSize: 12.5, color: 'text.secondary', flex: 1 }} noWrap>
          {c?.status === 'skipped' ? `Cancelled: ${c.skipped_reason}` : (personName ? `${first} reads these once it is done` : 'They read these once it is done')}
        </Typography>
        {sectionsMenu}
      </Stack>
      <Box sx={{ flex: 1, minHeight: 0, overflowY: { md: 'auto' }, pt: 2.5, pr: { md: 1 } }}>
        <Stack spacing={3} sx={PANEL}>{questionBlocks}{takeaways}</Stack>
      </Box>
    </Box>
  );

  // A Perf or PIP meeting: their record at a glance, and the way into the review
  const sectionsDone = c ? c.form.questions.filter((q) => (answers.questions[q.key] ?? '').trim()).length : 0;
  const reviewCard = (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, minHeight: 0, flex: 1, overflowY: { md: 'auto' } }}>
      <Stack direction="row" alignItems="center" spacing={1} sx={{ pb: 1, borderBottom: 1, borderColor: 'divider', minHeight: 36 }}>
        <Typography sx={{ fontWeight: 800, fontSize: 15 }}>{personName ? `${first}'s last 30 days` : 'Their last 30 days'}</Typography>
        <Box sx={{ flex: 1 }} />
        {c && (
          <Typography sx={{ fontSize: 12.5, color: 'text.secondary' }}>
            Review: {c.status === 'done' ? 'done' : c.status === 'skipped' ? 'cancelled' : `${sectionsDone} of ${c.form.questions.length} sections written`}
          </Typography>
        )}
      </Stack>
      {draft.user ? <RecordPanel userId={draft.user} compact exclude={id} /> : (
        <Typography sx={{ fontSize: 14, color: 'text.secondary' }}>Pick who it is with.</Typography>
      )}
    </Box>
  );

  // The Review window's body: Record · Talk · Pay & level (90-day) · Wrap-up
  const hasPay = !!(c && (c.form.pay_review || c.form.level_review));
  const reviewBody = c && (
    <Box sx={{ display: 'flex', flexDirection: 'column', minHeight: 0, flex: 1 }}>
      <Stack direction="row" alignItems="center" sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={reviewTab === 'pay' && !hasPay ? 'talk' : reviewTab} onChange={(_, v: ReviewTab) => setReviewTab(v)}
          sx={{ flex: 1, minHeight: 42, '& .MuiTab-root': { minHeight: 42, textTransform: 'none', fontWeight: 700, fontSize: 14.5 } }}>
          <Tab value="record" label="Record" />
          <Tab value="talk" label="Talk" />
          {hasPay && <Tab value="pay" label="Pay & level" />}
          <Tab value="wrap" label="Wrap-up" />
        </Tabs>
        {reviewTab === 'talk' && sectionsMenu}
      </Stack>
      <Box sx={{ flex: 1, minHeight: 0, overflowY: { md: 'auto' }, pt: 2.5, pr: { md: 1 } }}>
        {reviewTab === 'record' && <RecordPanel userId={c.user.id} exclude={c.id} />}
        {(reviewTab === 'talk' || (reviewTab === 'pay' && !hasPay)) && talk}
        {reviewTab === 'pay' && hasPay && payLevel}
        {reviewTab === 'wrap' && wrap}
      </Box>
    </Box>
  );

  // ── The private notes (right panel): the organizer side only, never the employee, never the signed PDF ─────────
  const notes = (
    <Box sx={{ height: '100%', minHeight: 0, display: 'flex', flexDirection: 'column', border: 1, borderColor: 'divider', borderRadius: 3, overflow: 'hidden', bgcolor: '#fffdf5' }}>
      <Stack direction="row" spacing={0.75} alignItems="center" sx={{ px: 1.5, py: 1, borderBottom: 1, borderColor: 'divider' }}>
        <LockOutlined sx={{ fontSize: 15, color: 'text.secondary' }} />
        <Typography sx={{ fontSize: 13, fontWeight: 700 }}>Private notes</Typography>
        <Typography sx={{ fontSize: 12, color: 'text.secondary' }} noWrap>· {c?.manager?.name.split(' ')[0] ?? 'you'}{c?.invitees.length ? `, ${c.invitees.map((p) => p.name.split(' ')[0]).join(', ')}` : ''} and the owner</Typography>
      </Stack>
      <InputBase
        value={prep} readOnly={!editing} multiline
        onChange={(e) => { touch(); setPrep(e.target.value); }}
        placeholder={editing ? '' : 'No private notes'}
        inputProps={{ 'aria-label': 'Private notes' }}
        sx={{ flex: 1, alignItems: 'flex-start', px: 1.75, py: 1.25, fontSize: 14.5, lineHeight: 1.6, overflowY: 'auto', '& textarea': { height: '100% !important', overflowY: 'auto !important' } }}
      />
    </Box>
  );

  const calendar = (
    <DayCalendar
      date={draft.due_date} people={inIt} names={nameOf} exclude={id} start={draft.meet_time} minutes={draft.minutes} editable={open}
      onPick={(hhmm) => setDetail('meet_time', hhmm)} onDay={(iso) => setDetail('due_date', iso)}
      onNextFree={(back) => void nextFree(inIt, back)} finding={finding}
    />
  );

  const panel = (
    <Box sx={{ height: '100%', minHeight: 0, display: 'flex', flexDirection: 'column', gap: 1 }}>
      <ToggleButtonGroup exclusive fullWidth size="small" value={side} onChange={(_, v: Side | null) => v && setSide(v)}
        sx={{ '& .MuiToggleButton-root': { textTransform: 'none', fontWeight: 700, py: 0.5 } }}>
        <ToggleButton value="day">Day</ToggleButton>
        <ToggleButton value="notes"><LockOutlined sx={{ fontSize: 14, mr: 0.75 }} />Private notes</ToggleButton>
      </ToggleButtonGroup>
      <Box sx={{ flex: 1, minHeight: 0 }}>{side === 'notes' ? notes : calendar}</Box>
    </Box>
  );

  return (
    <Box sx={{ p: { xs: 1.5, md: 3 }, height: { md: WINDOW_HEIGHT }, display: 'flex', flexDirection: 'column', gap: 2.5, boxSizing: 'border-box' }}>
      {header}
      {mode === 'review' && c ? (
        <Box sx={{ flex: 1, minHeight: 0, display: 'grid', gap: 4, gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1fr) 380px' } }}>
          <Box sx={{ display: 'flex', flexDirection: 'column', minHeight: 0 }}>{reviewBody}</Box>
          <Box sx={{ height: { xs: 320, md: '100%' }, minHeight: 0 }}>{notes}</Box>
        </Box>
      ) : (
        <Box sx={{ flex: 1, minHeight: 0, display: 'grid', gap: 4, gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1fr) 400px' } }}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5, minHeight: 0 }}>
            {details}
            {/* A phone: one column, who and when, then the day or the notes, then the rest. */}
            {phone && <Box sx={{ height: 400 }}>{panel}</Box>}
            {reviewKind ? reviewCard : meetingDoc}
          </Box>
          {!phone && <Box sx={{ height: '100%', minHeight: 0 }}>{panel}</Box>}
        </Box>
      )}

      <Dialog open={signing} onClose={busy ? undefined : () => setSigning(false)} fullWidth maxWidth="sm">
        <DialogTitle>Sign: {c?.label}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ pt: 1 }}>
            <TextField label="Manager's full name" value={managerName} onChange={(e) => setManagerName(e.target.value)}
              error={!!errors.manager_name} helperText={errors.manager_name} fullWidth />
            <SignaturePad error={errors.manager_signature} onChange={setManagerSig} />
            <Typography variant="body2" sx={{ pt: 1 }}>Now hand the device to {c?.user.name.split(' ')[0]}.</Typography>
            <FormControlLabel control={<Checkbox checked={ack} onChange={(e) => setAck(e.target.checked)} />} label={c?.form.employee_statement ?? ''} />
            {errors.acknowledged && <Typography variant="caption" color="error">{errors.acknowledged}</Typography>}
            <TextField label="Employee's full name" value={employeeName} onChange={(e) => setEmployeeName(e.target.value)}
              error={!!errors.employee_name} helperText={errors.employee_name} fullWidth />
            <SignaturePad error={errors.employee_signature} onChange={setEmployeeSig} />
            {(errors.answers || errors.detail) && <Alert severity="error">{errors.answers || errors.detail}</Alert>}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSigning(false)} disabled={busy}>Back</Button>
          <Button variant="contained" onClick={sign} disabled={busy}>{busy ? 'Signing…' : 'Sign and lock'}</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={skipReason !== null} onClose={() => setSkipReason(null)} fullWidth maxWidth="xs">
        <DialogTitle>Cancel this meeting?</DialogTitle>
        <DialogContent>
          <TextField autoFocus fullWidth label="Why (for example: they left)" value={skipReason ?? ''} onChange={(e) => setSkipReason(e.target.value)} sx={{ mt: 1 }} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSkipReason(null)}>Keep it</Button>
          <Button variant="contained" color="error" disabled={!skipReason?.trim()}
            onClick={async () => {
              try {
                await commit((await skipCheckin(id!, skipReason ?? '')).data);
                setSkipReason(null);
              } catch (err) {
                enqueueSnackbar(errorText(err, 'Could not cancel it.'), { variant: 'error' });
              }
            }}
          >
            Cancel meeting
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

/** The window's one height on a computer (Bill's window rule: the same shape on every tab, never shrinking). */
const WINDOW_HEIGHT = 'min(760px, calc(100vh - 120px))';

/** New meeting: the same window in a modal; Create swaps it for the saved meeting. */
export function NewMeetingDialog({ open, onClose, onCreated }: { open: boolean; onClose: () => void; onCreated: (id: number) => void }) {
  const theme = useTheme();
  const phone = useMediaQuery(theme.breakpoints.down('sm'));
  return (
    <Dialog open={open} onClose={onClose} maxWidth={false} fullWidth fullScreen={phone}
      slotProps={phone ? undefined : { paper: { sx: { width: 'min(1400px, calc(100% - 32px))', m: 2 } } }}>
      {open && <MeetingWindow id={null} onCreated={onCreated} onClose={onClose} />}
    </Dialog>
  );
}
