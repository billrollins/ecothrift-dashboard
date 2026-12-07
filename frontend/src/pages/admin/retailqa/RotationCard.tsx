import { useState } from 'react';
import { format, parseISO } from 'date-fns';
import {
  Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, IconButton, MenuItem, Select, Typography,
} from '@mui/material';
import ArrowDownward from '@mui/icons-material/ArrowDownward';
import ArrowUpward from '@mui/icons-material/ArrowUpward';
import Close from '@mui/icons-material/Close';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import {
  getRotations, setRotationOrder, swapRotationWeek,
  type RotationBoard, type RotationDayStatus, type RotationWeek,
} from '../../../api/routines.api';

const KEY = ['routines', 'rotation'];

type Person = { id: number; name: string };

function errorText(err: unknown, fallback: string) {
  const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
  return typeof detail === 'string' ? detail : fallback;
}

/** One due day: Done (time), Missed, Open, or a dash before it comes. */
export function dayChip(status: RotationDayStatus, doneAt: string | null): { cls: string; text: string } {
  if (status === 'done') return { cls: 'in', text: doneAt ? `Done ${format(parseISO(doneAt), 'h:mm')}` : 'Done' };
  if (status === 'missed') return { cls: 'call', text: 'Missed' };
  if (status === 'open') return { cls: 'exp', text: 'Open' };
  if (status === 'none') return { cls: 'left', text: 'No run' };
  return { cls: 'left', text: '—' };
}

/** #256: who owns the restrooms each week and whether Mon / Thu were done. Managers swap a week or edit the order. */
export function RotationCard() {
  const query = useQuery({ queryKey: KEY, queryFn: async () => (await getRotations()).data, staleTime: 30_000 });
  const rotations = query.data?.rotations ?? [];
  const staff = query.data?.staff ?? [];
  if (!rotations.length) return null;
  return (
    <>
      {rotations.map((rotation) => <RotationPanel key={rotation.routine_id} rotation={rotation} staff={staff} />)}
    </>
  );
}

function RotationPanel({ rotation, staff }: { rotation: RotationBoard; staff: Person[] }) {
  const { enqueueSnackbar } = useSnackbar();
  const queryClient = useQueryClient();
  const [orderOpen, setOrderOpen] = useState(false);
  const swap = useMutation({
    mutationFn: ({ week, userId }: { week: string; userId: number | null }) =>
      swapRotationWeek(rotation.routine_id, week, userId),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['routines'] }),
    onError: (err) => enqueueSnackbar(errorText(err, 'Could not swap that week'), { variant: 'error' }),
  });
  const current = rotation.weeks.find((row) => row.is_current);

  return (
    <section className="card rotation">
      <h2>
        {rotation.title} · {current?.owner_name || 'Nobody'} this week
        <span className="head-end">
          <a href="#" onClick={(event) => { event.preventDefault(); setOrderOpen(true); }}>Order</a>
        </span>
      </h2>
      <div className="rows">
        {rotation.weeks.map((row) => (
          <WeekRow
            key={row.week}
            row={row}
            staff={staff}
            onSwap={(userId) => swap.mutate({ week: row.week, userId })}
          />
        ))}
      </div>
      <OrderDialog
        open={orderOpen}
        onClose={() => setOrderOpen(false)}
        rotation={rotation}
        staff={staff}
      />
    </section>
  );
}

function WeekRow({ row, staff, onSwap }: { row: RotationWeek; staff: Person[]; onSwap: (userId: number | null) => void }) {
  const past = !row.is_current && row.days.every((day) => day.status !== 'upcoming');
  const options = staff.some((person) => person.id === row.owner_id)
    ? staff
    : [...staff, ...(row.owner_id ? [{ id: row.owner_id, name: row.owner_name }] : [])];
  return (
    <div className={`row${row.is_current ? ' current' : ''}`}>
      <span className="name nowrap">{row.is_current ? 'This week' : format(parseISO(row.week), 'MMM d')}</span>
      <span className="owner nowrap">
        {past ? (row.owner_name || '—') : (
          <select
            className="pick"
            aria-label={`Owner, week of ${row.week}`}
            value={row.owner_id ?? ''}
            onChange={(event) => onSwap(event.target.value === '' ? null : Number(event.target.value))}
          >
            {row.swapped ? <option value="">Back to the list</option> : null}
            {!row.owner_id ? <option value="">Nobody</option> : null}
            {options.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
          </select>
        )}
        {row.swapped ? <span className="swapped">Swapped</span> : null}
      </span>
      <span className="days">
        {row.days.map((day) => {
          // Before the rotation began there is nobody and nothing to show.
          const chip = row.owner_id || day.run_id ? dayChip(day.status, day.done_at) : dayChip('upcoming', null);
          return (
            <span key={day.date} className={`chip ${chip.cls}`} title={day.done_by ? `${day.done_by}` : undefined}>
              {format(parseISO(day.date), 'EEE')} {chip.text}
            </span>
          );
        })}
      </span>
    </div>
  );
}

function OrderDialog({
  open, onClose, rotation, staff,
}: { open: boolean; onClose: () => void; rotation: RotationBoard; staff: Person[] }) {
  const { enqueueSnackbar } = useSnackbar();
  const queryClient = useQueryClient();
  const [order, setOrder] = useState<Person[]>(rotation.order);
  const save = useMutation({
    mutationFn: () => setRotationOrder(rotation.routine_id, order.map((person) => person.id)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['routines'] });
      onClose();
    },
    onError: (err) => enqueueSnackbar(errorText(err, 'Could not save the order'), { variant: 'error' }),
  });
  const left = staff.filter((person) => !order.some((row) => row.id === person.id));

  function move(index: number, delta: number) {
    const next = [...order];
    const [item] = next.splice(index, 1);
    next.splice(index + delta, 0, item);
    setOrder(next);
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth={false}
      TransitionProps={{ onEnter: () => setOrder(rotation.order) }}
      PaperProps={{ sx: { width: 420 } }}
    >
      <DialogTitle sx={{ pb: 1 }}>{rotation.title} order</DialogTitle>
      <DialogContent sx={{ height: 420, display: 'flex', flexDirection: 'column', gap: 1 }}>
        <Box sx={{ flex: 1, overflowY: 'auto', border: 1, borderColor: 'divider', borderRadius: 1 }}>
          {order.map((person, index) => (
            <Box
              key={person.id}
              sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 1.5, height: 40, borderTop: index ? 1 : 0, borderColor: 'divider' }}
            >
              <Typography sx={{ width: 22, color: 'text.secondary', fontSize: 13 }}>{index + 1}</Typography>
              <Typography sx={{ flex: 1, fontSize: 14 }}>{person.name}</Typography>
              <IconButton size="small" aria-label={`Move ${person.name} up`} disabled={index === 0} onClick={() => move(index, -1)}>
                <ArrowUpward fontSize="small" />
              </IconButton>
              <IconButton
                size="small" aria-label={`Move ${person.name} down`} disabled={index === order.length - 1}
                onClick={() => move(index, 1)}
              >
                <ArrowDownward fontSize="small" />
              </IconButton>
              <IconButton
                size="small" aria-label={`Take ${person.name} off`}
                onClick={() => setOrder(order.filter((row) => row.id !== person.id))}
              >
                <Close fontSize="small" />
              </IconButton>
            </Box>
          ))}
        </Box>
        <Select
          size="small"
          displayEmpty
          value=""
          disabled={!left.length}
          onChange={(event) => {
            const person = left.find((row) => row.id === Number(event.target.value));
            if (person) setOrder([...order, person]);
          }}
        >
          <MenuItem value="" disabled>Add someone</MenuItem>
          {left.map((person) => <MenuItem key={person.id} value={person.id}>{person.name}</MenuItem>)}
        </Select>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" disabled={!order.length || save.isPending} onClick={() => save.mutate()}>Save</Button>
      </DialogActions>
    </Dialog>
  );
}
