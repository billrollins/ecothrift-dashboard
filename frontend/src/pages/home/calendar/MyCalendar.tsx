/**
 * Home > Calendar: my two weeks, Monday to Sunday (`GET /api/hr/schedule/my-calendar/`, `apps/hr/services/my_calendar.py`).
 *
 * - Working (green): my shifts on the Schedule.
 * - Store events (amber; closed days red): dated store hours, sales and events.
 * - Meetings (blue): the ones I am in. A click opens its Meeting window when I may, else My meetings.
 *
 * Store schedule is a plain link in the bar (as on TimeClock), never a card. Every day keeps one height, so nothing
 * moves when a week has more in it.
 */
import { Box, Button, ButtonBase, IconButton, Skeleton, Stack, Tooltip, Typography } from '@mui/material';
import ChevronLeftRounded from '@mui/icons-material/ChevronLeftRounded';
import ChevronRightRounded from '@mui/icons-material/ChevronRightRounded';
import { useQuery } from '@tanstack/react-query';
import { addDays, format, parseISO } from 'date-fns';
import { es as esLocale } from 'date-fns/locale';
import { useState, type ReactNode } from 'react';
import { Link as RouterLink, useNavigate } from 'react-router-dom';
import { getMyCalendar, type CalendarEvent, type CalendarMeeting, type MyCalendar } from '../../../api/schedule.api';
import type { ScheduledShift } from '../../../api/schedule.api';
import { useObjectModal } from '../../../components/objects/ObjectModal';
import { ECO_ICONS } from '../../../icons/ecoIcons';
import { SCHEDULE_PATH } from '../../people/schedulePath';
import { useTimeClockCopy } from '../timeclock/copy';

const COLORS = {
  work: { bar: '#2e7d32', bg: '#edf7ee' },
  event: { bar: '#b7791f', bg: '#fdf6e7' },
  closed: { bar: '#c62828', bg: '#fdecec' },
  meeting: { bar: '#2f6fb3', bg: '#edf4fc' },
} as const;

const WORDS = {
  working: { en: 'Working', es: 'Trabajo' },
  events: { en: 'Store events', es: 'Eventos de la tienda' },
  meetings: { en: 'Meetings', es: 'Reuniones' },
  with: { en: 'with', es: 'con' },
  anyTime: { en: 'Any time', es: 'Sin hora' },
  prev: { en: 'Earlier week', es: 'Semana anterior' },
  next: { en: 'Later week', es: 'Semana siguiente' },
} as const;

const PERF_KINDS: Record<CalendarMeeting['kind'], string> = { standard: '', perf: 'Perf', pip: 'PIP' };

type Item =
  | { type: 'event'; key: string; event: CalendarEvent }
  | { type: 'shift'; key: string; at: string; shift: ScheduledShift }
  | { type: 'meeting'; key: string; at: string; meeting: CalendarMeeting };

/** One day's items: all-day store events first, then shifts and meetings by start time. */
function itemsFor(day: string, data: MyCalendar): Item[] {
  const events: Item[] = data.events
    .filter((e) => e.start <= day && e.end >= day)
    .map((e) => ({ type: 'event', key: `${e.id}-${day}`, event: e }));
  const timed: Item[] = [
    ...data.shifts.filter((s) => s.date === day).map((s) => ({ type: 'shift' as const, key: `s${s.id}`, at: s.start_time, shift: s })),
    ...data.meetings.filter((m) => m.date === day).map((m) => ({ type: 'meeting' as const, key: `m${m.id}`, at: m.time ?? '99', meeting: m })),
  ].sort((a, b) => a.at.localeCompare(b.at));
  return [...events, ...timed];
}

function Chip({ color, children, onClick, title }: { color: { bar: string; bg: string }; children: ReactNode; onClick?: () => void; title?: string }) {
  const sx = {
    display: 'block', width: '100%', textAlign: 'left', borderRadius: '6px', px: 0.75, py: 0.4,
    bgcolor: color.bg, borderLeft: `3px solid ${color.bar}`, minWidth: 0,
  } as const;
  const body = onClick
    ? <ButtonBase onClick={onClick} sx={{ ...sx, '&:hover': { filter: 'brightness(0.96)' } }}>{children}</ButtonBase>
    : <Box sx={sx}>{children}</Box>;
  return title ? <Tooltip title={title} placement="top">{body}</Tooltip> : body;
}

const lineSx = { fontSize: 12.5, lineHeight: 1.3 } as const;

function ItemChip({ item, lang, onMeeting }: { item: Item; lang: 'en' | 'es'; onMeeting: (m: CalendarMeeting) => void }) {
  if (item.type === 'event') {
    const e = item.event;
    return (
      <Chip color={e.kind === 'closed' ? COLORS.closed : COLORS.event} title={e.note || undefined}>
        <Typography noWrap sx={{ ...lineSx, fontWeight: 700 }}>{e.title}</Typography>
        {e.text ? <Typography noWrap sx={{ ...lineSx, color: 'text.secondary' }}>{e.text}</Typography> : null}
      </Chip>
    );
  }
  if (item.type === 'shift') {
    const s = item.shift;
    return (
      <Chip color={COLORS.work} title={s.note || undefined}>
        <Typography noWrap sx={{ ...lineSx, fontWeight: 800, fontVariantNumeric: 'tabular-nums' }}>{s.text}</Typography>
        <Typography noWrap sx={{ ...lineSx, color: 'text.secondary' }}>{s.department_name || WORDS.working[lang]}</Typography>
      </Chip>
    );
  }
  const m = item.meeting;
  const tag = PERF_KINDS[m.kind];
  // Start time, who, what: the full time and place are in the tooltip.
  const startText = m.time ? m.text.split('-')[0] : WORDS.anyTime[lang];
  return (
    <Chip color={COLORS.meeting} onClick={() => onMeeting(m)}
      title={[m.time ? m.text : WORDS.anyTime[lang], m.title, m.with && `${WORDS.with[lang]} ${m.with}`, m.location].filter(Boolean).join(' · ')}>
      <Typography noWrap sx={{ ...lineSx, fontWeight: 800, fontVariantNumeric: 'tabular-nums' }}>
        {startText}{m.with ? <Box component="span" sx={{ fontWeight: 700 }}> {m.with}</Box> : null}
      </Typography>
      <Typography noWrap sx={{ ...lineSx, color: 'text.secondary' }}>{tag ? `${tag} · ` : ''}{m.title}</Typography>
    </Chip>
  );
}

function Legend({ color, label }: { color: string; label: string }) {
  return (
    <Stack direction="row" spacing={0.75} alignItems="center">
      <Box sx={{ width: 10, height: 10, borderRadius: '3px', bgcolor: color }} />
      <Typography sx={{ fontSize: 12.5, fontWeight: 600, color: 'text.secondary' }}>{label}</Typography>
    </Stack>
  );
}

export function MyCalendarView() {
  const { tc, lang } = useTimeClockCopy();
  const navigate = useNavigate();
  const objects = useObjectModal();
  const [start, setStart] = useState<string | undefined>(undefined);
  const query = useQuery({
    queryKey: ['schedule', 'my-calendar', start ?? 'now'],
    queryFn: async () => (await getMyCalendar(start)).data,
    staleTime: 60_000,
    placeholderData: (prev) => prev,
  });
  const data = query.data;
  const locale = lang === 'es' ? { locale: esLocale } : undefined;
  const CalendarIcon = ECO_ICONS.calendar;
  const first = data ? parseISO(data.start) : null;
  const days = first ? Array.from({ length: 14 }, (_, i) => format(addDays(first, i), 'yyyy-MM-dd')) : [];
  const move = (weeks: number) => first && setStart(format(addDays(first, weeks * 7), 'yyyy-MM-dd'));
  const openMeeting = (m: CalendarMeeting) => {
    if (m.can_open) objects.openObject({ type: 'meeting', id: m.id });
    else navigate('/check-ins');
  };
  const range = data
    ? `${format(parseISO(data.start), 'MMM d', locale)} – ${format(parseISO(data.end), 'MMM d, yyyy', locale)}`
    : '';

  return (
    <Box data-testid="my-calendar">
      {/* One bar: week arrows, Today, the dates, the key, and the Store schedule link. */}
      <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 1.5, flexWrap: 'wrap', rowGap: 1 }}>
        <Tooltip title={WORDS.prev[lang]}><IconButton size="small" onClick={() => move(-1)} aria-label={WORDS.prev[lang]}><ChevronLeftRounded /></IconButton></Tooltip>
        <Tooltip title={WORDS.next[lang]}><IconButton size="small" onClick={() => move(1)} aria-label={WORDS.next[lang]}><ChevronRightRounded /></IconButton></Tooltip>
        <Button size="small" variant="outlined" onClick={() => setStart(undefined)} disabled={!start} sx={{ fontWeight: 700 }}>{tc('today')}</Button>
        <Typography sx={{ fontSize: 15, fontWeight: 800, minWidth: 190, pl: 0.5 }}>{range}</Typography>
        <Stack direction="row" spacing={2} sx={{ pl: 1 }}>
          <Legend color={COLORS.work.bar} label={WORDS.working[lang]} />
          <Legend color={COLORS.event.bar} label={WORDS.events[lang]} />
          <Legend color={COLORS.meeting.bar} label={WORDS.meetings[lang]} />
        </Stack>
        <Box sx={{ flex: 1 }} />
        <Button size="small" component={RouterLink} to={SCHEDULE_PATH} startIcon={<CalendarIcon />} data-testid="open-store-schedule" sx={{ fontWeight: 800 }}>
          {tc('storeSchedule')}
        </Button>
      </Stack>

      {[0, 1].map((week) => (
        <Box key={week} sx={{ mb: 2, display: 'grid', gridTemplateColumns: { xs: '1fr', md: 'repeat(7, minmax(0, 1fr))' }, border: 1, borderColor: 'divider', borderRadius: '10px', overflow: 'hidden', bgcolor: 'background.paper' }}>
          {(days.length ? days.slice(week * 7, week * 7 + 7) : Array.from({ length: 7 }, (_, i) => `x${i}`)).map((day, i) => {
            const isToday = data?.today === day;
            const items = data ? itemsFor(day, data) : [];
            return (
              <Box key={day} data-testid={data ? `cal-day-${day}` : undefined}
                sx={{
                  minHeight: { xs: 0, md: 168 }, p: 0.75, minWidth: 0,
                  borderLeft: { xs: 0, md: i ? 1 : 0 }, borderTop: { xs: i ? 1 : 0, md: 0 }, borderColor: 'divider',
                  bgcolor: isToday ? '#f4faf4' : undefined, boxShadow: isToday ? `inset 0 3px 0 ${COLORS.work.bar}` : undefined,
                }}>
                <Typography sx={{ fontSize: 12, fontWeight: 800, color: isToday ? COLORS.work.bar : 'text.secondary', textTransform: 'uppercase', letterSpacing: 0.4, mb: 0.5, px: 0.25 }}>
                  {data ? (isToday ? `${tc('today')} · ${format(parseISO(day), 'd', locale)}` : format(parseISO(day), 'EEE d', locale)) : <Skeleton width={50} />}
                </Typography>
                <Stack spacing={0.5}>
                  {items.map((item) => <ItemChip key={item.key} item={item} lang={lang} onMeeting={openMeeting} />)}
                </Stack>
              </Box>
            );
          })}
        </Box>
      ))}
    </Box>
  );
}
