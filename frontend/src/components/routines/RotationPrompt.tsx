import { useState } from 'react';
import { Button, Dialog, DialogActions, DialogContent, DialogTitle, Typography } from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { getRotationPrompt, markRotationDone } from '../../api/routines.api';
import { useAuth } from '../../hooks/useAuth';
import { useCurrentEntry } from '../../hooks/useTimeClock';
import { dutyColors } from '../duty/tokens';

const LATER_KEY = 'rotationPromptLater';

const COPY = {
  en: { body: 'Your week. Deep clean both restrooms today.', done: 'Done', later: 'Later', saved: 'Restrooms done' },
  es: { body: 'Tu semana. Limpia a fondo los dos baños hoy.', done: 'Hecho', later: 'Después', saved: 'Baños listos' },
};

function laterIds(): number[] {
  try {
    return JSON.parse(sessionStorage.getItem(LATER_KEY) || '[]') as number[];
  } catch {
    return [];
  }
}

/**
 * #256: the week's restroom owner, clocked in on a Monday or Thursday, gets one pop-up. Done records the run;
 * Later hides it until the next sign-in (the run stays on Today).
 */
export function RotationPrompt() {
  const { user } = useAuth();
  const lang = user?.language === 'es' ? 'es' : 'en';
  const words = COPY[lang];
  const { enqueueSnackbar } = useSnackbar();
  const queryClient = useQueryClient();
  const entry = useCurrentEntry().data;
  // Clocked in now; a forgotten punch from another day (stale) never asks.
  const clockedIn = Boolean(entry && !entry.clock_out && !entry.stale);
  const [later, setLater] = useState<number[]>(laterIds);
  const prompt = useQuery({
    // Under ['routines', 'today'] so a clock-in (which refreshes that key) asks again at once.
    queryKey: ['routines', 'today', 'rotation-prompt'],
    queryFn: async () => (await getRotationPrompt()).data,
    enabled: clockedIn,
    staleTime: 60_000,
  });
  const done = useMutation({
    mutationFn: (runId: number) => markRotationDone(runId),
    onSuccess: (_data, runId) => {
      setLater((prev) => [...prev, runId]);
      enqueueSnackbar(words.saved, { variant: 'success' });
      void queryClient.invalidateQueries({ queryKey: ['routines'] });
    },
    onError: () => enqueueSnackbar('Could not save that', { variant: 'error' }),
  });

  const run = clockedIn ? (prompt.data?.runs ?? []).find((row) => !later.includes(row.id)) : undefined;

  function putOff() {
    if (!run) return;
    const next = [...later, run.id];
    sessionStorage.setItem(LATER_KEY, JSON.stringify(next));
    setLater(next);
  }

  return (
    <Dialog open={Boolean(run)} onClose={putOff} maxWidth="xs" fullWidth>
      <DialogTitle sx={{ pb: 0.5 }}>{run?.title}</DialogTitle>
      <DialogContent>
        <Typography sx={{ fontSize: 15, color: dutyColors.ink }}>{words.body}</Typography>
      </DialogContent>
      <DialogActions>
        <Button onClick={putOff}>{words.later}</Button>
        <Button
          variant="contained"
          disabled={done.isPending}
          onClick={() => run && done.mutate(run.id)}
        >
          {words.done}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
