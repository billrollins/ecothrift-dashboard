import { Box } from '@mui/material';
import { useTheme } from '@mui/material/styles';

export type NavBadgeTone = 'red' | 'amber' | 'grey';

/**
 * Count of work waiting behind a nav row or workspace. Hidden at zero. Red by default; the
 * Today badge is neutral grey (a plain "due today" count, not a nag). Past `max` it reads "99+".
 */
export function NavWaitingBadge({ count, tone = 'red', max = 99 }: { count: number; tone?: NavBadgeTone; max?: number }) {
  const theme = useTheme();
  if (!count) return null;
  const bg = tone === 'amber' ? '#C98A00' : tone === 'grey' ? theme.palette.grey[600] : theme.palette.error.main;
  return (
    <Box
      component="span"
      aria-label={`${count} waiting`}
      sx={{
        flexShrink: 0,
        minWidth: 18,
        height: 18,
        px: 0.5,
        borderRadius: 999,
        bgcolor: bg,
        color: '#fff',
        fontSize: '0.6875rem',
        fontWeight: 700,
        lineHeight: '18px',
        textAlign: 'center',
      }}
    >
      {count > max ? `${max}+` : count.toLocaleString('en-US')}
    </Box>
  );
}

/** Corner pip on a workspace icon. Off the flow so it cannot shove the row. */
export function NavIconWaitingBadge({ count }: { count: number }) {
  const theme = useTheme();
  if (!count) return null;
  return (
    <Box
      component="span"
      aria-hidden
      sx={{
        position: 'absolute',
        right: -4,
        bottom: -3,
        zIndex: 1,
        minWidth: 14,
        height: 14,
        px: '3px',
        borderRadius: 999,
        bgcolor: theme.palette.error.main,
        color: theme.palette.error.contrastText,
        boxShadow: '0 0 0 1.5px #FFFFFF',
        fontSize: '0.5625rem',
        fontWeight: 800,
        lineHeight: '14px',
        textAlign: 'center',
        pointerEvents: 'none',
      }}
    >
      {count > 9 ? '9+' : count}
    </Box>
  );
}
