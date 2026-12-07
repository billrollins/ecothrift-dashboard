/**
 * A staff member's record for a review (#243): call-ins, no-shows, missed days nobody logged (#249), late in, left early, time fixes and hours, from the
 * time clock and the Schedule (`GET /api/hiring/record/`, `apps/hiring/record.py`).
 *
 * - Full (the Review window's Record tab): the period (30 days, 90 days, since their last review), seven big numbers,
 *   and the rows behind the one picked. The list keeps one height (4 to 8 rows, then it scrolls), so picking a number
 *   never moves the window.
 * - Compact (the Meeting window, as soon as the person is picked): the seven numbers for the last 30 days, no list.
 */
import { Box, Chip, Stack, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { getStaffRecord, type RecordRow, type StaffRecord } from '../../api/hiring.api';

type Key = 'call_ins' | 'no_shows' | 'missed' | 'late' | 'early' | 'fixes' | 'hours';
const TILES: { key: Key; label: string }[] = [
  { key: 'call_ins', label: 'Call-ins' },
  { key: 'no_shows', label: 'No-shows' },
  { key: 'missed', label: 'Missed, not logged' },
  { key: 'late', label: 'Late in' },
  { key: 'early', label: 'Left early' },
  { key: 'fixes', label: 'Time fixes' },
  { key: 'hours', label: 'Hours' },
];
const EMPTY_TEXT: Record<Key, string> = {
  call_ins: 'No call-ins.', no_shows: 'No no-shows.', missed: 'No missed days.', late: 'Never late in.', early: 'Never left early.',
  fixes: 'No time fixes.', hours: '',
};
const ROW_H = 40;

const dayText = (iso: string) => new Date(`${iso}T12:00`).toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' });

function rowsFor(data: StaffRecord, key: Key): RecordRow[] {
  if (key === 'call_ins') return data.rows.call_ins.filter((r) => r.kind !== 'no_show');
  if (key === 'no_shows') return data.rows.call_ins.filter((r) => r.kind === 'no_show');
  if (key === 'hours') return [];
  return data.rows[key];
}

export function RecordPanel({ userId, compact = false, exclude }: { userId: number | null; compact?: boolean; exclude?: number | null }) {
  const [days, setDays] = useState<'30' | '90' | 'last'>('30');
  const [picked, setPicked] = useState<Key | null>(null);
  const query = useQuery({
    queryKey: ['hiring', 'record', userId, compact ? '30' : days, exclude],
    queryFn: async () => (await getStaffRecord(userId!, compact || days === 'last' ? 30 : Number(days), !compact && days === 'last', exclude)).data,
    enabled: userId != null,
  });
  const data = query.data;
  const count = (key: Key) => (key === 'hours' ? null : data ? data.counts[key] : null);
  const firstHit = data ? TILES.find((t) => t.key !== 'hours' && (count(t.key) ?? 0) > 0)?.key ?? 'late' : 'late';
  const shown: Key = picked ?? firstHit;

  return (
    <Stack spacing={compact ? 1 : 2}>
      {!compact && (
        <Stack direction="row" spacing={1} alignItems="center">
          {(['30', '90', 'last'] as const).map((d) => (
            <Chip key={d} size="small" clickable disabled={d === 'last' && !data?.last_review}
              color={days === d ? 'primary' : 'default'} variant={days === d ? 'filled' : 'outlined'}
              label={d === 'last' ? (data?.last_review ? `Since last review (${dayText(data.last_review)})` : 'Since last review') : `Last ${d} days`}
              onClick={() => setDays(d)} />
          ))}
          <Box sx={{ flex: 1 }} />
          <Typography sx={{ fontSize: 12, color: 'text.secondary' }}>
            {data ? `${dayText(data.start)} – ${dayText(data.end)}` : ''}
          </Typography>
        </Stack>
      )}
      <Box sx={{ display: 'grid', gap: 1, gridTemplateColumns: { xs: 'repeat(4, minmax(0, 1fr))', md: 'repeat(7, minmax(0, 1fr))' } }}>
        {TILES.map((t) => {
          const n = count(t.key);
          const hot = n != null && n > 0;
          const selected = !compact && t.key !== 'hours' && shown === t.key;
          return (
            <Box
              key={t.key}
              role={compact || t.key === 'hours' ? undefined : 'button'}
              tabIndex={compact || t.key === 'hours' ? undefined : 0}
              onClick={compact || t.key === 'hours' ? undefined : () => setPicked(t.key)}
              onKeyDown={(e) => { if (!compact && t.key !== 'hours' && (e.key === 'Enter' || e.key === ' ')) setPicked(t.key); }}
              sx={{
                p: compact ? 1 : 1.25, borderRadius: 2, border: 1, minWidth: 0,
                borderColor: selected ? 'primary.main' : 'divider', bgcolor: selected ? 'action.selected' : 'background.paper',
                cursor: compact || t.key === 'hours' ? 'default' : 'pointer',
              }}
            >
              <Typography noWrap sx={{ fontSize: 11.5, fontWeight: 700, color: 'text.secondary' }}>{t.label}</Typography>
              <Typography sx={{ fontSize: compact ? 20 : 26, fontWeight: 800, lineHeight: 1.2, color: hot ? (t.key === 'no_shows' || t.key === 'missed' ? 'error.main' : 'warning.dark') : 'text.primary' }}>
                {!data ? '–' : t.key === 'hours' ? data.hours.worked : n}
              </Typography>
              {t.key === 'hours' && (
                <Typography noWrap sx={{ fontSize: 11.5, color: 'text.secondary' }}>{data ? `of ${data.hours.scheduled} scheduled` : ''}</Typography>
              )}
            </Box>
          );
        })}
      </Box>
      {!compact && data && (
        <Box>
          <Typography sx={{ fontSize: 13, fontWeight: 700, color: 'text.secondary', mb: 0.75 }}>
            {TILES.find((t) => t.key === shown)?.label}
          </Typography>
          {/* One height: at least 4 rows, at most 8, then it scrolls. */}
          <Box sx={{ minHeight: ROW_H * 4, maxHeight: ROW_H * 8, overflowY: 'auto', border: 1, borderColor: 'divider', borderRadius: 2 }}>
            {rowsFor(data, shown).length === 0 ? (
              <Typography sx={{ p: 1.5, fontSize: 14, color: 'text.secondary' }}>{EMPTY_TEXT[shown]}</Typography>
            ) : (
              rowsFor(data, shown).map((r, i) => (
                <Box key={i} sx={{ display: 'grid', gridTemplateColumns: '120px 150px minmax(0, 1fr)', gap: 1.5, alignItems: 'center', minHeight: ROW_H, px: 1.5, borderBottom: 1, borderColor: 'divider' }}>
                  <Typography sx={{ fontSize: 13.5, fontWeight: 600 }}>{dayText(r.date)}</Typography>
                  <Typography noWrap sx={{ fontSize: 13.5 }}>{r.what}</Typography>
                  <Typography noWrap title={[r.detail, r.note].filter(Boolean).join(' · ')} sx={{ fontSize: 13, color: 'text.secondary' }}>
                    {[r.detail, r.note].filter(Boolean).join(' · ')}
                  </Typography>
                </Box>
              ))
            )}
          </Box>
          <Typography sx={{ fontSize: 12, color: 'text.secondary', mt: 0.75 }}>
            Missed, not logged: a scheduled shift that ended with no clock-in and no call-in. Late in and left early: fixed-time departments, more than 5 minutes off the shift.
          </Typography>
        </Box>
      )}
    </Stack>
  );
}
