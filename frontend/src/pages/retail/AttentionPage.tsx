/**
 * Retail > Needs attention (Bill 2026-12-24): the list retail works from. One row is one product at one Price whose
 * ThriftBucks reached 10%: 30 days without selling. It goes to THE BINS or gets a New Price, one click a row, and its
 * labels print. The AI's pick is the solid button (`apps/retail`).
 *
 * A row that was done stays where it is, greyed, with Print again and Undo, until the list is loaded again. What is
 * shown is in the address: `q`, `category`, `pick`, `sort`, `start` (the first row, from 0).
 */
import { useCallback, useEffect, useMemo, useRef, useState, type RefObject } from 'react';
import {
  Box, Button, IconButton, InputAdornment, LinearProgress, MenuItem, Paper, Stack, Table, TableBody, TableCell,
  TableContainer, TableHead, TablePagination, TableRow, TableSortLabel, TextField, ToggleButton, ToggleButtonGroup,
  Typography, useMediaQuery, useTheme, type SxProps, type Theme,
} from '@mui/material';
import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { Link as RouterLink, useSearchParams } from 'react-router-dom';
import { getAttention, type AttentionList, type AttentionRow, type AttentionSort, type RetailAction } from '../../api/retail.api';
import { PageHead } from '../../components/layout/PageHead';
import { useIsMobileLayout } from '../../hooks/useIsMobileLayout';
import { IconAiAssist, IconRefresh, IconSearch } from '../../icons/ecoIcons';
import { formatCurrencyWhole, formatNumber } from '../../utils/format';
import { scanBoxText } from '../../utils/scanCode';
import { useScanFocus } from '../pos/useScanFocus';
import { AttentionAsk, type Question } from './attentionAsk';
import { AttentionCard, AttentionTableRow, type RowHandlers } from './attentionRow';
import { useAttentionWork, type RowWork } from './attentionWork';

/** The server works out the whole list for every search, so it waits for a pause in the typing. */
const DEBOUNCE_MS = 350;
const PAGE_SIZE = 100;
/** More labels than this ask first. */
const MANY_LABELS = 20;
const NO_ROWS: AttentionRow[] = [];
const PICKS: Array<{ value: RetailAction | ''; label: string; width: number }> = [
  { value: '', label: 'All', width: 80 },
  { value: 'bins', label: 'THE BINS', width: 124 },
  { value: 'price', label: 'New Price', width: 124 },
];
const SORTS: AttentionSort[] = ['money', 'units', 'price', 'days'];
/** 16 px on a phone: an iPhone zooms the page into a smaller field. */
const FIELD = { height: 40, fontSize: { xs: 16, md: 14 } };

type SetParam = (changes: Record<string, string | null>) => void;

interface Filters {
  q: string;
  category: string;
  pick: RetailAction | '';
  sort: AttentionSort;
  start: number;
}

function readFilters(params: URLSearchParams): Filters {
  const pick = params.get('pick');
  const sort = params.get('sort') as AttentionSort;
  return {
    q: params.get('q') ?? '',
    category: params.get('category') ?? '',
    pick: pick === 'bins' || pick === 'price' ? pick : '',
    sort: SORTS.includes(sort) ? sort : 'money',
    start: Math.max(0, Number.parseInt(params.get('start') ?? '0', 10) || 0),
  };
}

// ── The top bar ───────────────────────────────────────────────────────────────

/** A price tag scanned after words that were still in the box: only its SKU, at the end, counts. */
const SCANNED = /ITM[A-Z0-9]{7}$/i;

/** Type, or scan a price tag. The words stay as typed; what comes next, typed or scanned, takes their place. */
function SearchBox({ q, setParam, boxRef, phone, sx }: {
  q: string; setParam: SetParam; boxRef: RefObject<HTMLInputElement | null>; phone: boolean; sx: SxProps<Theme>;
}) {
  const [text, setText] = useState(q);
  // What the box itself put in the address. It comes back a moment later and must not undo a letter typed since.
  const sent = useRef(q);
  useEffect(() => {
    if (q !== sent.current) setText(q);
    sent.current = q;
  }, [q]);
  const send = useCallback((words: string) => { sent.current = words; setParam({ q: words || null, start: null }); }, [setParam]);
  useEffect(() => {
    if (text === q) return undefined;
    const timer = window.setTimeout(() => send(text), DEBOUNCE_MS);
    return () => window.clearTimeout(timer);
  }, [text, q, send]);
  return (
    <TextField
      size="small" type="search" autoFocus={!phone} inputRef={boxRef} placeholder={phone ? 'Search' : 'Search or scan'} value={text}
      onChange={(e) => setText(scanBoxText(e.target.value))}
      onKeyDown={(e) => {
        if (e.key !== 'Enter') return;
        const words = SCANNED.exec(text)?.[0] ?? text;
        setText(words);
        send(words);
        if (phone) boxRef.current?.blur(); // the keyboard goes, the list shows
        else window.setTimeout(() => boxRef.current?.select(), 0);
      }}
      onFocus={(e) => { if (!phone) e.target.select(); }}
      InputProps={{ startAdornment: <InputAdornment position="start"><IconSearch fontSize="small" /></InputAdornment>, sx: FIELD }}
      inputProps={{ 'aria-label': 'Search', enterKeyHint: 'search' }} sx={sx}
    />
  );
}

function CategorySelect({ category, data, setParam, sx }: { category: string; data?: AttentionList; setParam: SetParam; sx: SxProps<Theme> }) {
  const options = useMemo(() => {
    const all = [...(data?.categories ?? [])].sort((a, b) => b.rows - a.rows);
    // The one in the address stays in the list, also when the last of it is done.
    return !category || all.some((c) => c.name === category) ? all : [...all, { name: category, units: 0, rows: 0 }];
  }, [data?.categories, category]);
  return (
    <TextField
      select size="small" value={category} onChange={(e) => setParam({ category: e.target.value || null, start: null })}
      SelectProps={{
        displayEmpty: true, renderValue: (v) => (v as string) || 'All categories',
        MenuProps: { slotProps: { paper: { sx: { maxHeight: 480 } } } },
      }}
      InputProps={{ sx: FIELD }} inputProps={{ 'aria-label': 'Category' }} sx={sx}
    >
      <MenuItem value="">All categories</MenuItem>
      {options.map((c) => (
        <MenuItem key={c.name} value={c.name} sx={{ gap: 3, justifyContent: 'space-between' }}>
          {c.name}
          <Box component="span" sx={{ color: 'text.secondary', fontVariantNumeric: 'tabular-nums' }}>{formatNumber(c.rows)}</Box>
        </MenuItem>
      ))}
    </TextField>
  );
}

function PickToggle({ pick, data, setParam, full }: { pick: Filters['pick']; data?: AttentionList; setParam: SetParam; full?: boolean }) {
  const counts = data && { '': pick ? data.picks.bins + data.picks.price : data.count, bins: data.picks.bins, price: data.picks.price };
  return (
    <ToggleButtonGroup
      exclusive size="small" fullWidth={full} value={pick} aria-label="Pick" sx={{ flexShrink: 0 }}
      onChange={(_, v: Filters['pick'] | null) => { if (v != null) setParam({ pick: v || null, start: null }); }}
    >
      {PICKS.map((p) => (
        // A set width, so a count that changes never moves the bar.
        <ToggleButton key={p.value} value={p.value}
          sx={{ minWidth: full ? 0 : p.width, height: 40, px: 1, gap: 0.75, whiteSpace: 'nowrap', textTransform: 'none', lineHeight: 1 }}>
          {`${p.label} `}
          <Box component="span" sx={{ fontWeight: 800, fontVariantNumeric: 'tabular-nums' }}>{counts ? formatNumber(counts[p.value]) : ''}</Box>
        </ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}

/** On a phone without its icon: the clock beside it needs the room. */
function AiChooseButton({ phone }: { phone: boolean }) {
  return (
    <Button component={RouterLink} to="/retail/quick-reprice?mode=ai" variant="outlined" startIcon={phone ? undefined : <IconAiAssist />}
      sx={{ flexShrink: 0, height: 40, px: { xs: 1.25, md: 2 }, whiteSpace: 'nowrap', textTransform: 'none', fontWeight: 700 }}>
      AI choose
    </Button>
  );
}

// ── The page ──────────────────────────────────────────────────────────────────

/** The whole store in four numbers, whatever the filters. Set columns, so nothing moves when they arrive. */
function Numbers({ totals, extra }: { totals?: AttentionList['totals']; extra: number }) {
  const facts: Array<[string, string]> = [
    ['Units', formatNumber(totals?.units)],
    ['Products', formatNumber(totals?.products)],
    ['Prices', formatCurrencyWhole(totals?.money)],
    ['Done today', totals ? formatNumber(totals.done_today + extra) : '-'],
  ];
  return (
    <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr 1fr 1.4fr 1.1fr', md: '136px 146px 176px 1fr' }, flex: 1, minWidth: 0 }}>
      {facts.map(([label, value]) => (
        <Box key={label} sx={{ display: { md: 'flex' }, alignItems: 'baseline', gap: 0.75, minWidth: 0, whiteSpace: 'nowrap' }}>
          <Typography component="div" sx={{ fontSize: { xs: 17, md: 22 }, fontWeight: 800, lineHeight: 1.25, fontVariantNumeric: 'tabular-nums' }}>
            {value}
          </Typography>
          <Typography component="div" variant="caption" color="text.secondary">{label}</Typography>
        </Box>
      ))}
    </Box>
  );
}

/** A header that sorts the whole list, most first; a second click is back to the most money. */
function SortHeader({ label, column, sort, setParam, width }: {
  label: string; column: AttentionSort; sort: AttentionSort; setParam: SetParam; width: number;
}) {
  const active = sort === column;
  return (
    <TableCell align="right" sortDirection={active ? 'desc' : false} sx={{ width }}>
      {/* The arrow hangs in the gap at the left, so the word stays over its numbers. */}
      <TableSortLabel active={active} direction="desc" onClick={() => setParam({ sort: active ? null : column, start: null })}
        sx={{ position: 'relative', '& .MuiTableSortLabel-icon': { position: 'absolute', right: '100%', m: 0 } }}>
        {label}
      </TableSortLabel>
    </TableCell>
  );
}

export default function AttentionPage() {
  const theme = useTheme();
  const phone = useIsMobileLayout();
  const wide = useMediaQuery(theme.breakpoints.up(1280)); // room for every column; under that the names would be a few letters
  const roomy = useMediaQuery(theme.breakpoints.up('xl'));
  const [params, setParams] = useSearchParams();
  const { q, category, pick, sort, start } = useMemo(() => readFilters(params), [params]);
  const setParam = useCallback<SetParam>((changes) => {
    setParams((prev) => {
      const next = new URLSearchParams(prev);
      Object.entries(changes).forEach(([key, value]) => (value ? next.set(key, value) : next.delete(key)));
      return next;
    }, { replace: true });
  }, [setParams]);

  const query = { q: q.trim() || undefined, category: category || undefined, pick: pick || undefined, sort, start };
  const { data, isFetching, isError, isPlaceholderData, refetch } = useQuery({
    queryKey: ['retail', 'attention', 'list', query],
    // `asked`: the answer knows what was done before it. What was done after, the page itself keeps saying. A row done
    // between asked and `arrived` may be in its numbers or not: it is not counted once more.
    queryFn: async () => { const asked = Date.now(); return { ...(await getAttention(query)), asked, arrived: Date.now() }; },
    placeholderData: keepPreviousData,
    // Loaded again only when asked. A list is never kept for later: a row done since would look not done.
    gcTime: 0,
    refetchOnReconnect: false,
  });
  const rows = data?.rows ?? NO_ROWS;
  const { work, act, printAgain, undo } = useAttentionWork(rows);
  const asked = data?.asked ?? 0;
  const workOf = (row: AttentionRow): RowWork | undefined => {
    const w = work[row.key];
    return w && (w.busy || w.at >= asked) ? w : undefined;
  };
  const arrived = data?.arrived ?? 0;
  const doneSince = Object.values(work).reduce((n, w) => n + (w.done && w.at >= arrived ? w.done.done : 0), 0);

  const listRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  // The next scan goes in the search box, whatever was clicked last: its Enter must never press Undo or the next page.
  useScanFocus(searchRef, !phone);
  const toTop = useCallback(() => {
    const box = phone ? listRef.current?.closest('main') : listRef.current; // on a phone the whole page scrolls
    if (box) box.scrollTop = 0;
  }, [phone]);
  useEffect(toTop, [toTop, q, category, pick, sort, start]); // another list starts at its top

  const [question, setQuestion] = useState<Question | null>(null);
  const closeQuestion = useCallback(() => setQuestion((prev) => prev && { ...prev, open: false }), []);
  const doRow = useCallback<RowHandlers['act']>((...a) => { closeQuestion(); void act(...a); }, [closeQuestion, act]);
  const doPrint = useCallback<RowHandlers['printAgain']>((...a) => { closeQuestion(); printAgain(...a); }, [closeQuestion, printAgain]);
  const handlers = useMemo<RowHandlers>(() => ({
    act: (row, action, price) => {
      if (row.units_all > MANY_LABELS) setQuestion({ open: true, row, action, price });
      else doRow(row, action, price);
    },
    askPrice: (row, anchor) => setQuestion({ open: true, row, action: 'price', anchor }),
    printAgain: (row, w) => {
      // What a failed print still owes was asked about already.
      if (w.done && !w.owed && w.done.done > MANY_LABELS) setQuestion({ open: true, row, action: w.done.action, again: w });
      else doPrint(row, w);
    },
    undo: (...a) => { void undo(...a); },
  }), [doRow, doPrint, undo]);

  // The filters share the top bar with the clock and the account, and these widths leave those their room: all of them
  // from 1536; from 1280 without the search box, which ends the row of numbers; under that they have a row on the page.
  const search = (
    <SearchBox q={q} setParam={setParam} boxRef={searchRef} phone={phone}
      sx={roomy ? { width: 190, [theme.breakpoints.up(1700)]: { width: 340 } } : wide ? { width: 270 } : { flex: 1, minWidth: 0 }} />
  );
  const categories = (
    <CategorySelect category={category} data={data} setParam={setParam}
      sx={wide ? { width: { lg: 150, xl: 200 } } : { flex: 1, minWidth: 0 }} />
  );
  const filtered = !!(q.trim() || category || pick);
  const instead = isError && !data ? (
    <Stack alignItems="center" spacing={1} sx={{ py: 6 }}>
      <Typography color="error">The list did not load.</Typography>
      <Button onClick={() => void refetch()}>Try again</Button>
    </Stack>
  ) : data && !rows.length ? (
    <Typography color="text.secondary" sx={{ py: 6, textAlign: 'center' }}>
      {filtered ? 'Nothing found here' : 'Nothing needs attention'}
    </Typography>
  ) : null;
  // While a list loads, the one on screen stays but takes no clicks: a row must not change under the pointer.
  const waiting = isFetching ? { opacity: 0.55, pointerEvents: 'none' } as const : undefined;

  // Rows done since the list was loaded have left it: the next page starts that many rows sooner, so it skips none.
  const from = data && !isPlaceholderData ? data.start : start;
  const gone = isPlaceholderData ? 0 : rows.map(workOf).filter((w) => w && (w.done || w.gone || w.busy === 'doing')).length;
  const turn = (to: number) => {
    if (Math.max(0, to) !== start) return setParam({ start: to > 0 ? String(to) : null });
    toTop(); // every row of this page is done: the next ones have moved up into its place
    void refetch();
  };
  const at = data?.start ?? 0;
  const before = Math.ceil(at / PAGE_SIZE); // pages before this one; the first may be a short one
  // Hides the hair of a row that shows over what sticks to the top when a pixel is not whole (125% zoom, a phone).
  const cover = `0 -2px 0 ${theme.palette.background.default}`;

  return (
    <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', mx: -1, ...(phone ? {} : { minHeight: 0, mt: -1.5, mb: -2 }) }}>
      <PageHead>
        {roomy ? search : null}
        {wide ? <>{categories}<PickToggle pick={pick} data={data} setParam={setParam} /></> : null}
        <AiChooseButton phone={phone} />
      </PageHead>
      {phone ? (
        <Box sx={{
          position: 'sticky', top: theme.spacing(-3), zIndex: 2, bgcolor: 'background.default', boxShadow: cover, pt: 1, mt: -1, pb: 0.5,
        }}>
          <Stack direction="row" spacing={1}>{search}{categories}</Stack>
          <Box sx={{ mt: 1 }}><PickToggle pick={pick} data={data} setParam={setParam} full /></Box>
        </Box>
      ) : !wide ? (
        <Stack direction="row" spacing={1} sx={{ mb: 1 }}>{search}{categories}<PickToggle pick={pick} data={data} setParam={setParam} /></Stack>
      ) : null}

      <Stack direction="row" alignItems="center" spacing={1} sx={{ height: { xs: 52, md: 44 }, flexShrink: 0 }}>
        <Numbers totals={data?.totals} extra={doneSince} />
        {isError && data && !phone ? <Typography variant="body2" color="error" noWrap>Did not load</Typography> : null}
        {wide && !roomy ? search : null}
        <IconButton size="small" color={isError ? 'error' : 'default'} aria-label="Load the list again"
          title={isError ? 'Did not load. Load the list again' : 'Load the list again'} onClick={() => void refetch()}>
          <IconRefresh fontSize="small" />
        </IconButton>
      </Stack>
      <Box sx={{ height: 4, mb: 0.5, flexShrink: 0 }}>{isFetching && <LinearProgress />}</Box>

      {phone ? (
        <Box ref={listRef} sx={waiting}>
          {rows.map((row) => <AttentionCard key={row.key} row={row} work={workOf(row)} {...handlers} />)}
          {instead}
        </Box>
      ) : (
        <TableContainer ref={listRef} component={Paper} variant="outlined"
          sx={{ flex: 1, minHeight: 0, overflowX: 'hidden', scrollbarGutter: 'stable' }}>
          <Table size="small" stickyHeader aria-label="Needs attention"
            sx={{
              tableLayout: 'fixed', '& th, & td': { px: 0.75, py: 0, fontVariantNumeric: 'tabular-nums' }, '& .why': { pl: 2 },
              '& th': { height: 40, lineHeight: 1.2, boxShadow: cover },
            }}>
            <TableHead>
              <TableRow>
                {wide ? <TableCell sx={{ width: 54 }} /> : null}
                <TableCell>Product</TableCell>
                <SortHeader label="Units" column="units" sort={sort} setParam={setParam} width={60} />
                <SortHeader label="Price" column="price" sort={sort} setParam={setParam} width={80} />
                {wide ? <TableCell align="right" sx={{ width: 80 }}>Retail</TableCell> : null}
                <SortHeader label="Days" column="days" sort={sort} setParam={setParam} width={56} />
                {wide ? <TableCell align="right" sx={{ width: 50 }}>Sold 90d</TableCell> : null}
                {/* The name and the reason share what is left: a wider screen shows more words of both. */}
                {wide ? <TableCell className="why" sx={{ width: 'clamp(134px, 26vw - 199px, 360px)' }}>Why</TableCell> : null}
                <TableCell sx={{ width: { md: 286, xl: 330 } }} />
              </TableRow>
            </TableHead>
            <TableBody sx={waiting}>
              {rows.map((row) => <AttentionTableRow key={row.key} row={row} work={workOf(row)} wide={wide} {...handlers} />)}
            </TableBody>
          </Table>
          {instead}
        </TableContainer>
      )}
      <Box sx={{ height: 52, flexShrink: 0 }}>
        {data?.count ? (
          <TablePagination
            component="div" count={data.count + before * PAGE_SIZE - at} page={before} rowsPerPage={PAGE_SIZE} rowsPerPageOptions={[PAGE_SIZE]}
            labelDisplayedRows={() => `${formatNumber(at + 1)} to ${formatNumber(Math.min(at + PAGE_SIZE, data.count))} of ${formatNumber(data.count)}`}
            onPageChange={(_e, next) => turn(next > before ? from + PAGE_SIZE - gone : from - PAGE_SIZE)}
          />
        ) : null}
      </Box>
      <AttentionAsk question={question} onClose={closeQuestion} onPrice={handlers.act} onYes={doRow} onPrint={doPrint} />
    </Box>
  );
}
