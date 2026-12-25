import { Box, List, ListItemButton, ListItemIcon, ListItemText } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { EmptyState, PageShell, Section } from '../../components/page/PageKit';
import { useAuth } from '../../hooks/useAuth';
import { IconArchive } from '../../icons/ecoIcons';
import { retailArchiveFor } from '../../navigation/retailArchive';

/**
 * Retail > Archive (Bill 2026-12-24): the pages that left the Retail menu, each one still working. Every staff login
 * opens it and finds only what they may open (the list and its access rule: navigation/retailArchive.ts).
 */
export default function ArchivePage() {
  const { user } = useAuth();
  const sections = retailArchiveFor(user);
  return (
    <PageShell>
      {sections.length ? (
        <Box
          sx={{
            display: 'grid', gap: 2, alignItems: 'start',
            // Side by side on a computer, one under the other on a phone.
            gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 264px), 1fr))',
          }}
        >
          {sections.map(({ label, rows }) => (
            <Section key={label} title={label} flush>
              <List component="div" disablePadding sx={{ pb: 1 }}>
                {rows.map(({ to, label: name, was, Icon }) => (
                  <ListItemButton key={to} component={RouterLink} to={to} sx={{ minHeight: 60, px: { xs: 2, md: 2.5 } }}>
                    <ListItemIcon sx={{ minWidth: 40 }}><Icon /></ListItemIcon>
                    <ListItemText
                      primary={name}
                      secondary={was}
                      slotProps={{ primary: { sx: { fontWeight: 600 } } }}
                    />
                  </ListItemButton>
                ))}
              </List>
            </Section>
          ))}
        </Box>
      ) : <EmptyState Icon={IconArchive} title="Nothing here for you" />}
    </PageShell>
  );
}
