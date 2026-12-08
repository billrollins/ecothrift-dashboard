import { useQuery } from '@tanstack/react-query';
import { Box, Chip, Stack, Typography } from '@mui/material';
import { fetchLightBoxResults, type LightBoxGroup, type LightBoxRecent } from '../../../api/lightbox.api';

export const lightBoxResultsKey = (order?: number) => ['lightbox', 'results', order ?? 'default'] as const;

const pct = (value: number | null | undefined) => (value == null ? '–' : `${value}%`);
const secs = (value: number | null | undefined) => (value == null ? '–' : `${value}s`);

function Tile({ label, value, tone }: { label: string; value: string; tone?: 'good' | 'bad' }) {
  return (
    <Box sx={{ p: 1.5, border: 1, borderColor: 'divider', borderRadius: 2, bgcolor: 'background.paper', minWidth: 0, height: 84 }}>
      <Typography
        sx={{ fontWeight: 800, fontSize: 28, lineHeight: 1.1, color: tone === 'good' ? 'success.main' : tone === 'bad' ? 'error.main' : 'text.primary' }}
        noWrap
      >
        {value}
      </Typography>
      <Typography variant="body2" color="text.secondary" noWrap>{label}</Typography>
    </Box>
  );
}

const CELL = { px: 1, py: 0.75, fontSize: 14, textAlign: 'right' } as const;

function GroupRow({ label, group }: { label: string; group?: LightBoxGroup }) {
  return (
    <>
      <Box sx={{ ...CELL, textAlign: 'left', fontWeight: 700 }}>{label}</Box>
      <Box sx={CELL}>{group?.items ?? '–'}</Box>
      <Box sx={CELL}>{pct(group?.first_try_pct)}</Box>
      <Box sx={CELL}>{pct(group?.after_extra_pct)}</Box>
      <Box sx={CELL}>{pct(group?.wrong_pct)}</Box>
    </>
  );
}

const OUTCOME: Record<string, { label: string; color: 'success' | 'warning' | 'error' }> = {
  first_try: { label: 'Right first try', color: 'success' },
  after_extra: { label: 'Right after more', color: 'warning' },
  wrong: { label: 'Wrong', color: 'error' },
};

function RecentRow({ row }: { row: LightBoxRecent }) {
  const outcome = OUTCOME[row.outcome];
  return (
    <Box
      data-testid="lightbox-recent-row"
      sx={{ display: 'grid', gridTemplateColumns: '48px minmax(0, 1fr) auto', gap: 1.25, alignItems: 'center', py: 0.75, borderTop: 1, borderColor: 'divider', minHeight: 60 }}
    >
      <Box
        component={row.thumb ? 'img' : 'div'}
        src={row.thumb ?? undefined}
        alt=""
        sx={{ width: 48, height: 48, objectFit: 'cover', borderRadius: 1, bgcolor: 'action.hover' }}
      />
      <Box sx={{ minWidth: 0 }}>
        <Typography noWrap sx={{ fontWeight: 700, fontSize: 14 }}>{row.answer || row.pick}</Typography>
        <Typography variant="caption" color="text.secondary" noWrap sx={{ display: 'block' }}>
          {[
            row.from === 'code' ? 'By code' : 'By photo',
            row.outcome === 'wrong' ? `picked: ${row.pick}` : '',
            row.photo_alone == null ? '' : row.photo_alone ? 'photo alone: right' : 'photo alone: wrong',
            secs(row.seconds),
            `$${row.cost}`,
          ].filter(Boolean).join(' · ')}
        </Typography>
      </Box>
      {outcome ? <Chip size="small" color={outcome.color} label={outcome.label} /> : <span />}
    </Box>
  );
}

/** The test's numbers: how often the pick was right, how long an item takes, what an item costs. */
export function LightBoxResults({ order }: { order?: number }) {
  const { data } = useQuery({ queryKey: lightBoxResultsKey(order), queryFn: () => fetchLightBoxResults(order) });
  const s = data?.summary;
  const small = [
    ['Item to item', secs(s?.item_to_item_median)],
    ['Waiting on the AI', secs(s?.ai_wait_median)],
    ['Asked for more', s ? String(s.asked_for_more) : '–'],
    ['Second look', s ? String(s.second_look) : '–'],
    ['Not on the manifest', s ? String(s.not_on_manifest) : '–'],
    ['Wrong, but it was on the list', s ? String(s.wrong_but_on_the_list) : '–'],
    ['Started over', s ? String(s.dropped) : '–'],
    ['Spent', s ? `$${s.cost_total}` : '–'],
  ];
  return (
    <Box data-testid="lightbox-results" sx={{ maxWidth: 1100 }}>
      <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: { xs: 'repeat(2, minmax(0, 1fr))', md: 'repeat(6, minmax(0, 1fr))' } }}>
        <Tile label="Items" value={s ? String(s.items) : '–'} />
        <Tile label="Right first try" value={pct(s?.all.first_try_pct)} tone="good" />
        <Tile label="Right after more" value={pct(s?.all.after_extra_pct)} />
        <Tile label="Wrong" value={pct(s?.all.wrong_pct)} tone="bad" />
        <Tile label="Seconds per item" value={secs(s?.seconds_median)} />
        <Tile label="Cost per item" value={s?.cost_per_item ? `$${s.cost_per_item}` : '–'} />
      </Box>

      <Box sx={{ display: 'grid', gap: { xs: 1.5, md: 3 }, gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1fr) minmax(0, 1fr)' }, mt: 2 }}>
        <Box sx={{ border: 1, borderColor: 'divider', borderRadius: 2, bgcolor: 'background.paper', p: 1 }}>
          <Box sx={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1.4fr) repeat(4, minmax(0, 1fr))' }}>
            {['', 'Items', 'First try', 'After more', 'Wrong'].map((head) => (
              <Box key={head} sx={{ ...CELL, color: 'text.secondary', fontSize: 12 }}>{head}</Box>
            ))}
            <GroupRow label="By code" group={s?.by_code} />
            <GroupRow label="By photo" group={s?.by_photo} />
            <Box sx={{ ...CELL, textAlign: 'left', fontWeight: 700 }}>Photo alone</Box>
            <Box sx={CELL}>{s?.photo_alone.items ?? '–'}</Box>
            <Box sx={CELL}>{pct(s?.photo_alone.right_pct)}</Box>
            <Box sx={CELL} />
            <Box sx={CELL} />
          </Box>
        </Box>
        <Box sx={{ border: 1, borderColor: 'divider', borderRadius: 2, bgcolor: 'background.paper', p: 1, display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))' }}>
          {small.map(([label, value]) => (
            <Box key={label} sx={{ display: 'flex', justifyContent: 'space-between', gap: 1, px: 1, py: 0.5, fontSize: 14, minWidth: 0 }}>
              <Typography variant="body2" color="text.secondary" noWrap>{label}</Typography>
              <Typography variant="body2" sx={{ fontWeight: 700 }}>{value}</Typography>
            </Box>
          ))}
        </Box>
      </Box>

      <Stack sx={{ mt: 2 }}>
        {(data?.recent ?? []).map((row) => <RecentRow key={row.id} row={row} />)}
      </Stack>
    </Box>
  );
}
