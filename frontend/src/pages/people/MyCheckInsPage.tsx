import { Alert, Box, Button, CircularProgress, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { getMyCheckins } from '../../api/hiring.api';
import { useAuth } from '../../hooks/useAuth';
import { ccTokens } from '../../theme';
import { CheckInReadout, openCheckinPdf } from './checkinUi';
import { dayText, shortDate, timeText } from './peopleUi';

/** My meetings (#243): the invite before (when, where, who), the summary after. Never the organizers' prep. */
export default function MyCheckInsPage() {
  const { enqueueSnackbar } = useSnackbar();
  const { user: me } = useAuth();
  const query = useQuery({ queryKey: ['hiring', 'my-checkins'], queryFn: async () => (await getMyCheckins()).data });
  if (query.isLoading) return <CircularProgress sx={{ m: 4 }} />;
  if (query.isError) return <Alert severity="error">Could not load your meetings.</Alert>;
  const rows = query.data ?? [];
  return (
    <Box sx={{ maxWidth: 760, mx: 'auto', p: { xs: 1.5, sm: 2 } }}>
      <Typography variant="h4" fontWeight={700} sx={{ mb: 2 }}>
        My meetings
      </Typography>
      {rows.length === 0 && <Alert severity="info">No meetings.</Alert>}
      {rows.map((c) => {
        const others = [...(c.user.id !== me?.id ? [c.user] : []), ...(c.manager ? [c.manager] : []), ...(c.invitees ?? [])]
          .filter((p) => p.id !== me?.id);
        const agenda = c.agenda;
        return (
          <Box key={c.id} sx={{ p: 2, mb: 1.5, borderRadius: ccTokens.r, border: `1px solid ${ccTokens.line}`, bgcolor: ccTokens.card }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
              <Typography fontWeight={700} sx={{ flex: 1 }}>{c.label}</Typography>
              {c.status === 'done' && c.has_pdf && (
                <Button size="small" onClick={() => openCheckinPdf(c.id, (m) => enqueueSnackbar(m, { variant: 'error' }))}>PDF</Button>
              )}
            </Box>
            <Typography variant="body2" color="text.secondary">
              {c.status === 'done'
                ? `Done ${shortDate(c.signed_at)}`
                : `${c.meet_time ? '' : 'Around '}${dayText(c.due_date)}${timeText(c.meet_time)}${c.location ? ` · ${c.location}` : ''}`}
              {others.length ? ` · with ${others.map((p) => p.name).join(', ')}` : ''}
            </Typography>
            {c.status === 'scheduled' && agenda && (
              <Typography variant="body2" sx={{ mt: 1, whiteSpace: 'pre-wrap' }}>{agenda}</Typography>
            )}
            {c.status === 'done' && c.highlights && (
              <Box sx={{ mt: 1.5 }}>
                <Typography variant="overline" sx={{ fontWeight: 700 }}>Highlights</Typography>
                <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>{c.highlights}</Typography>
              </Box>
            )}
            {c.status === 'done' && c.form && c.answers && (
              <Box sx={{ mt: 1.5 }}>
                <CheckInReadout form={c.form} answers={c.answers} employeeComments={c.employee_comments ?? ''} />
              </Box>
            )}
          </Box>
        );
      })}
    </Box>
  );
}
