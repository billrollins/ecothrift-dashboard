/**
 * People → Meetings (#243): an agenda of the meetings you are in (the owner sees all), grouped by day. A meeting opens
 * in the Meeting window (`components/meetings/MeetingWindow.tsx`), a modal, never a side drawer.
 */
import {
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { useState } from 'react';
import { Link as RouterLink, useSearchParams } from 'react-router-dom';
import { getCheckins, getOnboardingPeople, scheduleCheckins, type CheckInRow, type MeetingKind } from '../../api/hiring.api';
import { PageHeader } from '../../components/common/PageHeader';
import { NewMeetingDialog } from '../../components/meetings/MeetingWindow';
import { ObjectModalProvider, useObjectModal } from '../../components/objects/ObjectModal';
import { ccTokens } from '../../theme';
import { dayText, errorText } from './peopleUi';

/** The same look for a kind everywhere. */
const KIND_CHIP: Record<MeetingKind, { label: string; color: 'default' | 'primary' | 'warning' }> = {
  standard: { label: 'Standard', color: 'default' },
  perf: { label: 'Perf', color: 'primary' },
  pip: { label: 'PIP', color: 'warning' },
};

const clock = (hhmm: string) => {
  const [h, m] = hhmm.split(':').map(Number);
  return `${h % 12 || 12}${m ? `:${String(m).padStart(2, '0')}` : ''} ${h < 12 ? 'AM' : 'PM'}`;
};
const endOf = (hhmm: string, minutes: number) => {
  const [h, m] = hhmm.split(':').map(Number);
  const t = h * 60 + m + minutes;
  return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`;
};

/** One meeting in the agenda: the time, then type, title, who and where (one line each, never wrapping). */
function Row({ row, selected, onOpen }: { row: CheckInRow; selected: boolean; onOpen: () => void }) {
  const kind = KIND_CHIP[row.kind] ?? KIND_CHIP.standard;
  const people = [row.user.name, ...(row.manager ? [row.manager.name] : []), ...row.invitees.map((p) => p.name)];
  return (
    <Box
      role="button"
      tabIndex={0}
      onClick={onOpen}
      onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && onOpen()}
      sx={{
        display: 'grid', gridTemplateColumns: { xs: '62px minmax(0, 1fr) auto', sm: '96px minmax(0, 1fr) 84px' }, gap: { xs: 1.25, sm: 2 }, alignItems: 'center',
        px: 2, py: 1.25, cursor: 'pointer', borderBottom: `1px solid ${ccTokens.line}`,
        bgcolor: selected ? ccTokens.goodTint : ccTokens.card, '&:hover': { bgcolor: selected ? ccTokens.goodTint : '#fafaf7' },
      }}
    >
      <Box>
        <Typography sx={{ fontSize: 14, fontWeight: 700 }}>{row.meet_time ? clock(row.meet_time) : 'Any time'}</Typography>
        <Typography sx={{ fontSize: 12, color: 'text.secondary' }}>
          {row.meet_time ? `to ${clock(endOf(row.meet_time, row.minutes))}` : `${row.minutes} min`}
        </Typography>
      </Box>
      <Box sx={{ minWidth: 0 }}>
        <Stack direction="row" spacing={1} alignItems="center" sx={{ minWidth: 0 }}>
          <Chip size="small" label={kind.label} color={kind.color} variant={row.kind === 'standard' ? 'outlined' : 'filled'}
            sx={{ height: 20, fontSize: 11, fontWeight: 700, flexShrink: 0 }} />
          <Typography noWrap sx={{ fontWeight: 700, minWidth: 0 }}>{row.user.name}: {row.label}</Typography>
        </Stack>
        <Typography noWrap sx={{ fontSize: 12.5, color: 'text.secondary' }}>
          {people.join(', ')}{row.location ? ` · ${row.location}` : ''}
        </Typography>
      </Box>
      <Box sx={{ textAlign: 'right' }}>
        {row.overdue && <Chip size="small" color="error" label="Overdue" sx={{ height: 20, fontSize: 11 }} />}
        {row.status !== 'scheduled' && <Chip size="small" label={row.status === 'skipped' ? 'Cancelled' : 'Done'} sx={{ height: 20, fontSize: 11 }} />}
      </Box>
    </Box>
  );
}

function ScheduleDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const queryClient = useQueryClient();
  const { enqueueSnackbar } = useSnackbar();
  const people = useQuery({ queryKey: ['hiring', 'onboarding-people'], queryFn: async () => (await getOnboardingPeople()).data, enabled: open });
  const [user, setUser] = useState<number | ''>('');
  const [start, setStart] = useState('');
  const [manager, setManager] = useState<number | ''>('');
  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="xs">
      <DialogTitle>Schedule check-ins</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ pt: 1 }}>
          <Typography variant="body2" color="text.secondary">
            For someone hired before onboarding was in Dash. New hires get theirs when onboarding starts.
          </Typography>
          <TextField select label="Employee" value={user} onChange={(e) => setUser(Number(e.target.value))} fullWidth>
            {(people.data ?? []).map((p) => <MenuItem key={p.id} value={p.id}>{p.name}</MenuItem>)}
          </TextField>
          <TextField label="Their first day" type="date" value={start} onChange={(e) => setStart(e.target.value)} InputLabelProps={{ shrink: true }} fullWidth />
          <TextField select label="Who meets with them" value={manager} onChange={(e) => setManager(Number(e.target.value))} fullWidth>
            {(people.data ?? []).filter((p) => p.role !== 'Employee').map((p) => <MenuItem key={p.id} value={p.id}>{p.name}</MenuItem>)}
          </TextField>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button
          variant="contained"
          disabled={user === '' || !start}
          onClick={async () => {
            try {
              const { data } = await scheduleCheckins({ user: Number(user), start_date: start, manager: manager === '' ? null : manager });
              await queryClient.invalidateQueries({ queryKey: ['hiring', 'checkins'] });
              enqueueSnackbar(data.length ? `${data.length} check-ins scheduled` : 'They already have these check-ins', { variant: 'success' });
              onClose();
            } catch (err) {
              enqueueSnackbar(errorText(err, 'Could not schedule.'), { variant: 'error' });
            }
          }}
        >
          Schedule
        </Button>
      </DialogActions>
    </Dialog>
  );
}

/** The agenda; a meeting opens in the Meeting window and stays in the URL (`?id=`). */
function MeetingsList() {
  const { openObject, current } = useObjectModal();
  const [tab, setTab] = useState<'upcoming' | 'done'>('upcoming');
  const [scheduleOpen, setScheduleOpen] = useState(false);
  const [newOpen, setNewOpen] = useState(false);
  const list = useQuery({ queryKey: ['hiring', 'checkins', tab], queryFn: async () => (await getCheckins(tab)).data });
  const openId = current?.type === 'meeting' ? Number(current.id) : null;
  const rows = [...(list.data ?? [])];
  if (tab === 'upcoming') {
    rows.sort((a, b) => `${a.due_date}${a.meet_time ?? '99'}`.localeCompare(`${b.due_date}${b.meet_time ?? '99'}`));
  }
  const days: [string, CheckInRow[]][] = [];
  for (const row of rows) {
    const key = String(row.due_date).slice(0, 10);
    const last = days[days.length - 1];
    if (last && last[0] === key) last[1].push(row);
    else days.push([key, [row]]);
  }
  return (
    <Box>
      <PageHeader
        title="Meetings"
        subtitle="Private: only the people in a meeting and the owner see it."
        action={
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
            <Button component={RouterLink} to="/people/onboarding">Onboarding</Button>
            <Button variant="outlined" onClick={() => setScheduleOpen(true)}>Schedule check-ins</Button>
            <Button variant="contained" onClick={() => setNewOpen(true)}>New meeting</Button>
          </Box>
        }
      />
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ borderBottom: `1px solid ${ccTokens.line}`, mb: 2 }}>
        <Tab value="upcoming" label="Coming up" />
        <Tab value="done" label="Done" />
      </Tabs>
      <Box sx={{ border: `1px solid ${ccTokens.line}`, borderRadius: ccTokens.r, overflow: 'hidden', bgcolor: ccTokens.card }}>
        {list.isLoading && <Typography sx={{ p: 3 }} color="text.secondary">Loading…</Typography>}
        {!list.isLoading && rows.length === 0 && (
          <Typography sx={{ p: 3 }} color="text.secondary">{tab === 'upcoming' ? 'No meetings coming up.' : 'None yet.'}</Typography>
        )}
        {days.map(([day, items]) => (
          <Box key={day}>
            <Typography sx={{ px: 2, py: 0.75, fontSize: 12, fontWeight: 800, letterSpacing: 0.4, textTransform: 'uppercase', color: 'text.secondary', bgcolor: '#f6f6f2', borderBottom: `1px solid ${ccTokens.line}` }}>
              {dayText(day)}
            </Typography>
            {items.map((row) => (
              <Row key={row.id} row={row} selected={row.id === openId} onOpen={() => openObject({ type: 'meeting', id: row.id })} />
            ))}
          </Box>
        ))}
      </Box>
      <ScheduleDialog open={scheduleOpen} onClose={() => setScheduleOpen(false)} />
      <NewMeetingDialog
        open={newOpen}
        onClose={() => setNewOpen(false)}
        onCreated={(id) => { setNewOpen(false); setTab('upcoming'); openObject({ type: 'meeting', id }); }}
      />
    </Box>
  );
}

export default function CheckInsPage() {
  const [params, setParams] = useSearchParams();
  const initialId = Number(params.get('id')) || null;
  return (
    <ObjectModalProvider
      initial={initialId ? { type: 'meeting', id: initialId } : null}
      onChange={(ref) => {
        const next = new URLSearchParams(params);
        if (ref?.type === 'meeting' || ref?.type === 'review') next.set('id', String(ref.id));
        else next.delete('id');
        setParams(next, { replace: true });
      }}
    >
      <MeetingsList />
    </ObjectModalProvider>
  );
}
