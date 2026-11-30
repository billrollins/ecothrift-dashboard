/**
 * Schedule (owner 2026-10-21): managers build each week, one row per person, one column per day. Retail keeps fixed
 * shifts; every other department flexes (leave early on a slow day, come in or stay late on a busy one), so its times
 * are the plan. A shift opens to change it, remove it, or record a call-in; an empty day opens to add a shift or record
 * a call-in. Call-ins are counted per person over the last 30 and 90 days.
 * Everyone sees the week (Dash Updates #6, 2026-11-02), read-only, with each person's state right now from the time
 * clock (on shift, on break, late, off); call-ins, their counts and shift notes stay the managers'. English and Spanish.
 * At a glance (Bill, Dash Updates #55, 2026-11-03): a section per department, Retail first. Retail draws each shift as
 * a bar on the store-hours timeline; flexible departments say each person's usual week once and only draw the days that
 * differ. Today's column is tinted, a call-in replaces its shift, and every row is one fixed height.
 * Part A (Bill, Dash Updates #57, 2026-11-03): managers drag a bar's ends to change its times (15 minutes); a tap opens
 * the day enlarged (5 minutes). The actual clock-in to clock-out is a bright purple line under the bar, and Hrs reads scheduled /
 * actual. Every section collapses and has a coverage row (only fixed departments flag gaps). Sunday is a full day. A
 * phone shows one day at a time, everyone as bars across the screen.
 * Much better (Bill, Dash Updates #74, 2026-11-05): every department draws its shifts as the green bars Retail has (the
 * "only what differs from usual" chips of #55 are gone), a manager can clear the shown week after typing to confirm,
 * and Hrs says planned for the week plus worked against planned so far, so a manager sees who is on track.
 * Round 2 (Bill, 2026-11-05): one scroll for every department across this week and next (the week buttons land on a
 * Monday; the header and hours follow once next Monday is reached), weekends shaded and a line before Monday, coverage
 * as its own band, wider days with the times inside the bars, drags held orange until Save / Cancel, and a call-in
 * keeps its bar with a red line under it. Call-in counts sit under the name.
 * The only place the week changes (Bill, Dash Update #140, 2026-11-13, .ai/extended/home-and-hr-structure.md decision 4).
 * One page, one address (Bill, Dash Update #239, 2026-11-30: "this IS the page that should open. NOT a second page ...
 * as super/owner i get to edit"): everyone opens /people/schedule, from TimeClock or the sidebar; whoever the API says
 * can edit builds the week there, everyone else reads the same page. On a desk it opens on Monday to Sunday, the seven
 * days sharing the whole window ("use more space if needed"), each shift's times on their own line over its bar. The
 * days slide both ways without an end and Today puts today first ("scroll still needs to work; forward backword all").
 */
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent, type ReactNode } from 'react';
import { flushSync } from 'react-dom';
import {
  Alert,
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  IconButton,
  InputLabel,
  Menu,
  MenuItem,
  Select,
  Stack,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Tooltip,
  Typography,
  alpha,
  useMediaQuery,
  useTheme,
  type Theme,
} from '@mui/material';
import ChevronLeftRounded from '@mui/icons-material/ChevronLeftRounded';
import ChevronRightRounded from '@mui/icons-material/ChevronRightRounded';
import ExpandMoreRounded from '@mui/icons-material/ExpandMoreRounded';
import { useQueries, useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { addDays, differenceInCalendarDays, format, parseISO, startOfWeek } from 'date-fns';
import { es as esLocale } from 'date-fns/locale';
import { useAuth } from '../../contexts/AuthContext';
import { useLanguage } from '../../i18n/useLanguage';
import { getDepartments } from '../../api/hr.api';
import {
  clearScheduleWeek,
  copyScheduleWeek,
  createScheduledShift,
  deleteScheduledShift,
  fillScheduleFromUsual,
  getScheduleRequests,
  getScheduleWeek,
  recordCallIn,
  updateScheduledShift,
  type ActualSpan,
  type CallIn,
  type NowState,
  type ScheduleRequest,
  type ScheduleWeek,
  type ScheduledShift,
  type StoreDay,
} from '../../api/schedule.api';
import {
  AskDialog, DecideRow, RequestTimeline, RequestTimelineDialog, RequestsDialog, useRequestCopy, type AskStart,
} from './ScheduleRequests';
import {
  endMinutes,
  errorText,
  groupSections,
  hoursPace,
  minutes,
  ON_TRACK,
  range,
  sectionCoverage,
  short,
  snap,
  summarize,
  timelineWindow,
  toHHMM,
  type Pace,
  type Person,
  type Section,
} from './scheduleLayout';
import { StaffLink } from '../../components/staff/StaffLink';
import { PageShell } from '../../components/page/PageKit';

const fmt = (d: Date) => format(d, 'yyyy-MM-dd');

/** What staff read here, in English and Spanish. */
const COPY = {
  thisWeek: { en: 'This week', es: 'Esta semana' },
  weekTools: { en: 'Week tools', es: 'Herramientas' },
  prevWeek: { en: 'Previous week', es: 'Semana anterior' },
  nextWeek: { en: 'Next week', es: 'Semana siguiente' },
  prevDay: { en: 'Earlier day', es: 'Día anterior' },
  nextDay: { en: 'Later day', es: 'Día siguiente' },
  person: { en: 'Person', es: 'Persona' },
  hoursTip: {
    en: 'Worked: hours clocked so far this week. Due: hours scheduled up to now. Week: hours scheduled for the whole week. Worked is green when it matches Due (within half an hour), amber when behind or ahead.',
    es: 'Trabajó: horas marcadas en la semana hasta ahora. Debe: horas programadas hasta ahora. Semana: horas programadas en toda la semana. Trabajó es verde si coincide con Debe (media hora), ámbar si va atrás o adelante.',
  },
  planned: { en: 'planned', es: 'plan' },
  of: { en: 'of', es: 'de' },
  onTrack: { en: 'on track', es: 'al día' },
  behind: { en: 'behind', es: 'atrás' },
  ahead: { en: 'ahead', es: 'adelante' },
  soFar: { en: 'so far', es: 'hasta ahora' },
  worked: { en: 'Worked', es: 'Trabajó' },
  workedLow: { en: 'worked', es: 'trab.' },
  hoursHead: { en: 'Worked / plan', es: 'Trabajó / plan' },
  colWorked: { en: 'Worked', es: 'Trabajó' },
  colDue: { en: 'Due', es: 'Debe' },
  colWeek: { en: 'Week', es: 'Semana' },
  today: { en: 'Today', es: 'Hoy' },
  paceFor: { en: 'If the rest goes as planned, the week ends at', es: 'Si el resto va según el plan, la semana termina en' },
  on_shift: { en: 'On shift', es: 'Trabajando' },
  on_break: { en: 'On break', es: 'En descanso' },
  late: { en: 'Late', es: 'Tarde' },
  offNow: { en: 'Off now', es: 'Libre ahora' },
  clocked: { en: 'Clocked', es: 'Marcó' },
  stillIn: { en: 'still in', es: 'sigue' },
  coverage: { en: 'Coverage', es: 'Cobertura' },
  floorCoverage: { en: 'Floor coverage', es: 'Personal en piso' },
  closed: { en: 'Closed', es: 'Cerrado' },
  nobody: { en: 'Nobody', es: 'Nadie' },
  gap: { en: 'Gap', es: 'Sin nadie' },
  single: { en: '1 only', es: 'Solo 1' },
  on: { en: 'on', es: 'en' },
  noDept: { en: 'No department', es: 'Sin departamento' },
  show: { en: 'Show', es: 'Mostrar' },
  hide: { en: 'Hide', es: 'Ocultar' },
  couldNotLoad: { en: 'Could not load the schedule.', es: 'No se pudo cargar el horario.' },
} satisfies Record<string, { en: string; es: string }>;

/** The reader's id, or undefined outside an AuthProvider (bare tests). */
function useMeId(): number | undefined {
  try {
    return useAuth().user?.id;
  } catch {
    return undefined;
  }
}

function useCopy() {
  const lang = useLanguage();
  const locale = lang === 'es' ? { locale: esLocale } : undefined;
  return {
    tr: (key: keyof typeof COPY) => COPY[key][lang],
    /** Day names in the reader's language. */
    day: (d: string, pattern: string) => format(parseISO(d), pattern, locale),
  };
}

/** Every row is this tall, so nothing moves (Bill hates content that shifts). */
const ROW = 42;
/** The actual clock-in to clock-out line: bright purple, so it stands apart from the green shift bars (Bill 11-03). */
const ACTUAL = '#7c4dff';
/** The desk grid: name and hours stay put while the days scroll (one scroll for every department). */
const NAME_W = 156;
/** Worked / Due / Week, three labelled columns (Bill 11-05: the numbers must say what they are). */
const HOURS_W = 138;
const HCOLS = '1fr 1fr 1fr';
/** Seven days share the window (#239); below this the longest times ("10:30-6:30") stop reading. */
const STORE_DAY_MIN = 84;
/** Days in the desk's strip: this many weeks either side of the one it is laid out round (it moves along). */
const STORE_SIDE = 12;
const STORE_DAYS = (STORE_SIDE * 2 + 1) * 7;
/** The desk's rows: the times on their own line, the bar under them. */
const STORE_ROW = 50;
const TIMES_H = 18;
const STORE_TRACK = 38;
/** The width seven readable days need; a narrower window shows fewer at a time and they slide. */
export const STORE_MIN_W = NAME_W + HOURS_W + STORE_DAY_MIN * 7;

/** Seven whole days across the scroller (whole pixels, so a day edge is never half a pixel off); the name column takes
 * the few pixels left over. */
export function storeFit(width: number): { dayW: number; nameW: number } {
  const room = width - NAME_W - HOURS_W;
  const dayW = Math.max(STORE_DAY_MIN, Math.floor(room / 7));
  return { dayW, nameW: NAME_W + Math.max(0, room - dayW * 7) };
}
/** Drag steps: 15 minutes on the week, 5 in the enlarged day. */
const WEEK_STEP = 15;
const DAY_STEP = 5;

const tint = (key: 'success' | 'warning' | 'error' | 'primary' | 'info', a: number) => (t: Theme) => alpha(t.palette[key].main, a);

/** '14:30' → '2:30 pm'. */
const clock = (hhmm: string) => {
  const m = minutes(hhmm);
  return `${short(m)} ${m < 12 * 60 ? 'am' : 'pm'}`;
};

export function weekLabel(start: string): string {
  const a = parseISO(start);
  const b = addDays(a, 6);
  return a.getMonth() === b.getMonth() ? `${format(a, 'MMM d')}-${format(b, 'd')}` : `${format(a, 'MMM d')}-${format(b, 'MMM d')}`;
}

/** Right now, beside a name: a small dot (nothing when the week is not this week). */
function NowDot({ state }: { state: NowState | undefined }) {
  const { tr } = useCopy();
  const color = state === 'on_shift' ? 'success.main' : state === 'on_break' ? 'warning.main' : state === 'late' ? 'error.main' : 'transparent';
  const label = state ? tr(state === 'off' ? 'offNow' : state) : '';
  return (
    <Tooltip title={label} disableInteractive>
      <Box
        component="span"
        data-testid={state ? `now-${state}` : undefined}
        aria-label={label || undefined}
        role={state ? 'img' : undefined}
        sx={{
          width: 8, height: 8, borderRadius: '50%', flexShrink: 0, bgcolor: color,
          border: state === 'off' ? 1 : 0, borderColor: 'text.disabled',
        }}
      />
    </Tooltip>
  );
}

/** A bar on a timeline: a shift, or the shift being edited in the enlarged day (id 0 for a new one). */
interface Bar {
  id: number;
  start_time: string;
  end_time: string;
  title: string;
  /** Changed here and not saved yet: drawn orange until Save (Bill, 2026-11-05). */
  pending?: boolean;
  /** A call-in on this shift: the hover text; the bar keeps its size and gets a red line under it. */
  calledIn?: string;
}

/**
 * A timeline: store hours shaded, each shift a bar, the actual clock-in to clock-out a purple line under it. When
 * `onCommit` is given, each bar's ends drag (snapped to `step`); a tap on the bar opens it.
 */
function Track({ span, store, bars, actuals, step, height = 26, onCommit, onOpen, big = false, timesAbove = false, now }: {
  span: [number, number];
  store?: StoreDay;
  bars: Bar[];
  actuals: ActualSpan[];
  step: number;
  height?: number;
  onCommit?: (bar: Bar, start: number, end: number) => unknown;
  onOpen?: (bar: Bar) => void;
  big?: boolean;
  /** The times on their own line over the bars, one size and one place whatever the bar's width (#239). */
  timesAbove?: boolean;
  /** Minutes now, for a punch still open today. */
  now?: number;
}) {
  const { tr } = useCopy();
  const ref = useRef<HTMLDivElement>(null);
  // The track's width in pixels, so a time label can sit inside its bar or wholly beside it (0 until measured).
  const [trackW, setTrackW] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el || timesAbove || typeof ResizeObserver === 'undefined') return undefined;
    const ro = new ResizeObserver(() => setTrackW(el.getBoundingClientRect().width));
    ro.observe(el);
    return () => ro.disconnect();
  }, [timesAbove]);
  const [drag, setDrag] = useState<{ id: number; start: number; end: number } | null>(null);
  const [a, b] = span;
  const pct = (m: number) => ((Math.min(Math.max(m, a), b) - a) / (b - a)) * 100;
  const place = (from: number, to: number) => ({ left: `${pct(from)}%`, width: `${Math.max(pct(to) - pct(from), 0)}%` });
  const strip = big ? 3 : 2;
  const barTop = timesAbove ? TIMES_H : 0;
  const barH = height - barTop - strip - 2;
  // One hover text for the bar and the line: the clocked times that day ('' = none, so no hover).
  const actualText = actuals
    .map((t) => `${tr('clocked')} ${clock(t.start)}-${t.end ? clock(t.end) : tr('stillIn')}`)
    .join(' · ');

  const begin = (e: ReactPointerEvent, bar: Bar, edge: 'start' | 'end') => {
    if (!onCommit || !ref.current) return;
    e.stopPropagation();
    e.preventDefault();
    const width = ref.current.getBoundingClientRect().width;
    const s0 = minutes(bar.start_time);
    const e0 = endMinutes(bar);
    const x0 = e.clientX;
    let cur = { id: bar.id, start: s0, end: e0 };
    const move = (ev: PointerEvent) => {
      const d = ((ev.clientX - x0) / width) * (b - a);
      cur = edge === 'start'
        ? { ...cur, start: Math.max(0, Math.min(snap(s0 + d, step), cur.end - step)) }
        : { ...cur, end: Math.min(24 * 60, Math.max(snap(e0 + d, step), cur.start + step)) };
      setDrag(cur);
    };
    const up = async () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', up);
      if (cur.start === s0 && cur.end === e0) {
        setDrag(null);
        return;
      }
      // The click that ends a drag is not a tap on the bar (on a short one it lands on the bar and opened the day).
      const swallow = (ev: MouseEvent) => ev.stopPropagation();
      window.addEventListener('click', swallow, true);
      setTimeout(() => window.removeEventListener('click', swallow, true), 0);
      try {
        await onCommit(bar, cur.start, cur.end);
      } finally {
        setDrag(null);
      }
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
  };

  const handle = (bar: Bar, edge: 'start' | 'end') => (
    <Box
      component="span"
      data-testid={`handle-${edge}-${bar.id}`}
      data-grip
      aria-hidden
      onPointerDown={(e) => begin(e, bar, edge)}
      onClick={(e) => e.stopPropagation()}
      sx={{
        // A wide grab zone at each end (critic 11-05), with a grip that shows on hover.
        position: 'absolute', top: 0, bottom: 0, [edge === 'start' ? 'left' : 'right']: -6, width: big ? 16 : 14,
        cursor: 'ew-resize', touchAction: 'none', zIndex: 2,
        '&::after': {
          content: '""', position: 'absolute', top: '25%', bottom: '25%', left: '50%', width: 3, ml: '-1.5px', borderRadius: 1,
          // Always faintly there, so you can see where to grab; stronger on hover.
          bgcolor: 'success.dark', opacity: big ? 0.8 : 0, transition: 'opacity .1s',
        },
        '&:hover::after': { opacity: 0.8 },
      }}
    />
  );

  return (
    <Box ref={ref} sx={{ position: 'relative', height }}>
      {big && store?.open ? (
        <Box sx={{ position: 'absolute', top: 0, height: barH, ...place(minutes(store.start), minutes(store.end)), bgcolor: 'action.hover', borderRadius: '4px' }} />
      ) : null}
      {bars.map((bar) => {
        const live = drag?.id === bar.id ? drag : null;
        const from = live?.start ?? minutes(bar.start_time);
        const to = live?.end ?? endMinutes(bar);
        // The bar shows the scheduled times already; hovering it (like the line under it) says the clocked times, at
        // once (Bill, 2026-11-04). No clock-in that day: no hover.
        return (
          <Tooltip
            key={bar.id}
            title={[`${short(minutes(bar.start_time))}-${short(endMinutes(bar))}`, bar.calledIn || actualText].filter(Boolean).join(' · ')}
            enterDelay={0}
            enterNextDelay={0}
            disableInteractive
            placement="bottom"
          >
          <Box
            data-testid={`bar-${bar.id}`}
            onClick={onOpen ? (e) => { e.stopPropagation(); onOpen(bar); } : undefined}
            sx={{
              position: 'absolute', top: barTop, height: barH, ...place(from, to),
              // A called-in shift is a red bar (Bill, 2026-11-05), with the red line under it.
              bgcolor: bar.pending ? tint('warning', 0.28) : bar.calledIn ? tint('error', 0.16) : tint('success', 0.16),
              boxShadow: (t: Theme) => `inset 3px 0 0 ${bar.pending ? t.palette.warning.main : bar.calledIn ? t.palette.error.main : t.palette.success.main}`,
              outline: live ? 2 : 0, outlineColor: bar.pending ? 'warning.main' : 'success.main', borderRadius: '4px',
              fontSize: big ? 13 : 11, lineHeight: `${barH}px`, overflow: 'visible', whiteSpace: 'nowrap',
              cursor: onOpen ? 'pointer' : 'default', userSelect: 'none',
            }}
          >
            {big ? (
              <>
                <Box component="span" data-testid="edge-start" sx={{ position: 'absolute', bottom: '100%', left: 0, mb: 0.25, fontSize: 12, fontWeight: 700 }}>{clock(toHHMM(from))}</Box>
                <Box component="span" data-testid="edge-end" sx={{ position: 'absolute', bottom: '100%', right: 0, mb: 0.25, fontSize: 12, fontWeight: 700 }}>{clock(toHHMM(to))}</Box>
              </>
            ) : null}
            {onCommit ? (
              <>
                {handle(bar, 'start')}
                {handle(bar, 'end')}
              </>
            ) : null}
          </Box>
          </Tooltip>
        );
      })}
      {timesAbove ? (
        <Box aria-hidden sx={{
          position: 'absolute', top: 0, left: 0, right: 0, height: TIMES_H, lineHeight: `${TIMES_H}px`, display: 'flex', gap: '8px',
          overflow: 'hidden', whiteSpace: 'nowrap', pointerEvents: 'none', fontSize: 13, fontWeight: 700,
        }}>
          {bars.map((bar) => {
            // While a bar's end is dragged the times follow it.
            const live = drag?.id === bar.id ? drag : null;
            return (
              <Box key={`label-${bar.id}`} component="span" data-testid={`bar-label-${bar.id}`}
                sx={{ color: bar.pending || live ? 'warning.dark' : bar.calledIn ? 'error.dark' : 'text.primary' }}>
                {live ? `${short(live.start)}-${short(live.end)}` : range(bar.start_time, bar.end_time)}
              </Box>
            );
          })}
        </Box>
      ) : null}
      {/* The times, inside the bar (Bill, 2026-11-05): 12 px when they fit, smaller for a short shift. Never outside
          the day's track. Taps go through to the bar or the day, so the ends still drag. */}
      {big || timesAbove ? null : bars.map((bar) => {
        const live = drag?.id === bar.id ? drag : null;
        const from = live?.start ?? minutes(bar.start_time);
        const to = live?.end ?? endMinutes(bar);
        const text = `${short(from)}-${short(to)}`;
        const x0 = (pct(from) / 100) * trackW;
        const x1 = (pct(to) / 100) * trackW;
        const room = x1 - x0 - 10; // less the drag handles at each end
        // About 0.6 of the font size a character at weight 600.
        const fits = (t: string, f: number) => t.length * f * 0.62 <= room;
        // The full times always read (critic 11-05: "8:30" alone looks like a shift with no end): inside the bar at
        // 12 px, or 11 px; a shift too short for them has them beside it on the white, on the side with room.
        const shown = text;
        let size = 12;
        let left: number | undefined;
        let beside = false;
        if (trackW) {
          const w = (f: number) => text.length * f * 0.62;
          if (fits(text, 12)) left = x0 + 6;
          else if (fits(text, 11)) { size = 11; left = x0 + 6; }
          else if (fits(text, 10)) { size = 10; left = x0 + 6; }
          else {
            size = 11;
            beside = true;
            left = trackW - x1 >= w(11) + 6 ? x1 + 6 : x0 >= w(11) + 6 ? x0 - w(11) - 6 : Math.max(0, trackW - w(11) - 2);
          }
        }
        return (
          <Box key={`label-${bar.id}`} component="span" data-testid={`bar-label-${bar.id}`} aria-hidden
            sx={{
              position: 'absolute', top: 0, height: barH, lineHeight: `${barH}px`, fontSize: size, fontWeight: 600,
              ...(left == null ? { left: `calc(${pct(from)}% + 6px)` } : { left }),
              whiteSpace: 'nowrap', pointerEvents: 'none', zIndex: 1,
              color: bar.pending ? 'warning.dark' : bar.calledIn ? 'error.dark' : beside ? 'text.secondary' : 'text.primary',
            }}>
            {shown}
          </Box>
        );
      })}
      {bars.filter((bar) => bar.calledIn).map((bar) => (
        <Box key={`called-${bar.id}`} data-testid={`callin-mark-${bar.id}`} aria-label={bar.calledIn}
          sx={{ position: 'absolute', bottom: 0, height: strip + 1, ...place(minutes(bar.start_time), endMinutes(bar)), bgcolor: 'error.main', borderRadius: 99, zIndex: 1 }} />
      ))}
      {actuals.map((t, n) => {
        const from = minutes(t.start);
        const to = t.end ? minutes(t.end) : now ?? from;
        // A normal day is quiet (critic vision letter 11-05): clocked within 10 minutes of a shift's start and end, the
        // line is a whisper; off the plan, it is plain purple.
        const onPlan = bars.some((bar) => Math.abs(minutes(bar.start_time) - from) <= 10
          && (!t.end || Math.abs(endMinutes(bar) - to) <= 10));
        // Hovered at once, it says the clocked times; a taller see-through box around the thin line makes it easy to hit.
        return (
          <Tooltip
            key={`${t.start}-${n}`}
            title={actualText}
            enterDelay={0}
            enterNextDelay={0}
            disableInteractive
            placement="bottom"
          >
            <Box
              data-testid="actual-strip"
              sx={{ position: 'absolute', bottom: -3, height: strip + 7, ...place(from, Math.max(to, from + 5)), zIndex: 1, display: 'flex', alignItems: 'flex-end', pb: '3px' }}
            >
              <Box data-on-plan={onPlan || undefined} sx={{ width: '100%', height: strip, bgcolor: ACTUAL, borderRadius: 99, opacity: onPlan ? 0.22 : 0.85 }} />
            </Box>
          </Tooltip>
        );
      })}
    </Box>
  );
}

/** Hour marks under a timeline: every hour when there is room, else every other one. */
function HourTicks({ span, every = 1 }: { span: [number, number]; every?: number }) {
  const [a, b] = span;
  const hours: number[] = [];
  for (let m = Math.ceil(a / 60) * 60; m <= b; m += 60 * every) hours.push(m);
  return (
    <Box sx={{ position: 'relative', height: 16 }}>
      {hours.map((m) => (
        <Typography key={m} component="span" sx={{
          position: 'absolute', left: `${((m - a) / (b - a)) * 100}%`, transform: 'translateX(-50%)', fontSize: 10,
          color: 'text.secondary', whiteSpace: 'nowrap',
        }}>
          {short(m)}
        </Typography>
      ))}
    </Box>
  );
}

type Target = { person: Person; day: string; shift: ScheduledShift | null };

function ShiftDialog({ target, span, store, actuals, requests, answered, onClose, onSaved }: {
  target: Target | null;
  span: [number, number];
  store?: StoreDay;
  actuals: ActualSpan[];
  /** Their waiting requests touching this day: answer them here. */
  requests: ScheduleRequest[];
  /** Their answered requests on this day: each one's timeline (#181). */
  answered: ScheduleRequest[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const { enqueueSnackbar } = useSnackbar();
  const departments = useQuery({ queryKey: ['departments'], queryFn: async () => (await getDepartments()).data, staleTime: 300_000 });
  const shift = target?.shift ?? null;
  const [dept, setDept] = useState<number | ''>(shift?.department ?? target?.person.department ?? '');
  const [start, setStart] = useState(shift?.start_time ?? '09:00');
  const [end, setEnd] = useState(shift?.end_time ?? '15:00');
  const [note, setNote] = useState(shift?.note ?? '');
  const [callIn, setCallIn] = useState(false);
  const [kind, setKind] = useState<CallIn['kind']>('called_in');
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  if (!target) return null;
  // The enlarged day: the week's timeline, widened to this shift, an hour either side when there is room.
  const valid = Boolean(start && end);
  const big: [number, number] = [
    Math.max(0, Math.min(span[0], valid ? Math.floor(minutes(start) / 60) * 60 : span[0])),
    Math.min(24 * 60, Math.max(span[1], valid ? Math.ceil(endMinutes({ start_time: start, end_time: end }) / 60) * 60 : span[1])),
  ];

  const run = async (work: () => Promise<unknown>, done: string) => {
    setBusy(true);
    try {
      await work();
      enqueueSnackbar(done, { variant: 'success' });
      onSaved();
      onClose();
    } catch (err) {
      enqueueSnackbar(errorText(err, 'Could not save'), { variant: 'error' });
    } finally {
      setBusy(false);
    }
  };
  const save = () => run(
    () => (shift
      ? updateScheduledShift(shift.id, { department: dept === '' ? null : dept, start_time: start, end_time: end, note })
      : createScheduledShift({
        employee: target.person.id, date: target.day, department: dept === '' ? null : dept,
        start_time: start, end_time: end, note,
      })),
    shift ? 'Shift saved' : 'Shift added',
  );
  const saveCallIn = () => run(
    () => recordCallIn({ employee: target.person.id, shift_date: target.day, scheduled_shift: shift?.id ?? null, kind, reason }),
    kind === 'no_show' ? 'No-show recorded' : 'Call-in recorded',
  );

  return (
    <Dialog open onClose={busy ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>
        <StaffLink userId={target.person.id}>{target.person.name}</StaffLink> · {format(parseISO(target.day), 'EEE MMM d')}
      </DialogTitle>
      <DialogContent>
        {!callIn && requests.length ? (
          <Box data-testid="dialog-requests" sx={{ mb: 1, px: 1.5, borderRadius: '8px', border: 1, borderStyle: 'dashed', borderColor: 'info.main', bgcolor: tint('info', 0.05) }}>
            {requests.map((r) => <DecideRow key={r.id} request={r} onDone={() => { onSaved(); onClose(); }} />)}
          </Box>
        ) : null}
        {!callIn && answered.length ? (
          <Box data-testid="dialog-answered" sx={{ mb: 1, px: 1.5, borderRadius: '8px', border: 1, borderColor: 'divider' }}>
            {answered.map((r, i) => (
              <Box key={r.id} sx={i ? { borderTop: 1, borderColor: 'divider' } : undefined}>
                <RequestTimeline request={r} />
              </Box>
            ))}
          </Box>
        ) : null}
        {!callIn ? (
          <Stack spacing={2} sx={{ mt: 0.5 }}>
            {valid ? (
              <Box data-testid="day-editor" sx={{ pt: 2.5, px: 1 }}>
                <Track
                  span={big}
                  store={store}
                  bars={[{ id: shift?.id ?? 0, start_time: start, end_time: end, title: '' }]}
                  actuals={actuals}
                  step={DAY_STEP}
                  height={40}
                  big
                  onCommit={(_bar, s, e) => { setStart(toHHMM(s)); setEnd(toHHMM(e)); }}
                />
                <HourTicks span={big} />
                {actuals.length ? (
                  <Typography variant="caption" color="text.secondary">
                    Clocked {actuals.map((t) => `${clock(t.start)}-${t.end ? clock(t.end) : 'still in'}`).join(', ')}
                  </Typography>
                ) : null}
              </Box>
            ) : null}
            <FormControl fullWidth size="small">
              <InputLabel>Department</InputLabel>
              <Select label="Department" value={dept} onChange={(e) => setDept(String(e.target.value) === '' ? '' : Number(e.target.value))}>
                <MenuItem value="">None</MenuItem>
                {(departments.data ?? []).map((d) => <MenuItem key={d.id} value={d.id}>{d.name}</MenuItem>)}
              </Select>
            </FormControl>
            <Stack direction="row" spacing={1.5}>
              <TextField label="Start" type="time" size="small" value={start} onChange={(e) => setStart(e.target.value)} InputLabelProps={{ shrink: true }} inputProps={{ step: 300 }} fullWidth />
              <TextField label="End" type="time" size="small" value={end} onChange={(e) => setEnd(e.target.value)} InputLabelProps={{ shrink: true }} inputProps={{ step: 300 }} fullWidth />
            </Stack>
            <TextField label="Note (optional)" size="small" value={note} onChange={(e) => setNote(e.target.value)} fullWidth />
          </Stack>
        ) : (
          <Stack spacing={2} sx={{ mt: 0.5 }}>
            {shift ? <Typography variant="body2" color="text.secondary">Shift: {shift.text} {shift.department_name}</Typography> : null}
            <ToggleButtonGroup exclusive size="small" value={kind} onChange={(_e, v) => v && setKind(v)}>
              <ToggleButton value="called_in">Called in</ToggleButton>
              <ToggleButton value="no_show">No call, no show</ToggleButton>
            </ToggleButtonGroup>
            <TextField label="Reason" size="small" value={reason} onChange={(e) => setReason(e.target.value)} fullWidth
              helperText={kind === 'called_in' ? 'Recorded as called now.' : ' '} />
          </Stack>
        )}
      </DialogContent>
      <DialogActions sx={{ flexWrap: 'wrap', gap: 0.5 }}>
        {!callIn && shift ? (
          <Button color="error" disabled={busy} onClick={() => run(() => deleteScheduledShift(shift.id), 'Shift removed')} sx={{ mr: 'auto' }}>
            Remove
          </Button>
        ) : null}
        {!callIn ? (
          <Button disabled={busy} onClick={() => setCallIn(true)}>Record call-in</Button>
        ) : (
          <Button disabled={busy} onClick={() => setCallIn(false)}>Back</Button>
        )}
        <Button disabled={busy} onClick={onClose}>Cancel</Button>
        {!callIn ? (
          <Button variant="contained" disabled={busy || !start || !end} onClick={save}>{shift ? 'Save' : 'Add shift'}</Button>
        ) : (
          <Button variant="contained" color="warning" disabled={busy} onClick={saveCallIn}>Save call-in</Button>
        )}
      </DialogActions>
    </Dialog>
  );
}

/** What every row and cell of the week needs. */
interface Grid {
  week: ScheduleWeek;
  byCell: Map<string, ScheduledShift[]>;
  callIns: Map<string, CallIn[]>;
  actual: Map<string, ActualSpan[]>;
  /** Waiting requests by person and day (a run of days off is on each of its days). */
  requests: Map<string, ScheduleRequest[]>;
  /** Approved and declined requests, the same way (#181): a dot on the day opens their timeline. */
  answered: Map<string, ScheduleRequest[]>;
  /** Staff: open a request's timeline from its dot (managers open the day, which shows it). */
  onOpenRequest: ((request: ScheduleRequest) => void) | null;
  /** Null when the reader cannot change the week. */
  onPick: ((target: Target) => void) | null;
  /** Null when the reader cannot change the week: drag a bar's end to new times. */
  onTimes: ((shift: ScheduledShift, start: number, end: number) => Promise<unknown>) | null;
  todayIdx: number;
  /** 'yyyy-MM-dd'. */
  today: string;
  nowMinutes: number;
  /** One timeline for the week, minutes after midnight. */
  span: [number, number];
  /** Weeks come and go as the days slide: each keeps its own timeline, so no bar moves when another week arrives.
   * Only loaded days are in it. */
  spans: Map<string, [number, number]> | null;
  /** Each person's hours: planned, so far, worked. */
  pace: Map<number, Pace>;
  /** Dragged times not saved yet, by shift id. */
  pending: Map<number, { start_time: string; end_time: string }>;
  /** The days of the week the header names (hours and call-in counts are for it). */
  weekDays: string[];
  /** The desk's rows: the times on their own line (#239). */
  timesAbove: boolean;
}

/** A shift as a bar: unsaved times drawn orange; a call-in keeps the bar and says so on hover. */
function barOf(g: Grid, s: ScheduledShift, calls: CallIn[]): Bar {
  const edit = g.pending.get(s.id);
  const c = calls.find((x) => x.scheduled_shift === s.id) ?? calls[0];
  return {
    id: s.id, start_time: edit?.start_time ?? s.start_time, end_time: edit?.end_time ?? s.end_time,
    title: `${s.text}${s.department_name ? ` ${s.department_name}` : ''}${s.note ? ` · ${s.note}` : ''}`,
    pending: Boolean(edit),
    calledIn: c ? `${c.kind_label}${c.reason ? `: ${c.reason}` : ''}` : undefined,
  };
}

/** Saturday and Sunday (shaded), and Monday (a line before it): the week's anchors (Bill, 2026-11-05). */
const weekday = (day: string) => parseISO(day).getDay();
const isWeekend = (day: string) => weekday(day) === 0 || weekday(day) === 6;

const spanOf = (g: Grid, day: string) => g.spans?.get(day) ?? g.span;

/** One person's day as a timeline, editable for managers. */
function DayTrack({ g, person, day, shifts, height }: { g: Grid; person: Person; day: string; shifts: ScheduledShift[]; height?: number }) {
  const i = g.week.days.indexOf(day);
  const byId = new Map(shifts.map((s) => [s.id, s]));
  const calls = g.callIns.get(`${person.id}:${day}`) ?? [];
  return (
    <Track
      span={spanOf(g, day)}
      store={g.week.store_hours?.[i]}
      bars={shifts.map((s) => barOf(g, s, calls))}
      actuals={g.actual.get(`${person.id}:${day}`) ?? []}
      step={WEEK_STEP}
      height={height ?? (g.timesAbove ? STORE_TRACK : 28)}
      timesAbove={g.timesAbove}
      now={i === g.todayIdx ? g.nowMinutes : undefined}
      onCommit={g.onTimes ? (bar, s, e) => g.onTimes!(byId.get(bar.id)!, s, e) : undefined}
      onOpen={g.onPick ? (bar) => g.onPick!({ person, day, shift: byId.get(bar.id) ?? null }) : undefined}
    />
  );
}

/** Today's column: a bright green line down each side. */
const todayEdge = (g: Grid, i: number) => (i === g.todayIdx
  // '&&' wins over the table's own grey cell borders (critic 11-05: the outline came out grey).
  ? { '&&': { borderLeft: 2, borderLeftStyle: 'solid', borderLeftColor: 'primary.main', borderRight: 2, borderRightStyle: 'solid', borderRightColor: 'primary.main' } }
  : {});

const rowH = (g: Grid) => (g.timesAbove ? STORE_ROW : ROW);

const cellSx = (g: Grid, i: number) => ({
  height: rowH(g),
  px: 0.5,
  py: 0,
  overflow: 'hidden',
  // Only Saturday and Sunday are shaded (the week's anchor); today is a bright outline, never a fill (Bill 11-05).
  bgcolor: isWeekend(g.week.days[i]) ? 'action.hover' : undefined,
  // Thin lines between the days (Bill, 2026-11-05).
  borderLeft: 1, borderLeftColor: 'divider',
  ...todayEdge(g, i),
  // The bar-end grips show on the day under the pointer (lean: no marks on every bar).
  '&:hover [data-grip]::after': { opacity: 0.7 },
  cursor: g.onPick ? 'pointer' : 'default',
  ...(g.onPick ? { '&:hover': { boxShadow: (t: Theme) => `inset 0 0 0 1px ${alpha(t.palette.primary.main, 0.5)}` } } : {}),
});

/** One line, small, regular weight: the call-in label's shape. */
const chipSx = {
  display: 'block', height: 22, lineHeight: '20px', px: 0.75, borderRadius: '6px', fontSize: 12, fontWeight: 400,
  whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', border: 1, maxWidth: '100%', boxSizing: 'border-box',
} as const;

/** A call-in on a day with no shift: red tint, the label, then the struck-through time it was for. */
function CallInChip({ calls, shift }: { calls: CallIn[]; shift: ScheduledShift | undefined }) {
  const c = calls[0];
  const time = shift ? range(shift.start_time, shift.end_time) : c.shift_text.split(' ')[0];
  return (
    <Box
      component="span"
      data-testid="callin-cell"
      title={`${c.kind_label}${c.reason ? `: ${c.reason}` : ''}`}
      sx={{ ...chipSx, bgcolor: tint('error', 0.12), borderColor: tint('error', 0.35), color: 'error.main' }}
    >
      {c.kind_label}
      {time ? <Box component="s" sx={{ color: 'text.secondary', ml: 0.5 }}>{time}</Box> : null}
    </Box>
  );
}

/** A manager's shift note: a small mark in the corner, the note on hover. */
function NoteMark({ note }: { note: string }) {
  return (
    <Box component="span" title={note} aria-label={note}
      sx={{ position: 'absolute', top: 3, right: 3, width: 6, height: 6, borderRadius: '50%', bgcolor: 'warning.main' }} />
  );
}

/** What a tap on a person's day does: a manager opens it; everyone else only reads. */
function tapFor(g: Grid, person: Person, day: string, shifts: ScheduledShift[]): (() => void) | undefined {
  if (g.onPick) return () => g.onPick!({ person, day, shift: shifts[0] ?? null });
  return undefined;
}

/**
 * An answered request on this day (#181): a small dot in the cell's top-left corner, green approved, red declined
 * (absolute, so nothing moves), the answer on hover. A manager's tap opens the day, which shows the timeline; staff
 * tap the dot for it. `right`: the other corner, where the times line has no words (#239).
 */
function AnsweredMark({ requests, onOpen, right = false }: { requests: ScheduleRequest[]; onOpen: ((r: ScheduleRequest) => void) | null; right?: boolean }) {
  const { t, describe } = useRequestCopy();
  const latest = [...requests].sort((a, b) => (b.decided_at ?? '').localeCompare(a.decided_at ?? ''))[0];
  const text = requests.map((r) => `${t(r.status === 'approved' ? 'approved' : 'declined')}: ${describe(r)}${r.decided_by_name ? ` · ${r.decided_by_name}` : ''}`).join('\n');
  return (
    <Tooltip title={<span style={{ whiteSpace: 'pre-line' }}>{text}</span>} enterDelay={0} disableInteractive>
      <Box component="span" data-testid="answered-mark" aria-label={text} role={onOpen ? 'button' : undefined}
        onClick={onOpen ? (e) => { e.stopPropagation(); onOpen(latest); } : undefined}
        sx={{ position: 'absolute', top: 0, ...(right ? { right: 8 } : { left: 0 }), width: 14, height: 14, zIndex: 2, cursor: 'pointer',
          '&::after': { content: '""', position: 'absolute', top: 3, left: 3, width: 7, height: 7, borderRadius: '50%',
            bgcolor: latest.status === 'approved' ? 'success.main' : 'error.main' } }} />
    </Tooltip>
  );
}

/** A waiting request on this day: a dashed blue frame round the cell (nothing inside moves), the ask on hover. */
function RequestMark({ requests }: { requests: ScheduleRequest[] }) {
  const { t, describe } = useRequestCopy();
  const text = requests.map((r) => `${describe(r)}${r.note ? ` · “${r.note}”` : ''}`).join('\n');
  return (
    <Tooltip title={<span style={{ whiteSpace: 'pre-line' }}>{`${t('asked')}: ${text}`}</span>} enterDelay={0} disableInteractive>
      <Box component="span" data-testid="request-mark" aria-label={`${t('asked')}: ${text}`}
        sx={{ position: 'absolute', inset: 2, border: '1.5px dashed', borderColor: 'info.main', borderRadius: '6px', zIndex: 1 }} />
    </Tooltip>
  );
}

function DayCell({ g, person, i }: { g: Grid; person: Person; i: number }) {
  const day = g.week.days[i];
  const shifts = g.byCell.get(`${person.id}:${day}`) ?? [];
  const calls = g.callIns.get(`${person.id}:${day}`) ?? [];
  const hasActual = Boolean(g.actual.get(`${person.id}:${day}`)?.length);
  // Every department draws the day as bars (Dash Updates #74); a called-in shift keeps its bar with a red line under it
  // (Bill, 2026-11-05). Only a call-in with no shift that day shows the small label.
  let body: ReactNode = null;
  if (shifts.length || hasActual) body = <DayTrack g={g} person={person} day={day} shifts={shifts} />;
  else if (calls.length) body = <CallInChip calls={calls} shift={undefined} />;
  const note = shifts.find((s) => s.note)?.note;
  const asked = g.requests.get(`${person.id}:${day}`);
  const answered = g.answered.get(`${person.id}:${day}`);
  const tap = tapFor(g, person, day, shifts);
  return (
    <Box component="td" data-testid={`cell-${person.id}-${day}`} onClick={tap}
      sx={{ ...cellSx(g, i), position: 'relative', cursor: tap ? 'pointer' : 'default' }}>
      {body}
      {note ? <NoteMark note={note} /> : null}
      {asked ? <RequestMark requests={asked} /> : null}
      {answered ? <AnsweredMark requests={answered} onOpen={g.onOpenRequest} right={g.timesAbove} /> : null}
    </Box>
  );
}

/** A section's shifts on one day, minus anyone who called in: who counts toward its coverage. */
function sectionShifts(g: Grid, section: Section, day: string): ScheduledShift[] {
  return g.week.shifts.filter((s) => s.date === day
    && (section.fixed ? !s.flexible : String(s.department ?? 'none') === section.key)
    && !(g.callIns.get(`${s.employee}:${day}`)?.length))
    // Unsaved times count, so coverage shows what Save will do (critic 11-05).
    .map((s) => ({ ...s, ...(g.pending.get(s.id) ?? {}) }));
}

/** One day's coverage: the head count as a strip, then a few words. Fixed departments flag gaps and single cover. */
function CoverageCell({ g, section, day, i, wide }: { g: Grid; section: Section; day: string; i: number; wide?: boolean }) {
  const { tr } = useCopy();
  const [a, b] = spanOf(g, day);
  const pos = (m: number) => `${((Math.min(Math.max(m, a), b) - a) / (b - a)) * 100}%`;
  const cov = sectionCoverage(sectionShifts(g, section, day), g.week.store_hours?.[i], section.fixed);
  // Every day draws the same full-width strip on the bars' timeline, grey where nobody is on, and one line of words
  // under it, so the band never has a blank day and every day lines up (Bill, 2026-11-05).
  const strip = (children?: ReactNode) => (
    <Box sx={{ position: 'relative', height: 5, borderRadius: 99, overflow: 'hidden', bgcolor: 'action.selected' }}>{children}</Box>
  );
  const words = (text: string, color: string) => (
    <Typography component="div" noWrap sx={{ fontSize: wide ? 12 : 11, lineHeight: '14px', mt: '3px', color }}>{text}</Typography>
  );
  if (!cov.window) {
    const quiet = g.week.store_hours?.[i]?.open === false ? tr('closed') : tr('nobody');
    return (
      <Box data-testid={`coverage-${section.key}-${day}`} aria-label={quiet} title={quiet}>
        {strip()}
        {words(quiet, 'text.disabled')}
      </Box>
    );
  }
  const sum = summarize(cov.segments);
  let text: string;
  // Only a thin spot on the floor is written out (Bill, 2026-11-05: lean); every other count is the strip, in words
  // on hover.
  let flag = '';
  let color = 'text.secondary';
  if (cov.flagged && (sum.gaps.length || sum.singles.length)) {
    // The worst stretch first by its times, then every other thin spot as "+N more"; the hover lists them all.
    const list = [...sum.gaps, ...sum.singles];
    const extra = list.length - 1;
    text = `${tr(sum.gaps.length ? 'gap' : 'single')} ${short(list[0].from)}-${short(list[0].to)}${extra ? ` +${extra}` : ''}`;
    flag = text;
    color = sum.gaps.length ? 'error.main' : 'warning.main';
  } else if (cov.flagged) {
    text = `${Math.min(...cov.segments.map((s) => s.count))}+ ${tr('on')} ${short(cov.window[0])}-${short(cov.window[1])}`;
  } else {
    // A count that changes over the span says its range ("2-3 on 9-5"), so it is true for all of it.
    const low = Math.min(...cov.segments.filter((x) => x.count > 0).map((x) => x.count));
    text = `${low < sum.peak ? `${low}-${sum.peak}` : sum.peak} ${tr('on')} ${short(cov.window[0])}-${short(cov.window[1])}`;
  }
  const shade = (n: number) => (cov.flagged
    ? (n === 0 ? tint('error', 0.55) : n === 1 ? tint('warning', 0.5) : tint('success', 0.3))
    : (n === 0 ? 'transparent' : tint('success', Math.min(0.15 + 0.07 * n, 0.4))));
  const detail = `${text} · ${cov.segments.map((s) => `${short(s.from)}-${short(s.to)}: ${s.count}`).join(' · ')}`;
  return (
    <Box data-testid={`coverage-${section.key}-${day}`} aria-label={text} title={detail}>
      {strip(cov.segments.map((s) => (
        <Box key={s.from} sx={{ position: 'absolute', top: 0, bottom: 0, left: pos(s.from), right: `calc(100% - ${pos(s.to)})`, bgcolor: shade(s.count) }} />
      )))}
      {/* Words only when the day is short (a normal day is the strip alone; the hover says the count). */}
      {flag ? words(flag, color) : null}
    </Box>
  );
}

const hrs = (n: number) => String(Math.round(n * 10) / 10);

/**
 * Hours (Bill, 2026-11-05): Worked so far | Due (scheduled up to now) | Week (scheduled in all); Worked is green on
 * track and amber when off by more than half an hour. The hover says it in full.
 */
function HoursText({ g, person, narrow = false }: { g: Grid; person: Person; narrow?: boolean }) {
  const { tr } = useCopy();
  const p = g.pace.get(person.id) ?? hoursPace([], person.actual_hours, g.today, g.nowMinutes);
  const off = p.delta != null && Math.abs(p.delta) > ON_TRACK;
  const tip = p.delta == null
    ? (p.planned ? `${hrs(p.planned)} h ${tr('planned')}` : '')
    : `${hrs(p.planned)} h ${tr('planned')}. ${tr('worked')} ${hrs(p.worked ?? 0)} ${tr('of')} ${hrs(p.toDate)} h ${tr('soFar')}: ${off ? `${hrs(Math.abs(p.delta))} h ${tr(p.delta > 0 ? 'ahead' : 'behind')}` : tr('onTrack')}. ${tr('paceFor')} ${hrs(p.pace ?? 0)} h.`;
  // Nobody scheduled and nothing worked: the cell stays empty.
  if (!p.planned && p.delta == null) return null;
  // Worked (green on track, amber off), Due by now and the Week's plan, as three labelled columns on desk and phone.
  return (
    <Tooltip title={tip} placement="top" disableInteractive>
      <Box data-testid={`hours-${person.id}`} aria-label={tip}
        sx={{ display: 'grid', gridTemplateColumns: HCOLS, columnGap: '4px', alignItems: 'baseline', textAlign: 'right', fontSize: narrow ? 11.5 : 13, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' }}>
        <Box component="span" data-testid={`so-far-${person.id}`} sx={{ fontWeight: 700, color: p.delta == null ? 'text.disabled' : off ? 'warning.main' : 'success.main' }}>
          {p.delta == null ? '-' : hrs(p.worked ?? 0)}
        </Box>
        <Box component="span" sx={{ color: 'text.secondary' }}>{p.delta == null ? '-' : hrs(p.toDate)}</Box>
        <Box component="span" sx={{ color: 'text.primary' }}>{hrs(p.planned)}</Box>
      </Box>
    </Tooltip>
  );
}

/** Managers: call-ins in the last 30 days, a small red count beside the name; the 30 / 90-day counts on hover. */
function CallInsBadge({ person }: { person: Person }) {
  const counts = person.call_ins;
  if (!counts?.d30) return null;
  const text = `${counts.d30} call-in${counts.d30 === 1 ? '' : 's'} in 30 days (${counts.d90} in 90, ${counts.no_show_90} no-show${counts.no_show_90 === 1 ? '' : 's'})`;
  return (
    <Tooltip title={text}>
      <Box component="span" data-testid={`callins-${person.id}`} aria-label={text}
        sx={{
          flexShrink: 0, minWidth: 16, height: 16, px: '4px', borderRadius: 99, fontSize: 10, fontWeight: 700, lineHeight: '16px',
          textAlign: 'center', color: counts.d30 >= 2 ? 'error.main' : 'text.secondary',
          bgcolor: counts.d30 >= 2 ? tint('error', 0.12) : 'action.selected',
        }}>
        {counts.d30}
      </Box>
    </Tooltip>
  );
}

/** A section's name, head count and the collapse arrow (every section collapses). */
function SectionTitle({ section, collapsed, onToggle }: { section: Section; collapsed: boolean; onToggle: () => void }) {
  const { tr } = useCopy();
  return (
    <Stack direction="row" alignItems="center" spacing={0.5} sx={{ minWidth: 0 }}>
      <IconButton size="small" aria-label={`${collapsed ? tr('show') : tr('hide')} ${section.name || tr('noDept')}`} aria-expanded={!collapsed} onClick={onToggle} sx={{ ml: -0.5, p: 0.25 }}>
        <ExpandMoreRounded fontSize="small" sx={{ transform: collapsed ? 'rotate(-90deg)' : 'none', transition: 'transform .15s' }} />
      </IconButton>
      <Typography fontWeight={800} noWrap sx={{ fontSize: 14 }}>{section.name || tr('noDept')}</Typography>
      <Typography variant="caption" color="text.secondary" noWrap>{section.people.length}</Typography>
    </Stack>
  );
}

/** The name cell: status dot, name and (managers) the call-in count. */
function NameCell({ g, person, compact = false }: { g: Grid; person: Person; compact?: boolean }) {
  // The phone: first name and last initial ("Carrie R."), so two people with one last name stay apart.
  const parts = person.name.trim().split(/\s+/);
  const name = compact && parts.length > 1 ? `${parts[0]} ${parts[parts.length - 1][0]}.` : person.name;
  return (
    <Stack direction="row" alignItems="center" spacing={0.75} sx={{ minWidth: 0 }}>
      <NowDot state={g.week.now?.[String(person.id)]} />
      <Typography variant="body2" fontWeight={600} noWrap title={person.name} sx={{ fontSize: 13, minWidth: 0 }}><StaffLink userId={person.id}>{name}</StaffLink></Typography>
      <CallInsBadge person={person} />
    </Stack>
  );
}

/** The Worked / plan column: a muted band with its own edges, like a data table column (Bill, 2026-11-05). */
const hoursCol = {
  bgcolor: 'background.paper',
  backgroundImage: (t: Theme) => `linear-gradient(${t.palette.action.hover}, ${t.palette.action.hover})`,
  borderLeft: 1, borderRight: 1, borderLeftColor: 'divider', borderRightColor: 'divider',
} as const;

/** A tint laid over the paper, so a sticky cell stays opaque while the days slide under it. */
const solidTint = (key: 'primary' | 'success', a: number) => ({
  bgcolor: 'background.paper',
  backgroundImage: (t: Theme) => `linear-gradient(${alpha(t.palette[key].main, a)}, ${alpha(t.palette[key].main, a)})`,
});

/** How wide the columns are. `pad`: the strip's days left and right of the ones drawn, in pixels. */
interface Cols { dayW: number; nameW: number; pad: [number, number] }

const gridWidth = (g: Grid, { dayW, nameW, pad }: Cols) => nameW + HOURS_W + pad[0] + dayW * g.week.days.length + pad[1];

function WeekCols({ g, dayW, nameW, pad }: { g: Grid } & Cols) {
  return (
    <colgroup>
      <col style={{ width: nameW }} />
      <col style={{ width: HOURS_W }} />
      <col style={{ width: pad[0] }} />
      {g.week.days.map((d) => <col key={d} data-testid="day-col" style={{ width: dayW }} />)}
      <col style={{ width: pad[1] }} />
    </colgroup>
  );
}

/**
 * The day names, once, at the top (Bill, 2026-11-05): they stay in view as the page scrolls down and slide with the
 * days. The arrows here step one day; the week arrows up top land on a Monday.
 */
function DayHeader({ g, onDay, ...cols }: { g: Grid; onDay: (step: number) => void } & Cols) {
  const { tr, day: dayName } = useCopy();
  return (
    // The week grid is a desk view (the phone has PhoneDay): the kit's tables-to-cards leaves it alone (eco-no-stack).
    <Box component="table" className="eco-no-stack" data-testid="schedule-head" sx={{ width: gridWidth(g, cols), tableLayout: 'fixed', borderCollapse: 'separate', borderSpacing: 0 }}>
      <WeekCols g={g} {...cols} />
      <thead>
        <Box component="tr" sx={{ '& th': { height: 32, borderBottom: 1, borderColor: 'divider', bgcolor: 'background.paper' } }}>
          <Box component="th" sx={{ position: 'sticky', left: 0, zIndex: 2, textAlign: 'left', pl: 0.5 }}>
            <IconButton size="small" aria-label={tr('prevDay')} onClick={() => onDay(-1)} sx={{ p: 0.5 }}><ChevronLeftRounded /></IconButton>
            <IconButton size="small" aria-label={tr('nextDay')} onClick={() => onDay(1)} sx={{ p: 0.5 }}><ChevronRightRounded /></IconButton>
          </Box>
          <Box component="th" sx={{ position: 'sticky', left: cols.nameW, zIndex: 2, textAlign: 'right', pr: 1, fontSize: 11, fontWeight: 400, color: 'text.secondary', ...hoursCol }}>
            <Tooltip title={tr('hoursTip')}>
              <Box sx={{ display: 'grid', gridTemplateColumns: HCOLS, textAlign: 'right', fontSize: 11, fontWeight: 600 }}>
                <span>{tr('colWorked')}</span><span>{tr('colDue')}</span><span>{tr('colWeek')}</span>
              </Box>
            </Tooltip>
          </Box>
          <th aria-hidden />
          {g.week.days.map((d, i) => (
            <Box component="th" key={d} sx={{
              textAlign: 'left', px: 0.75, fontSize: 12, whiteSpace: 'nowrap', borderLeft: 1, borderLeftColor: 'divider',
              fontWeight: 500, color: 'text.secondary',
              ...(isWeekend(d) ? { bgcolor: 'action.hover' } : {}),
              ...todayEdge(g, i),
            }}>
              {i === g.todayIdx ? (
                // Today: the day itself in a green pill.
                <Box component="span" sx={{ px: 0.75, py: '2px', borderRadius: 99, bgcolor: 'primary.main', color: 'primary.contrastText', fontWeight: 800 }}>
                  {dayName(d, 'EEE d')}
                </Box>
              ) : dayName(d, 'EEE d')}
            </Box>
          ))}
          <th aria-hidden />
        </Box>
      </thead>
    </Box>
  );
}

/**
 * The desk week (Bill, 2026-11-05: lean): one table for every department, each a shaded title band across the
 * whole width, its people and one coverage line; thin lines between the days.
 */
function WeekTable({ g, sections, collapsed, onToggle, ...cols }: {
  g: Grid; sections: Section[]; collapsed: Record<string, boolean>; onToggle: (key: string) => void;
} & Cols) {
  const sticky = (left: number, z = 1) => ({ position: 'sticky', left, zIndex: z, bgcolor: 'background.paper' } as const);
  return (
    <Box component="table" className="eco-no-stack" data-testid="schedule-grid" sx={{
      width: gridWidth(g, cols), tableLayout: 'fixed', borderCollapse: 'separate', borderSpacing: 0,
      '& td': { borderBottom: 1, borderColor: 'divider', verticalAlign: 'middle' },
    }}>
      <WeekCols g={g} {...cols} />
      {sections.map((section) => {
        const shut = Boolean(collapsed[section.key]);
        return (
          <tbody key={section.key}>
            <tr data-testid={`section-${section.key}`}>
              <Box component="td" colSpan={2} sx={{ height: 32, px: 1, position: 'sticky', left: 0, zIndex: 6, ...solidTint('primary', 0.08) }}>
                <SectionTitle section={section} collapsed={shut} onToggle={() => onToggle(section.key)} />
              </Box>
              {/* Coverage lives in the band (critic 11-05): the strip, and words only when a day is short. */}
              <Box component="td" aria-hidden sx={solidTint('primary', 0.08)} />
              {g.week.days.map((day, i) => (
                <Box component="td" key={day} sx={{ ...solidTint('primary', 0.08), borderLeft: 1, borderLeftColor: 'divider', ...todayEdge(g, i), px: 0.5, verticalAlign: 'middle' }}>
                  {g.spans && !g.spans.has(day) ? null : <CoverageCell g={g} section={section} day={day} i={i} />}
                </Box>
              ))}
              <Box component="td" aria-hidden sx={solidTint('primary', 0.08)} />
            </tr>
            {shut ? null : section.people.map((person) => (
              <tr key={person.id} data-testid={`schedule-row-${person.id}`}>
                <Box component="td" sx={{ height: rowH(g), px: 1, overflow: 'hidden', ...sticky(0, 6) }}>
                  <NameCell g={g} person={person} />
                </Box>
                <Box component="td" sx={{ height: rowH(g), textAlign: 'right', pr: 1, ...sticky(cols.nameW, 6), ...hoursCol }}>
                  <HoursText g={g} person={person} />
                </Box>
                <td aria-hidden />
                {g.week.days.map((d, i) => <DayCell key={d} g={g} person={person} i={i} />)}
                <td aria-hidden />
              </tr>
            ))}
          </tbody>
        );
      })}
    </Box>
  );
}

/** The phone: one day at a time, everyone's bars across the screen, a section each (Bill, Dash Updates #57). */
function PhoneDay({ g, sections, day, onDay, collapsed, onToggle }: {
  g: Grid;
  sections: Section[];
  day: string;
  onDay: (day: string) => void;
  collapsed: Record<string, boolean>;
  onToggle: (key: string) => void;
}) {
  const { tr, day: dayName } = useCopy();
  const i = g.week.days.indexOf(day);
  return (
    <Box data-testid="schedule-phone">
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 0.5, mb: 1.5 }}>
        {g.week.days.map((d, n) => (
          <Button key={d} size="small" variant={d === day ? 'contained' : 'outlined'} onClick={() => onDay(d)}
            sx={{
              minWidth: 0, px: 0, flexDirection: 'column', lineHeight: 1.2, borderColor: n === g.todayIdx && d !== day ? 'primary.main' : undefined,
              ...(isWeekend(d) && d !== day ? { bgcolor: 'action.hover' } : {}),
            }}>
            <span>{dayName(d, 'EEE')}</span>
            <span>{format(parseISO(d), 'd')}</span>
          </Button>
        ))}
      </Box>
      {/* The hour marks and the hours label once, above every department. */}
      <Box sx={{ display: 'grid', gridTemplateColumns: '100px 1fr 94px', columnGap: 1, px: 1, mb: 0.5 }}>
        <span />
        <HourTicks span={g.span} every={2} />
        <Box sx={{ display: 'grid', gridTemplateColumns: HCOLS, columnGap: '4px', textAlign: 'right', fontSize: 10, lineHeight: '16px', color: 'text.secondary' }}>
          <span>{tr('colWorked')}</span><span>{tr('colDue')}</span><span>{tr('colWeek')}</span>
        </Box>
      </Box>
      {sections.map((section) => {
        const shut = Boolean(collapsed[section.key]);
        return (
          <Box key={section.key} data-testid={`section-${section.key}`}
            sx={{ mb: 1.5, border: 1, borderColor: 'divider', borderRadius: '12px', bgcolor: 'background.paper', overflow: 'hidden' }}>
            {/* The department's band, as on a desk: its name, then its coverage that day. */}
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, height: 36, px: 1, ...solidTint('primary', 0.08) }}>
              <Box sx={{ flexShrink: 0 }}><SectionTitle section={section} collapsed={shut} onToggle={() => onToggle(section.key)} /></Box>
              <Box sx={{ flex: 1, minWidth: 0 }}><CoverageCell g={g} section={section} day={day} i={i} wide /></Box>
            </Box>
            {shut ? null : (
              <>
                {section.people.map((person) => {
                  const shifts = g.byCell.get(`${person.id}:${day}`) ?? [];
                  const calls = g.callIns.get(`${person.id}:${day}`) ?? [];
                  const asked = g.requests.get(`${person.id}:${day}`);
                  const answered = g.answered.get(`${person.id}:${day}`);
                  const tap = tapFor(g, person, day, shifts);
                  return (
                    <Box key={person.id} data-testid={`schedule-card-${person.id}`} onClick={tap}
                      sx={{ display: 'grid', gridTemplateColumns: '100px 1fr 94px', alignItems: 'center', columnGap: 1, height: ROW, px: 1, borderTop: 1, borderColor: 'divider', cursor: tap ? 'pointer' : 'default', position: 'relative' }}>
                      {asked ? <RequestMark requests={asked} /> : null}
                      {answered ? <AnsweredMark requests={answered} onOpen={g.onOpenRequest} /> : null}
                      <Box sx={{ minWidth: 0, pr: 0.5 }}><NameCell g={g} person={person} compact /></Box>
                      <Box sx={{ minWidth: 0 }}>
                        {shifts.length || g.actual.get(`${person.id}:${day}`)?.length
                          ? <DayTrack g={g} person={person} day={day} shifts={shifts} />
                          : calls.length ? <CallInChip calls={calls} shift={undefined} /> : null}
                      </Box>
                      <Box sx={{ textAlign: 'right' }}><HoursText g={g} person={person} narrow /></Box>
                    </Box>
                  );
                })}
              </>
            )}
          </Box>
        );
      })}
    </Box>
  );
}

/** The word a manager types before a week is cleared. */
const CLEAR_WORD = 'clear';

/** Clear week (Dash Updates #74): says what goes and what stays, and clears only once the word is typed. */
function ClearWeekDialog({ start, count, onClose, onCleared }: { start: string; count: number; onClose: () => void; onCleared: () => void }) {
  const { enqueueSnackbar } = useSnackbar();
  const [typed, setTyped] = useState('');
  const [busy, setBusy] = useState(false);
  const ready = typed.trim().toLowerCase() === CLEAR_WORD;
  const clear = async () => {
    setBusy(true);
    try {
      const { data } = await clearScheduleWeek(start);
      enqueueSnackbar(`${data.cleared} shift${data.cleared === 1 ? '' : 's'} cleared from ${weekLabel(start)}`, { variant: 'success' });
      onCleared();
      onClose();
    } catch (err) {
      enqueueSnackbar(errorText(err, 'Could not clear the week'), { variant: 'error' });
    } finally {
      setBusy(false);
    }
  };
  return (
    <Dialog open onClose={busy ? undefined : onClose} maxWidth="xs" fullWidth>
      <DialogTitle>Clear {weekLabel(start)}?</DialogTitle>
      <DialogContent>
        <Typography variant="body2" sx={{ mb: 2 }}>
          This removes all {count} shift{count === 1 ? '' : 's'} on the week. Call-ins, requests and clock times stay.
        </Typography>
        <Typography variant="body2" sx={{ mb: 1 }}>
          Type <Box component="b" sx={{ fontWeight: 800 }}>{CLEAR_WORD}</Box> to confirm.
        </Typography>
        <TextField
          autoFocus
          fullWidth
          size="small"
          placeholder={CLEAR_WORD}
          value={typed}
          onChange={(e) => setTyped(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && ready && !busy) clear(); }}
          inputProps={{ 'data-testid': 'clear-week-confirm', autoComplete: 'off' }}
        />
      </DialogContent>
      <DialogActions>
        <Button disabled={busy} onClick={onClose}>Cancel</Button>
        <Button variant="contained" color="error" disabled={!ready || busy} onClick={clear}>Clear week</Button>
      </DialogActions>
    </Dialog>
  );
}

const COLLAPSE_KEY = 'schedule.collapsed';

function readCollapsed(): Record<string, boolean> {
  try {
    return JSON.parse(localStorage.getItem(COLLAPSE_KEY) || '{}') as Record<string, boolean>;
  } catch {
    return {};
  }
}

type Pending = Map<number, { start_time: string; end_time: string }>;

/** Everything the rows need, for the days shown; hours come from `paceWeek` (the week the header names). */
function buildGrid(week: ScheduleWeek, paceWeek: ScheduleWeek, o: {
  canEdit: boolean; timesAbove: boolean; today: string; nowMinutes: number; pending: Pending;
  onPick: (target: Target) => void; onTimes: Grid['onTimes'];
  onOpenRequest: (request: ScheduleRequest) => void;
}): Grid {
  const group = <T,>(rows: T[], key: (r: T) => string) => {
    const map = new Map<string, T[]>();
    for (const r of rows) map.set(key(r), [...(map.get(key(r)) ?? []), r]);
    return map;
  };
  // A request sits on each of its days shown: waiting ones as a frame, answered ones as a dot (#181).
  const asked = new Map<string, ScheduleRequest[]>();
  const answered = new Map<string, ScheduleRequest[]>();
  for (const r of week.requests ?? []) {
    const into = r.status === 'pending' ? asked : r.status === 'approved' || r.status === 'declined' ? answered : null;
    if (!into) continue;
    for (const d of week.days) {
      if (d >= r.date && d <= r.end_date) into.set(`${r.employee}:${d}`, [...(into.get(`${r.employee}:${d}`) ?? []), r]);
    }
  }
  return {
    week,
    weekDays: paceWeek.days,
    timesAbove: o.timesAbove,
    byCell: group(week.shifts, (s) => `${s.employee}:${s.date}`),
    requests: asked,
    answered,
    onOpenRequest: o.canEdit ? null : o.onOpenRequest,
    callIns: group(week.call_ins, (c) => `${c.employee}:${c.shift_date}`),
    actual: group(week.actual ?? [], (t) => `${t.employee}:${t.date}`),
    onPick: o.canEdit ? o.onPick : null,
    onTimes: o.canEdit ? o.onTimes : null,
    todayIdx: week.days.indexOf(o.today),
    today: o.today,
    nowMinutes: o.nowMinutes,
    pending: o.pending,
    // Hours count unsaved times too, so a manager sees what Save will do.
    pace: new Map(paceWeek.people.map((p) => [p.id, hoursPace(
      paceWeek.shifts.filter((s) => s.employee === p.id).map((s) => {
        const edit = o.pending.get(s.id);
        return edit ? { ...s, ...edit, hours: (endMinutes(edit) - minutes(edit.start_time)) / 60 } : s;
      }),
      p.actual_hours, o.today, o.nowMinutes,
    )])),
    // Store hours widened to the shifts only, so the bars get the room; a clock line outside them is cut at the edge.
    span: timelineWindow(week.store_hours ?? [], week.shifts),
    spans: null,
  };
}

/** Unsaved drags: a bar at the bottom says how many, and nothing is saved until Save (Bill, 2026-11-05). */
function SaveBar({ count, busy, onSave, onCancel }: { count: number; busy: boolean; onSave: () => void; onCancel: () => void }) {
  return (
    <Box data-testid="save-bar" sx={{
      position: 'fixed', left: '50%', bottom: 20, transform: 'translateX(-50%)', zIndex: 1200,
      display: 'flex', alignItems: 'center', gap: 1.5, px: 2, py: 1, borderRadius: '12px',
      bgcolor: 'background.paper', border: 2, borderColor: 'warning.main', boxShadow: 6,
    }}>
      <Typography variant="body2" fontWeight={700} sx={{ color: 'warning.dark', whiteSpace: 'nowrap' }}>
        {count} change{count === 1 ? '' : 's'} not saved
      </Typography>
      <Button size="small" disabled={busy} onClick={onCancel}>Cancel</Button>
      <Button size="small" variant="contained" color="warning" disabled={busy} onClick={onSave}>Save</Button>
    </Box>
  );
}

const mondayOf = (day: string) => fmt(startOfWeek(parseISO(day), { weekStartsOn: 1 }));
const plus = (day: string, n: number) => fmt(addDays(parseISO(day), n));
const daysBetween = (from: string, to: string) => differenceInCalendarDays(parseISO(to), parseISO(from));
const slideTo = (el: HTMLElement, left: number) => {
  if (typeof el.scrollTo === 'function') el.scrollTo({ left, behavior: 'smooth' });
  else el.scrollLeft = left;
};

/** The days drawn, as one week-shaped object; a week not loaded yet is there with nothing on its days. `home` (this
 * week) gives the people, and who is on right now while it is drawn. */
function stripWeek(days: string[], home: ScheduleWeek, loaded: Map<string, ScheduleWeek>): ScheduleWeek {
  const weeks = [...loaded.values()];
  const seen = new Set<number>();
  return {
    ...home,
    start: days[0],
    end: days[days.length - 1],
    days,
    now: loaded.has(home.start) ? home.now : {},
    store_hours: days.map((d) => {
      const w = loaded.get(mondayOf(d));
      return w?.store_hours?.[w.days.indexOf(d)] ?? { date: d, open: true, start: '09:00', end: '18:00' };
    }),
    shifts: weeks.flatMap((w) => w.shifts),
    call_ins: weeks.flatMap((w) => w.call_ins),
    actual: weeks.flatMap((w) => w.actual ?? []),
    requests: weeks.flatMap((w) => w.requests ?? []).filter((r) => !seen.has(r.id) && Boolean(seen.add(r.id))),
  };
}

/**
 * The desk's strip of days, with no end: STORE_SIDE weeks either side of `base`, only the weeks round the view drawn.
 * When a scroll ends near an edge (or the wheel nears one) the strip is laid out round the week in view and the scroll
 * position moved by the same amount, so nothing moves on screen and there is always room both ways. It opens on Monday
 * to Sunday; `left`, the first day in view, decides the week the label, the hours and the week tools are for.
 * The grid scrolls in its own box (names and hours hold still on the left, the day names on top), so the buttons and
 * both scrollbars are always in reach. A phone has one week and no strip: `goTo` just shows that week.
 */
function useDayStrip(wide: boolean, ready: boolean, thisMonday: string) {
  const [base, setBase] = useState(thisMonday);
  const [left, setLeft] = useState(thisMonday);
  const [{ dayW, nameW }, setFit] = useState(() => storeFit(STORE_MIN_W));
  const scroller = useRef<HTMLDivElement>(null);
  const origin = plus(base, -STORE_SIDE * 7);
  // What the scroll handlers read: always the latest.
  const live = useRef({ origin, dayW, nameW, left });
  live.current = { origin, dayW, nameW, left };

  // The week before the view to the week after it.
  const firstWeek = Math.max(0, Math.floor(daysBetween(origin, left) / 7) - 1);
  const drawn = wide
    ? [0, 1, 2, 3].map((n) => plus(origin, (firstWeek + n) * 7)).filter((m) => daysBetween(origin, m) < STORE_DAYS)
    : [mondayOf(left)];

  /** Lay the strip out round `day`'s week and stand at `day` (`part`: a fraction of a day past it). */
  const standAt = (day: string, part = 0) => {
    const monday = mondayOf(day);
    flushSync(() => { setBase(monday); setLeft(day); });
    const el = scroller.current;
    if (el) el.scrollLeft = (STORE_SIDE * 7 + daysBetween(monday, day) + part) * live.current.dayW;
  };
  /** Slide to a day; a far one is simply there. */
  const goTo = (day: string) => {
    const el = scroller.current;
    const idx = daysBetween(live.current.origin, day);
    if (!el || Math.abs(daysBetween(live.current.left, day)) > 14 || idx < 14 || idx > STORE_DAYS - 28) standAt(day);
    else slideTo(el, idx * live.current.dayW);
  };

  // Seven days across, measured before anything is drawn; the first day in view stays first when the width changes.
  useLayoutEffect(() => {
    const el = scroller.current;
    if (!el) return undefined;
    const measure = () => {
      if (!el.clientWidth) return;
      setFit((prev) => {
        const next = storeFit(el.clientWidth);
        return next.dayW === prev.dayW && next.nameW === prev.nameW ? prev : next;
      });
    };
    measure();
    if (typeof ResizeObserver === 'undefined') return undefined;
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, [wide, ready]);
  useLayoutEffect(() => {
    const el = scroller.current;
    if (el) el.scrollLeft = daysBetween(live.current.origin, live.current.left) * dayW;
  }, [wide, ready, dayW]);

  useEffect(() => {
    const el = scroller.current;
    if (!el) return undefined;
    let target: string | null = null;
    let sum = 0;
    let lastTick = 0;
    let settle: ReturnType<typeof setTimeout> | undefined;
    let idle: ReturnType<typeof setTimeout> | undefined;
    const position = () => el.scrollLeft / live.current.dayW;
    // A scroll is over (the scrollbar let go too): rest on a whole day, with room both ways again.
    const rest = () => {
      const idx = Math.round(position());
      const day = plus(live.current.origin, idx);
      target = null;
      if (idx < 28 || idx > STORE_DAYS - 42) standAt(day);
      else if (Math.abs(position() - idx) * live.current.dayW > 1) slideTo(el, idx * live.current.dayW);
    };
    const hasScrollEnd = 'onscrollend' in window;
    const onScroll = () => {
      const day = plus(live.current.origin, Math.round(position()));
      if (day !== live.current.left) setLeft(day);
      if (!hasScrollEnd) {
        clearTimeout(idle);
        idle = setTimeout(rest, 400);
      }
    };
    // The wheel over the days moves the days, one a notch (Bill, 2026-11-05); over the names and hours, up and down.
    const onWheel = (e: WheelEvent) => {
      const dx = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
      if (!dx || e.ctrlKey) return;
      if (e.clientX < el.getBoundingClientRect().left + live.current.nameW + HOURS_W) return;
      e.preventDefault();
      const nowMs = Date.now();
      if (nowMs - lastTick > 300) sum = 0; // a new gesture
      sum += dx;
      // A mouse notch (about 100 px) is one day at once; a trackpad's small steps add up to one day, then wait.
      if (Math.abs(sum) < 40 || nowMs - lastTick < 120) return;
      const from = target ?? plus(live.current.origin, Math.round(position()));
      target = plus(from, Math.sign(dx));
      sum = 0;
      lastTick = nowMs;
      const idx = daysBetween(live.current.origin, target);
      if (idx < 14 || idx > STORE_DAYS - 28) {
        const whole = Math.floor(position());
        standAt(plus(live.current.origin, whole), position() - whole);
      }
      slideTo(el, daysBetween(live.current.origin, target) * live.current.dayW);
      clearTimeout(settle);
      settle = setTimeout(() => { target = null; }, 500);
    };
    el.addEventListener('scroll', onScroll, { passive: true });
    if (hasScrollEnd) el.addEventListener('scrollend', rest);
    el.addEventListener('wheel', onWheel, { passive: false });
    return () => {
      el.removeEventListener('scroll', onScroll);
      el.removeEventListener('scrollend', rest);
      el.removeEventListener('wheel', onWheel);
      clearTimeout(settle);
      clearTimeout(idle);
    };
    // The handlers read `live`; only the scroller coming up matters.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [wide, ready]);

  const before = daysBetween(origin, drawn[0]);
  const cols: Cols = { dayW, nameW, pad: [before * dayW, (STORE_DAYS - before - drawn.length * 7) * dayW] };
  return { left, goTo, drawn, scroller, cols };
}

/**
 * The schedule, at /people/schedule for every staff login (#239). Whoever the API says can edit (`can_edit`: the owner
 * and the schedule's managers) builds the week; everyone else reads the same page and asks for changes on TimeClock.
 */
export default function SchedulePage() {
  const { enqueueSnackbar } = useSnackbar();
  const queryClient = useQueryClient();
  const wide = useMediaQuery(useTheme().breakpoints.up('md'));
  const { tr } = useCopy();
  const { t: rt } = useRequestCopy();
  const meId = useMeId();
  const now = new Date();
  const today = fmt(now);
  const nowMinutes = now.getHours() * 60 + now.getMinutes();
  const thisMonday = mondayOf(today);
  const [target, setTarget] = useState<Target | null>(null);
  const [phoneDay, setPhoneDay] = useState<string | null>(null);
  const [ask, setAsk] = useState<AskStart | null>(null);
  const [showRequests, setShowRequests] = useState(false);
  const [timeline, setTimeline] = useState<ScheduleRequest | null>(null);
  const [clearing, setClearing] = useState(false);
  const [tools, setTools] = useState<HTMLElement | null>(null);
  const [collapsed, setCollapsed] = useState<Record<string, boolean>>(readCollapsed);
  const [pending, setPending] = useState<Pending>(() => new Map());
  const [saving, setSaving] = useState(false);
  const [ready, setReady] = useState(false);
  const { left, goTo, drawn, scroller, cols } = useDayStrip(wide, ready, thisMonday);
  const shownStart = mondayOf(left);

  // This week too, wherever the view is: the people, the rights and who is on right now come from it.
  const mondays = drawn.includes(thisMonday) ? drawn : [...drawn, thisMonday];
  const queries = useQueries({
    queries: mondays.map((m) => ({
      queryKey: ['scheduleWeek', m],
      queryFn: async () => (await getScheduleWeek(m)).data,
      staleTime: 30_000,
      // Every minute for what is in view (and this week), so "right now" stays right.
      refetchInterval: m === thisMonday || m === shownStart || m === plus(shownStart, 7) ? 60_000 : (false as const),
    })),
  });
  const home = queries[mondays.indexOf(thisMonday)].data;
  const shownQuery = queries[mondays.indexOf(shownStart)];
  const shown = shownQuery?.data;
  const canEdit = Boolean(home?.can_edit);
  // Managers: every waiting request, any week (the count on the Requests button).
  const waiting = useQuery({
    queryKey: ['scheduleRequests', 'pending'],
    queryFn: async () => (await getScheduleRequests('pending')).data,
    enabled: canEdit,
    refetchInterval: 60_000,
  });
  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['scheduleRequests'] });
    return queryClient.invalidateQueries({ queryKey: ['scheduleWeek'] });
  };

  // Unsaved changes: the browser asks before the page is left.
  useEffect(() => {
    if (!pending.size) return undefined;
    const warn = (e: BeforeUnloadEvent) => { e.preventDefault(); };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [pending.size]);

  // Drag a bar's end: the new times wait, orange, until Save; dragging back to the saved times drops the change.
  const onTimes = async (shift: ScheduledShift, s: number, e: number) => {
    const times = { start_time: toHHMM(s), end_time: toHHMM(e) };
    setPending((prev) => {
      const out = new Map(prev);
      if (times.start_time === shift.start_time && times.end_time === shift.end_time) out.delete(shift.id);
      else out.set(shift.id, times);
      return out;
    });
  };
  const saveAll = async () => {
    setSaving(true);
    const rows = [...pending.entries()];
    const results = await Promise.allSettled(rows.map(([id, t]) => updateScheduledShift(id, t)));
    const failed = rows.filter((_r, n) => results[n].status === 'rejected');
    setPending(new Map(failed));
    await refresh();
    setSaving(false);
    if (failed.length) {
      const first = results.find((r) => r.status === 'rejected') as PromiseRejectedResult;
      enqueueSnackbar(errorText(first.reason, `Could not save ${failed.length} change${failed.length === 1 ? '' : 's'}`), { variant: 'error' });
    } else {
      enqueueSnackbar(`${rows.length} change${rows.length === 1 ? '' : 's'} saved`, { variant: 'success' });
    }
  };
  // A tap opens the shift with its unsaved times; saving there settles that change.
  const pick = (t: Target) => {
    const edit = t.shift ? pending.get(t.shift.id) : undefined;
    setTarget(edit && t.shift ? { ...t, shift: { ...t.shift, ...edit } } : t);
  };
  const dialogSaved = () => {
    const id = target?.shift?.id;
    if (id != null) setPending((prev) => { const out = new Map(prev); out.delete(id); return out; });
    return refresh();
  };

  const dataKey = queries.map((q) => q.dataUpdatedAt).join();
  const drawnKey = drawn.join();
  const grid = useMemo<Grid | null>(() => {
    if (!home) return null;
    const loaded = new Map<string, ScheduleWeek>();
    drawn.forEach((m, n) => { const w = queries[n].data; if (w) loaded.set(m, w); });
    const week = stripWeek(drawn.flatMap((m) => Array.from({ length: 7 }, (_x, n) => plus(m, n))), home, loaded);
    // Until the week in view is here, its hours stay blank.
    const pace = loaded.get(shownStart) ?? { ...home, shifts: [], people: home.people.map((p) => ({ ...p, actual_hours: null })) };
    const g = buildGrid(week, pace, {
      canEdit, timesAbove: wide, today, nowMinutes, pending, onPick: pick, onTimes, onOpenRequest: setTimeline,
    });
    const spans = new Map<string, [number, number]>();
    loaded.forEach((w) => { const span = timelineWindow(w.store_hours ?? [], w.shifts); w.days.forEach((d) => spans.set(d, span)); });
    return { ...g, spans };
    // pick and onTimes are rebuilt each render; the weeks drawn, their data, the edits and the clock drive it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [drawnKey, dataKey, home, shownStart, canEdit, wide, today, pending, Math.floor(nowMinutes / 5)]);
  // The strip measures itself once the grid is up, before it is painted.
  const hasGrid = Boolean(grid);
  useLayoutEffect(() => setReady(hasGrid), [hasGrid]);
  const sections = useMemo(() => groupSections([...(home?.people ?? [])], canEdit ? undefined : meId), [home, canEdit, meId]);
  const day = phoneDay && mondayOf(phoneDay) === shownStart ? phoneDay : mondayOf(today) === shownStart ? today : shownStart;

  const toggle = (key: string) => setCollapsed((prev) => {
    const nextState = { ...prev, [key]: !prev[key] };
    try {
      localStorage.setItem(COLLAPSE_KEY, JSON.stringify(nextState));
    } catch {
      // A private window: it just won't be remembered.
    }
    return nextState;
  });
  const quick = async (work: () => Promise<{ data: { made: number } }>, what: string) => {
    try {
      const { data } = await work();
      enqueueSnackbar(data.made ? `${data.made} shifts added from ${what}` : `Nothing to add from ${what}`, { variant: data.made ? 'success' : 'info' });
      refresh();
    } catch (err) {
      enqueueSnackbar(errorText(err, 'Could not fill the week'), { variant: 'error' });
    }
  };
  const copyLast = () => quick(() => copyScheduleWeek(plus(shownStart, -7), shownStart), 'last week');
  const fillUsual = () => quick(() => fillScheduleFromUsual(shownStart), 'usual shifts');

  // The shell gives this page no padding (MainLayout): the days run nearly edge to edge, a phone keeps its gutter.
  return (
    <PageShell width="full">
      <Box data-testid="schedule-page" sx={wide
        ? { flex: 1, minHeight: 0, minWidth: 0, display: 'flex', flexDirection: 'column', px: 1, pt: 1.5, pb: 1 }
        : { px: 2, pt: 2, pb: pending.size ? 10 : 4, minWidth: 0 }}>
        {/* Every button keeps its place: what does nothing right now is greyed, never gone. */}
        <Stack direction="row" alignItems="center" sx={{ mb: 1.5, gap: 1, flexWrap: 'wrap', flexShrink: 0 }}>
          <Stack direction="row" alignItems="center" sx={{ border: 1, borderColor: 'divider', borderRadius: '10px', bgcolor: 'background.paper' }}>
            <IconButton aria-label={tr('prevWeek')} onClick={() => goTo(plus(shownStart, -7))}><ChevronLeftRounded /></IconButton>
            <Typography fontWeight={800} sx={{ width: 120, textAlign: 'center', fontSize: 16, whiteSpace: 'nowrap' }} data-testid="schedule-week-label">{weekLabel(shownStart)}</Typography>
            <IconButton aria-label={tr('nextWeek')} onClick={() => goTo(plus(shownStart, 7))}><ChevronRightRounded /></IconButton>
          </Stack>
          <Button variant="contained" size="small" disabled={left === thisMonday} onClick={() => goTo(thisMonday)}>{tr('thisWeek')}</Button>
          {wide ? (
            // Today at the far left, so who works today reads first.
            <Button variant="outlined" size="small" disabled={left === today} onClick={() => goTo(today)}>{tr('today')}</Button>
          ) : null}
          <Box sx={{ flex: 1 }} />
          {canEdit ? (
            <Button size="small" variant={waiting.data?.length ? 'contained' : 'outlined'} color={waiting.data?.length ? 'info' : 'primary'}
              data-testid="requests-button" onClick={() => setShowRequests(true)}>
              {`${rt('requests')}${waiting.data?.length ? ` (${waiting.data.length})` : ''}`}
            </Button>
          ) : null}
          {canEdit && !wide ? (
            // The phone folds the week tools into one button, so the people start near the top of the screen.
            <>
              <Button size="small" variant="outlined" color="inherit" sx={{ color: 'text.secondary', borderColor: 'divider' }}
                aria-haspopup="menu" onClick={(e) => setTools(e.currentTarget)}>
                {tr('weekTools')}
              </Button>
              <Menu anchorEl={tools} open={Boolean(tools)} onClose={() => setTools(null)}>
                <MenuItem onClick={() => { setTools(null); copyLast(); }}>Copy last week</MenuItem>
                <MenuItem onClick={() => { setTools(null); fillUsual(); }}>Fill from usual shifts</MenuItem>
                <MenuItem disabled={!shown?.shifts.length} onClick={() => { setTools(null); setClearing(true); }} sx={{ color: 'error.main' }}>Clear week</MenuItem>
              </Menu>
            </>
          ) : null}
          {canEdit && wide ? (
            <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 0.5, '& .MuiButton-root': { whiteSpace: 'nowrap' } }}>
              <Button size="small" color="inherit" sx={{ color: 'text.secondary' }} onClick={copyLast}>Copy last week</Button>
              <Button size="small" color="inherit" sx={{ color: 'text.secondary' }} onClick={fillUsual}>Fill from usual shifts</Button>
              <Button size="small" color="error" disabled={!shown?.shifts.length} onClick={() => setClearing(true)} sx={{ ml: { md: 1.5 } }}>
                Clear week
              </Button>
            </Stack>
          ) : null}
        </Stack>
        {shownQuery?.isError || (!home && queries.some((q) => q.isError)) ? <Alert severity="error">{tr('couldNotLoad')}</Alert> : null}

        {grid && !wide ? (
          <PhoneDay g={grid} sections={sections} day={day} onDay={setPhoneDay} collapsed={collapsed} onToggle={toggle} />
        ) : null}
        {grid && wide ? (
          <Box sx={{ minHeight: 0, display: 'flex', border: 1, borderColor: 'divider', borderRadius: '12px', bgcolor: 'background.paper', overflow: 'hidden' }}>
            <Box ref={scroller} data-testid="schedule-scroll" sx={{ flex: 1, minWidth: 0, overflow: 'auto', overscrollBehaviorX: 'contain', scrollbarGutter: 'stable', scrollbarWidth: 'thin' }}>
              <Box sx={{ position: 'sticky', top: 0, zIndex: 10, width: gridWidth(grid, cols), bgcolor: 'background.paper' }}>
                <DayHeader g={grid} {...cols} onDay={(step) => goTo(plus(left, step))} />
              </Box>
              <WeekTable g={grid} sections={sections} collapsed={collapsed} onToggle={toggle} {...cols} />
              {/* Room to scroll the last row clear of the Save bar. */}
              {pending.size ? <Box sx={{ height: 72 }} /> : null}
            </Box>
          </Box>
        ) : null}

        {pending.size ? <SaveBar count={pending.size} busy={saving} onSave={saveAll} onCancel={() => setPending(new Map())} /> : null}
        {target && grid ? (
          <ShiftDialog
            key={`${target.person.id}-${target.day}-${target.shift?.id ?? 'new'}`}
            target={target}
            span={spanOf(grid, target.day)}
            store={grid.week.store_hours?.[grid.week.days.indexOf(target.day)]}
            actuals={grid.actual.get(`${target.person.id}:${target.day}`) ?? []}
            requests={grid.requests.get(`${target.person.id}:${target.day}`) ?? []}
            answered={grid.answered.get(`${target.person.id}:${target.day}`) ?? []}
            onClose={() => setTarget(null)}
            onSaved={dialogSaved}
          />
        ) : null}
        {showRequests ? (
          <RequestsDialog
            manager={canEdit}
            onAsk={() => { setShowRequests(false); setAsk({ date: today }); }}
            onClose={() => setShowRequests(false)}
            onChanged={refresh}
          />
        ) : null}
        {clearing && shown ? (
          <ClearWeekDialog start={shown.start} count={shown.shifts.length} onClose={() => setClearing(false)} onCleared={refresh} />
        ) : null}
        {ask ? <AskDialog initial={ask} today={today} onClose={() => setAsk(null)} onSent={refresh} /> : null}
        {timeline ? <RequestTimelineDialog request={timeline} onClose={() => setTimeline(null)} /> : null}
      </Box>
    </PageShell>
  );
}
