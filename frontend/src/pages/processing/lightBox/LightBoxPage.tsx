import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert, Box, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import { fetchLightBoxStation } from '../../../api/lightbox.api';
import { PageHead } from '../../../components/layout/PageHead';
import { useIsMobileLayout } from '../../../hooks/useIsMobileLayout';
import { apiErrorMessage } from '../../../utils/apiError';
import { LightBoxResults, lightBoxResultsKey } from './LightBoxResults';
import { LightBoxStation } from './LightBoxStation';

type Tab = 'test' | 'results';

/**
 * Light box (Dash Update #264): the 100-photo test. One item under the camera at a time; the page takes the photo,
 * the AI picks the manifest line, the person says Yes or No. Results holds the numbers the test is for.
 */
export default function LightBoxPage() {
  const phone = useIsMobileLayout();
  const client = useQueryClient();
  const [params] = useSearchParams();
  const order = Number(params.get('order')) || undefined;
  const [tab, setTab] = useState<Tab>('test');
  const stationKey = ['lightbox', 'station', order ?? 'default'] as const;
  const station = useQuery({ queryKey: stationKey, queryFn: () => fetchLightBoxStation(order) });
  const info = station.data;

  const onAnswered = () => {
    void client.invalidateQueries({ queryKey: stationKey });
    void client.invalidateQueries({ queryKey: lightBoxResultsKey(order) });
  };

  return (
    <Box sx={{ mx: { xs: -1.5, md: 0 }, mt: { xs: -1.5, md: 0 } }} data-testid="lightbox-page">
      <PageHead>
        <ToggleButtonGroup
          exclusive
          size="small"
          value={tab}
          onChange={(_event, next: Tab | null) => next && setTab(next)}
          aria-label="Light box"
        >
          <ToggleButton value="test" sx={{ px: 1.5, fontWeight: 700 }} data-testid="lightbox-tab-test">Test</ToggleButton>
          <ToggleButton value="results" sx={{ px: 1.5, fontWeight: 700 }} data-testid="lightbox-tab-results">Results</ToggleButton>
        </ToggleButtonGroup>
        {/* A phone's top bar has room for the switch only. The text keeps its width, so the count arriving moves nothing. */}
        {phone ? null : (
          <Typography variant="body2" color="text.secondary" noWrap sx={{ minWidth: 260 }} data-testid="lightbox-order">
            {info ? `${info.order.number} · ${info.order.open_lines} open lines · ${info.answered} done` : ' '}
          </Typography>
        )}
      </PageHead>
      {station.isError ? (
        <Alert severity="error">{apiErrorMessage(station.error, 'The light box could not load.')}</Alert>
      ) : tab === 'results' ? (
        <LightBoxResults order={order} />
      ) : (
        <LightBoxStation order={order} maxPhotos={info?.max_photos ?? 8} onAnswered={onAnswered} />
      )}
    </Box>
  );
}
