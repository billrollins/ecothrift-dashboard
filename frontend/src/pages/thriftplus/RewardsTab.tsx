import {
  Alert,
  Box,
  Button,
  Chip,
  LinearProgress,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { useMutation, useQuery } from '@tanstack/react-query';
import { format, parseISO } from 'date-fns';
import { useState } from 'react';
import { fetchItemReward, fetchRewardPreview } from '../../api/thriftplus.api';
import type { ItemRewardDetail, RewardPreview, RewardRow, RewardStatus } from '../../types/thriftplus.types';
import { TbAmount } from '../../components/thriftplus/ThriftBucks';
import { formatCurrency } from '../../utils/format';

/** The 5 to 10% rule (every item since 2026-12-24); null once its setting is gone and the old rule is back. */
type Curve = RewardPreview['rules']['curve'];

// The old rule's words stay for an item's log from before 2026-12-22.
const STATUS_LABEL: Record<RewardStatus, string> = {
  waiting: 'Days 1 to 7',
  climbing: 'Growing',
  paused: 'Held: selling fine',
  capped: 'At the floor',
  no_room: 'No Price',
  excluded: 'Consignment',
  closed: 'Off the floor',
};

const REASON_LABEL: Record<string, string> = {
  start: 'Started',
  days_1_to_7: 'Days 1 to 7',
  one_unit: 'Growing',
  selling_fine: 'Selling fine (10+ units)',
  over_supply: 'Over 90 days of supply',
  behind_pace: 'Family behind pace',
  family_on_pace: 'Family selling on pace',
  scans_lag: 'Scanned, not added',
  family_possible: 'Possible family: held until decided',
  family_behind: 'Family behind its target',
  family_on_target: 'Family on target',
  family_exit: 'Family going to exit',
  reached_floor: 'Reached its most',
  no_room: 'No Price',
  consignment: 'Consignment',
  retag: 'New Price',
  markdown_reset: 'New Price: started over',
  reset_undone: 'Old Price back',
  cut_to_curve: 'Set to the 5% to 10% rule',
  exit_list: 'Day 90: exit list',
  back_on_floor: 'Back on the floor',
  closed: 'Left the floor',
};

const statusLabel = (s: RewardStatus, curve: Curve) =>
  (curve && s === 'capped' ? `At ${Number(curve.cap)}%: needs attention` : STATUS_LABEL[s]);
const reasonLabel = (r: string, curve: Curve) =>
  (curve && r === 'reached_floor' ? `Reached ${Number(curve.cap)}%` : REASON_LABEL[r] ?? r.replace(/_/g, ' '));

function Stat({ label, value, hint }: { label: string; value: import('react').ReactNode; hint?: string }) {
  return (
    <Paper variant="outlined" sx={{ p: 1.5, minWidth: 150, flex: 1 }}>
      <Typography variant="caption" color="text.secondary">{label}</Typography>
      <Typography variant="h6" sx={{ fontWeight: 800 }}>{value}</Typography>
      {hint ? <Typography variant="caption" color="text.secondary">{hint}</Typography> : null}
    </Paper>
  );
}

function RowsTable({ rows, empty, curve }: { rows: RewardRow[]; empty: string; curve: Curve }) {
  if (!rows.length) return <Typography variant="body2" color="text.secondary">{empty}</Typography>;
  return (
    <Box sx={{ overflowX: 'auto' }}>
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>SKU</TableCell>
            <TableCell>Item</TableCell>
            <TableCell align="right">Day</TableCell>
            <TableCell align="right">Price</TableCell>
            <TableCell align="right">ThriftBucks</TableCell>
            <TableCell align="right">Member pays</TableCell>
            <TableCell>Why</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((r) => (
            <TableRow key={r.item_id}>
              <TableCell sx={{ fontFamily: 'monospace' }}>{r.sku}</TableCell>
              <TableCell sx={{ maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{r.title}</TableCell>
              <TableCell align="right">{r.day}</TableCell>
              <TableCell align="right">{formatCurrency(r.price)}</TableCell>
              <TableCell align="right"><TbAmount value={r.reward} bare /></TableCell>
              <TableCell align="right">{formatCurrency(r.member_price)}</TableCell>
              <TableCell>{reasonLabel(r.reason, curve)}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Box>
  );
}

function ItemLookup({ curve }: { curve: Curve }) {
  const [sku, setSku] = useState('');
  const lookup = useMutation({ mutationFn: (s: string) => fetchItemReward(s) });
  const d: ItemRewardDetail | undefined = lookup.data;
  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography variant="subtitle1" sx={{ fontWeight: 800, mb: 1 }}>One item</Typography>
      <Stack
        direction="row"
        spacing={1}
        component="form"
        onSubmit={(e) => { e.preventDefault(); if (sku.trim()) lookup.mutate(sku.trim()); }}
      >
        <TextField size="small" label="SKU" value={sku} onChange={(e) => setSku(e.target.value)} />
        <Button type="submit" variant="outlined" disabled={!sku.trim() || lookup.isPending}>Look up</Button>
      </Stack>
      {lookup.isError ? <Alert severity="warning" sx={{ mt: 1 }}>No item with that SKU.</Alert> : null}
      {d ? (
        <Box sx={{ mt: 1.5 }}>
          <Typography variant="body1" sx={{ fontWeight: 700 }}>{d.sku} · {d.title}</Typography>
          <Typography variant="body2">
            Price {formatCurrency(d.price)} · ThriftBucks now <TbAmount value={d.reward_now} bare /> · a member pays {formatCurrency(d.member_price_now)}
          </Typography>
          {d.state ? (
            <Typography variant="body2" color="text.secondary">
              Day {d.state.day} (on the floor {format(parseISO(d.state.floor_date), 'MMM d')}) · {statusLabel(d.state.status, curve)} ·{' '}
              {curve
                ? `${d.state.grow_days} of ${curve.days} days at this Price`
                : `floor ${formatCurrency(d.state.floor_price)} · grown ${d.state.grow_days} days`}
              {d.state.exit_on ? ` · exit list since ${format(parseISO(d.state.exit_on), 'MMM d')}` : ''}
            </Typography>
          ) : (
            <Typography variant="body2" color="text.secondary">No ThriftBucks state yet: the nightly run has not seen it.</Typography>
          )}
          {d.events.length ? (
            <Stack spacing={0.25} sx={{ mt: 1 }}>
              {d.events.map((e, i) => (
                <Typography key={`${e.on}-${i}`} variant="caption">
                  {/* No curve here: an item's log goes back to the old rule, whose most was far over 10%. */}
                  {format(parseISO(e.on), 'MMM d')} · day {e.day} · {reasonLabel(e.reason, null)} · <TbAmount value={e.reward} />
                </Typography>
              ))}
            </Stack>
          ) : null}
        </Box>
      ) : null}
    </Paper>
  );
}

/**
 * The reward engine's dry run (thrift_plus_rewards Phase 2): what members would pay tomorrow if
 * the switch were on, the exit list, and one item's log. Read-only: the nightly job writes.
 */
export default function RewardsTab() {
  const preview = useQuery({ queryKey: ['thriftplus', 'rewards', 'preview'], queryFn: () => fetchRewardPreview() });
  const p = preview.data;
  if (preview.isLoading) return <LinearProgress />;
  if (preview.isError || !p) return <Alert severity="error">Could not compute the ThriftBucks.</Alert>;
  const share = Math.round(Number(p.rules.floor_share) * 100);
  const { curve } = p.rules;
  const run = p.last_run;
  return (
    <Stack spacing={2}>
      <Box>
        <Typography variant="h6" sx={{ fontWeight: 800 }}>
          What members would pay {format(parseISO(p.day), 'EEEE, MMM d')}
        </Typography>
        <Stack direction="row" spacing={1} sx={{ mt: 0.5, flexWrap: 'wrap', rowGap: 0.5 }}>
          <Chip size="small" color={p.switch_on ? 'success' : 'default'} label={p.switch_on ? 'Switch on: members see these' : 'Dark: the switch is off'} />
          <Chip
            size="small"
            variant="outlined"
            color={run?.error ? 'error' : 'default'}
            label={run
              ? `Last nightly run: ${format(parseISO(run.day), 'MMM d')}${run.error ? ' (failed)' : `, ${run.counts.computed ?? 0} items`}`
              : 'No nightly run yet'}
          />
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 0.75 }}>
          {curve ? `Every item carries ${Number(curve.start)}% of its Price on its first day, grows evenly to ${Number(curve.cap)}% in ${curve.days} days, then holds and needs attention. A New Price starts it over at ${Number(curve.start)}%.` : (<>
          Days 1 to {p.rules.wait_days}: nothing. From day {p.rules.wait_days + 1} the reward grows by the Price ÷ {p.rules.horizon} a day,
          until a member would pay {share}% of the Price. It never goes down, and never passes the Price.
          Day 1 is {p.rules.start ? `no earlier than ${format(parseISO(p.rules.start), 'MMM d')}` : "each item's own floor date"}.</>)}
        </Typography>
      </Box>

      <Stack direction="row" spacing={1.5} sx={{ flexWrap: 'wrap', rowGap: 1.5 }}>
        <Stat label="Items on the floor" value={p.totals.units.toLocaleString()} />
        <Stat label="With ThriftBucks" value={p.totals.with_reward.toLocaleString()} />
        <Stat label="ThriftBucks total" value={<TbAmount value={p.totals.reward_total} bare />} hint={`of ${formatCurrency(p.totals.tag_total)} at full Price`} />
        <Stat label="Average off (with ThriftBucks)" value={p.totals.pct_off_rewarded ? `${p.totals.pct_off_rewarded}%` : '-'} />
        <Stat label="Exit list (day 90+)" value={p.exit_list.count.toLocaleString()} hint={`${formatCurrency(p.exit_list.tag_total)} at full Price`} />
        {curve ? null : (
          <Stat label={`Products of ${p.rules.group_min_units}+ units`} value={`${p.supply.selling_fine} of ${p.supply.paced} selling fine`} hint={`held while ${p.rules.supply_days} days of supply or less`} />
        )}
      </Stack>

      <Stack direction="row" spacing={0.75} sx={{ flexWrap: 'wrap', rowGap: 0.75 }}>
        {(Object.keys(STATUS_LABEL) as RewardStatus[]).filter((s) => p.by_status[s]).map((s) => (
          <Chip key={s} size="small" variant="outlined" label={`${statusLabel(s, curve)} · ${p.by_status[s]?.toLocaleString()}`} />
        ))}
      </Stack>

      <Paper variant="outlined" sx={{ p: 2 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 800, mb: 1 }}>By Price</Typography>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Price</TableCell>
              <TableCell align="right">Items</TableCell>
              <TableCell align="right">With ThriftBucks</TableCell>
              <TableCell align="right">ThriftBucks</TableCell>
              <TableCell align="right">Average off</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {p.bands.map((b) => (
              <TableRow key={b.band}>
                <TableCell>{b.band}</TableCell>
                <TableCell align="right">{b.units.toLocaleString()}</TableCell>
                <TableCell align="right">{b.with_reward.toLocaleString()}</TableCell>
                <TableCell align="right"><TbAmount value={b.reward_total} bare /></TableCell>
                <TableCell align="right">{b.pct_off_rewarded ? `${b.pct_off_rewarded}%` : '-'}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Paper>

      <ItemLookup curve={curve} />

      <Paper variant="outlined" sx={{ p: 2 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 800, mb: 1 }}>Most ThriftBucks</Typography>
        <RowsTable rows={p.top} empty="No item has ThriftBucks yet." curve={curve} />
      </Paper>

      <Paper variant="outlined" sx={{ p: 2 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 800 }}>Exit list</Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          Day 90 or older. Oldest first{p.exit_list.count > p.exit_list.rows.length ? `, the first ${p.exit_list.rows.length}` : ''}.
        </Typography>
        <RowsTable rows={p.exit_list.rows} empty="Nothing has reached day 90." curve={curve} />
      </Paper>
    </Stack>
  );
}
