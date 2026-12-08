import { useEffect, useState, useSyncExternalStore } from 'react';
import { Box, FormControlLabel, Stack, Switch, TextField, Typography } from '@mui/material';
import {
  getPhoneStationStatus,
  PHONE_STATION_EVENT,
  readPhoneStation,
  subscribePhoneStation,
  writePhoneStation,
  type PhoneStationStatus,
} from '../../printing/phonePrintStation';

function statusLine(on: boolean, name: string, status: PhoneStationStatus): { text: string; color: string } {
  if (!on) return { text: 'Off', color: 'text.disabled' };
  const counts = status.printed || status.failed
    ? ` · ${status.printed} printed${status.failed ? `, ${status.failed} failed` : ''}`
    : '';
  if (status.state === 'no_server') return { text: `The print server is not running: phones cannot print here${counts}`, color: 'warning.main' };
  if (status.state === 'error') return { text: `${status.error || 'Dash did not answer'}${counts}`, color: 'error.main' };
  if (status.state === 'ok') return { text: `Phones see "${name}"${counts}`, color: 'success.main' };
  return { text: 'Starting', color: 'text.secondary' };
}

/**
 * Print for phones (light box V2): this computer prints the tags phones send it, through its own print server and
 * label printer, while Dash is open here. Phones pick it by the name typed here.
 */
export function PhonePrintCard() {
  const [prefs, setPrefs] = useState(readPhoneStation);
  const [name, setName] = useState(prefs.name);
  const status = useSyncExternalStore(subscribePhoneStation, getPhoneStationStatus);

  useEffect(() => {
    const read = () => setPrefs(readPhoneStation());
    window.addEventListener(PHONE_STATION_EVENT, read);
    return () => window.removeEventListener(PHONE_STATION_EVENT, read);
  }, []);

  const saveName = () => {
    const clean = name.trim().slice(0, 60);
    if (!clean) {
      setName(prefs.name);
      return;
    }
    if (clean !== prefs.name) setPrefs(writePhoneStation({ name: clean }));
  };
  const line = statusLine(prefs.on, prefs.name, status);

  return (
    <Stack direction="row" spacing={2} useFlexGap sx={{ alignItems: 'center', flexWrap: 'wrap' }} data-testid="phone-print-card">
      <FormControlLabel
        sx={{ mr: 0 }}
        control={(
          <Switch
            checked={prefs.on}
            onChange={(event) => setPrefs(writePhoneStation({ on: event.target.checked, name: name.trim() || prefs.name }))}
            inputProps={{ 'aria-label': 'Print for phones' }}
          />
        )}
        label={<Typography variant="subtitle1" fontWeight={600}>Print for phones</Typography>}
      />
      <TextField
        size="small"
        label="Name phones see"
        value={name}
        onChange={(event) => setName(event.target.value)}
        onBlur={saveName}
        onKeyDown={(event) => {
          if (event.key === 'Enter') (event.target as HTMLInputElement).blur();
        }}
        inputProps={{ maxLength: 60 }}
        sx={{ width: 220 }}
      />
      <Box sx={{ flex: 1, minWidth: 200 }}>
        <Typography variant="body2" sx={{ color: line.color }} noWrap data-testid="phone-print-status">{line.text}</Typography>
      </Box>
    </Stack>
  );
}
