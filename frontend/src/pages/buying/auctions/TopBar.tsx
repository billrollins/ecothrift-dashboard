/** The page's controls, on the app's one top line: views, seller, category, search, and what feeds the page (B-Stock). */
import { useRef, useState } from 'react';
import { CircularProgress, Menu, MenuItem, Popover } from '@mui/material';
import { styled } from '@mui/material/styles';
import { useSnackbar } from 'notistack';
import { Link } from 'react-router-dom';
import { PageHead } from '../../../components/layout/PageHead';
import { IconSearch, IconUpload } from '../../../icons/ecoIcons';
import type { BuyingStepName, DailyBuying, LiveLots } from '../../../types/buying.types';
import { BSTOCK_LOGIN_URL, bstockBookmarklet, rememberBstockReturn } from '../../routines/runners/bstockHandoff';
import { Cross, Out } from './bits';
import { c, CUT, TABULAR } from './look';
import { age, endsAt, loginMinutes, readAt, seenAt, VIEW_LABEL, viewsOf, type Filters, type View } from './lots';

/** Prices older than this mean the ten-minute check is not running. */
const PRICES_LATE_MS = 40 * 60_000;

/** What the app's top bar leaves the page beside the menu (251 px), the clock, the bell and his name, so they keep their size. */
const Room = styled('div')({ containerType: 'inline-size', width: 'min(960px, calc(100vw - 622px))', minWidth: 0, flexShrink: 1 });

/** The controls by the room there is: tighter, then without the B-Stock words (its dot stays) and the counts, then the picks and the search box give way. A pick in use always stays. */
const Bar = styled('div')({
  overflowX: 'auto', scrollbarWidth: 'none',
  display: 'flex', alignItems: 'center', gap: 8, minWidth: 0, fontSize: 13, color: c.mid, ...TABULAR,
  '& button': { font: 'inherit', color: 'inherit', cursor: 'pointer' },
  '& .views': { display: 'flex', gap: 2, flex: 'none' },
  '& .views button': { height: 36, border: 0, borderRadius: 8, background: 'none', padding: '0 10px', fontWeight: 600, whiteSpace: 'nowrap' },
  // Two digits wide from the start, so nothing moves when the counts arrive.
  '& .views button span': { display: 'inline-block', marginLeft: 5, minWidth: '2ch', textAlign: 'left', fontWeight: 500, color: c.soft },
  '& .views button.all span': { minWidth: '3ch' },
  '& .views button:hover': { background: c.hover },
  '& .views button.on, & .views button.on span': { background: c.greenWash, color: c.greenDark },
  '& .pick, & .find': { height: 36, border: `1px solid ${c.line}`, borderRadius: 8, background: '#fff', display: 'flex', alignItems: 'center' },
  '& .pick': { padding: '0 10px', gap: 6, fontWeight: 600, whiteSpace: 'nowrap', maxWidth: 160, flex: 'none' },
  '& .pick:hover': { background: c.hover },
  // One width whatever he picks, so nothing beside it moves.
  '& .pick.menu': { justifyContent: 'space-between' },
  '& .pick.seller': { width: 120 },
  '& .pick.category': { width: 150 },
  '& .pick.on': { background: c.greenWash, borderColor: c.greenEdge, color: c.greenDark },
  '& .pick span': { minWidth: 0, ...CUT },
  // As wide as its longest words, so nothing beside it moves.
  '& .pick small': { font: 'inherit', fontWeight: 500, color: c.soft, minWidth: 72, textAlign: 'left' },
  '& .pick small.late': { color: c.amber, fontWeight: 600 },
  '& .pick i': { width: 8, height: 8, borderRadius: 4, background: c.grayBar, flex: 'none' },
  '& .pick i.live': { background: c.green },
  '& .pick i.late': { background: '#D9921A' },
  '& .find': { flex: '0 1 190px', minWidth: 60, padding: '0 4px 0 9px', gap: 6, color: c.soft },
  '& .find:focus-within': { borderColor: c.green },
  '& .find input': { border: 0, outline: 0, background: 'none', font: 'inherit', color: c.ink, width: '100%', minWidth: 0 },
  '& .find button': { border: 0, background: 'none', width: 24, height: 28, display: 'grid', placeItems: 'center', padding: 0, flex: 'none' },
  '@container (max-width: 879px)': { gap: 6, '& .views button': { padding: '0 8px' }, '& .pick': { padding: '0 9px' }, '& .pick.seller': { width: 108 }, '& .pick.category': { width: 128 } },
  '@container (max-width: 789px)': { '& .pick small': { display: 'none' } },
  '@container (max-width: 731px)': {
    gap: 5, '& .views button': { padding: '0 7px' }, '& .pick': { padding: '0 8px' }, '& .pick.seller': { width: 80 }, '& .pick.category': { width: 98 }, '& .find': { minWidth: 54 },
  },
  '@container (max-width: 651px)': {
    // The search box gives way first, then the picks.
    '& .views button span, & .views button.all span': { display: 'none' }, '& .pick.menu': { flex: '0 1 auto', minWidth: 44 }, '& .find': { minWidth: 40, flexShrink: 20 },
  },
  // Half a screen, beside B-Stock: the search box stays longest, because it finds a seller too and takes a pasted link.
  '@container (max-width: 455px)': {
    gap: 3, '& .views button': { padding: '0 5px' }, '& .pick.category:not(.on)': { display: 'none' }, '&:has(.pick.category.on) .find:not(:has(button))': { display: 'none' },
  },
  '@container (max-width: 400px)': { '& .pick.seller:not(.on)': { display: 'none' }, '&:has(.pick.menu.on) .find:not(:has(button))': { display: 'none' } },
});

const Down = () => (
  <svg width="9" height="6" viewBox="0 0 9 6" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden><path d="M1 1l3.5 3.5L8 1" /></svg>
);

const MENU = { paper: { sx: { mt: 0.75, borderRadius: '10px', '& .MuiMenuItem-root': { fontSize: 13, minHeight: 32, ...TABULAR } } } } as const;

export interface TopBarProps {
  data: LiveLots | undefined;
  daily: DailyBuying | undefined;
  filters: Filters;
  counts: Record<View, number>;
  onFilters: (next: Partial<Filters>) => void;
  onFiles: (files: File[]) => void;
  onRun: () => void;
  isOwner: boolean;
  now: number;
}

export function Search({ text, onText, className = 'find' }: { text: string; onText: (text: string) => void; className?: string }) {
  return (
    <label className={className}>
      <IconSearch style={{ fontSize: 17 }} />
      <input value={text} placeholder="Search" aria-label="Search lots, or paste a B-Stock link" onChange={(e) => onText(e.target.value)} />
      {text && <button type="button" aria-label="Clear the search" onClick={() => onText('')}><Cross size={12} /></button>}
    </label>
  );
}

function Seller({ data, filters, onFilters }: Pick<TopBarProps, 'data' | 'filters' | 'onFilters'>) {
  const [at, setAt] = useState<HTMLElement | null>(null);
  const sellers = new Map<string, { name: string; count: number }>();
  for (const lot of data?.lots ?? []) {
    const s = sellers.get(lot.seller_slug) ?? { name: lot.seller, count: 0 };
    sellers.set(lot.seller_slug, { ...s, count: s.count + 1 });
  }
  const pick = (seller: string) => { setAt(null); onFilters({ seller }); };
  const row = (slug: string, name: string, count: number) => (
    <MenuItem key={slug} selected={filters.seller === slug} onClick={() => pick(slug)} sx={{ justifyContent: 'space-between', gap: 4 }}>
      {name}<span style={{ color: c.soft }}>{count}</span>
    </MenuItem>
  );
  return (
    <>
      <button type="button" className={`pick menu seller${filters.seller ? ' on' : ''}`} aria-haspopup="menu" onClick={(e) => setAt(e.currentTarget)}>
        <span>{filters.seller ? sellers.get(filters.seller)?.name ?? filters.seller : 'Seller'}</span><Down />
      </button>
      <Menu open={!!at} anchorEl={at} onClose={() => setAt(null)} slotProps={MENU}>
        {row('', 'All sellers', data?.lots.length ?? 0)}
        {[...sellers].sort((a, b) => b[1].count - a[1].count).map(([slug, s]) => row(slug, s.name, s.count))}
      </Menu>
    </>
  );
}

const CATS = { display: 'grid', gridTemplateColumns: '1fr 44px 84px 92px', gap: 1, '& span': { textAlign: 'right', color: c.soft } } as const;

/** What we are short of comes first: fewest weeks on the shelf at the pace we sell it. */
function Category({ data, filters, onFilters }: Pick<TopBarProps, 'data' | 'filters' | 'onFilters'>) {
  const [at, setAt] = useState<HTMLElement | null>(null);
  const facts = data?.categories.filter((x) => x.lots > 0) ?? [];
  const pick = (category: string) => { setAt(null); onFilters({ category }); };
  return (
    <>
      <button type="button" className={`pick menu category${filters.category ? ' on' : ''}`} aria-haspopup="menu" onClick={(e) => setAt(e.currentTarget)}>
        <span>{filters.category ? facts.find((x) => x.name === filters.category)?.short ?? filters.category : 'Category'}</span><Down />
      </button>
      <Menu open={!!at} anchorEl={at} onClose={() => setAt(null)} slotProps={MENU}>
        <MenuItem disabled sx={{ ...CATS, opacity: '1 !important', fontWeight: 600, fontSize: '12px !important', width: 400 }}>
          <b style={{ fontWeight: 600 }}>Category</b><span>Lots</span><span>Sold a week</span><span>Weeks here</span>
        </MenuItem>
        <MenuItem selected={!filters.category} onClick={() => pick('')} sx={CATS}>All<span>{data?.lots.length ?? 0}</span><span /><span /></MenuItem>
        {facts.map((x) => (
          <MenuItem key={x.name} selected={filters.category === x.name} onClick={() => pick(x.name)} sx={CATS}>
            {x.short}<span>{x.lots}</span><span>{x.week}</span>
            <span style={x.weeks != null && x.weeks < 8 ? { color: c.greenDark, fontWeight: 700 } : undefined}>{x.weeks ?? '–'}</span>
          </MenuItem>
        ))}
      </Menu>
    </>
  );
}

const STEPS: [BuyingStepName, string][] = [['orders', 'Orders'], ['prep', 'Preprocessing'], ['manifests', 'Manifests'], ['lots', 'Lots']];
/** Where a step's POs open: the order, and the page where its prices are checked and it is sent on. */
const OPENS: Partial<Record<BuyingStepName, string>> = { orders: '/inventory/orders', prep: '/prep/steps' };

const Feed = styled('div')({
  width: 460, fontSize: 13, color: c.ink, padding: '6px 18px 16px', ...TABULAR,
  '& .row': { display: 'grid', gridTemplateColumns: '100px 1fr auto', alignItems: 'center', gap: 8, minHeight: 34, borderBottom: `1px solid ${c.hair}` },
  '& .row.top': { minHeight: 52 },
  '& .row.end': { borderBottom: 0, minHeight: 48 },
  '& .row b': { fontWeight: 600 },
  '& .row span': { color: c.mid },
  '& .row span.wait': { color: c.amber, fontWeight: 600 },
  '& .row span.good': { color: c.greenDark, fontWeight: 600 },
  '& .row > a': { color: c.greenDark, fontWeight: 600, textDecoration: 'none', whiteSpace: 'nowrap' },
  '& .row > a:hover': { textDecoration: 'underline' },
  '& button, & a.btn': {
    font: 'inherit', fontWeight: 600, height: 34, borderRadius: 8, border: `1px solid ${c.greenEdge}`, background: '#fff', color: c.greenDark, padding: '0 13px',
    display: 'inline-flex', alignItems: 'center', gap: 7, cursor: 'pointer', textDecoration: 'none',
  },
  '& button:hover': { background: c.greenWash },
  '& button:disabled': { color: c.soft, borderColor: c.line, background: '#fff', cursor: 'default' },
  '& button.main': { background: c.green, borderColor: c.green, color: '#fff' },
  '& button.main:hover': { background: '#27692B' },
  '& .mark': { color: c.soft, fontSize: 12, cursor: 'grab', textDecoration: 'underline' },
  '& .drop': {
    width: '100%', height: 84, justifyContent: 'center', borderStyle: 'dashed', borderColor: '#A9BDAA', background: '#F9FBF9', marginTop: 4, flexDirection: 'column', gap: 4,
  },
  '& .notes': { maxHeight: 168, overflowY: 'auto', marginTop: 12 },
  '& .notes p': { margin: 0, padding: '5px 0', borderTop: `1px solid ${c.hair}`, fontSize: 12.5, lineHeight: '17px', overflowWrap: 'anywhere' },
});

/** Opens B-Stock in a new tab; there his bookmark hands Dash the login (about an hour), and the buying round starts. */
export function sendLogin(): void {
  rememberBstockReturn(`${window.location.pathname}${window.location.search}`);
  window.open(BSTOCK_LOGIN_URL, '_blank', 'noopener');
}

export function BstockFeed({ data, daily, onFiles, onRun, isOwner, now }: Pick<TopBarProps, 'data' | 'daily' | 'onFiles' | 'onRun' | 'isOwner' | 'now'>) {
  const file = useRef<HTMLInputElement>(null);
  const { enqueueSnackbar } = useSnackbar();
  const bookmark = bstockBookmarklet(window.location.origin);
  const copy = () => void navigator.clipboard?.writeText(bookmark).then(() => enqueueSnackbar('Bookmark address copied', { variant: 'info' })).catch(() => undefined);
  const run = daily?.run;
  const minutes = loginMinutes(daily, now);
  const live = minutes > 0;
  const notes = run?.steps.flatMap((step) => step.notes) ?? [];
  return (
    <Feed>
      <div className="row top">
        <b>Login</b>
        <span className={live ? 'good' : 'wait'}>{live ? `${minutes} min left` : 'Off'}</span>
        {isOwner && <button type="button" className={live ? '' : 'main'} onClick={sendLogin}>Send login <Out /></button>}
      </div>
      <div className="row"><b>Prices</b><span className={isLate(data, now) || pausedText(daily, now) ? 'wait' : ''}>{age(readAt(data), now)}{pausedText(daily, now)}</span></div>
      {STEPS.map(([name, label]) => {
        const step = run?.steps.find((s) => s.name === name);
        const doing = run?.running && !step;
        const to = OPENS[name];
        const pos = step?.orders ?? [];
        return (
          <div key={name} className="row">
            <b>{label}</b>
            <span className={step && step.status !== 'ok' ? 'wait' : ''}>{step?.text ?? (doing ? '…' : '–')}{step?.at && `, ${seenAt(step.at, now)}`}</span>
            {to && pos.length > 0 && <Link to={pos.length === 1 ? `${to}/${pos[0].id}` : to}>{pos.length === 1 ? pos[0].order_number : 'Open'}</Link>}
          </div>
        );
      })}
      <div className="row end">
        <span style={{ gridColumn: '1 / 3' }}>
          {run?.running ? 'Running' : daily?.off ? <span className="wait">Daily round off</span> : !run ? 'Not run yet' : run.finished_at ? `Ran ${endsAt(run.finished_at, now)}` : <span className="wait">Stopped</span>}
          {isOwner && (
            <>
              {' · '}
              {/* The bookmark he taps on B-Stock: dragged to the bookmarks bar once per browser. A phone cannot drag: a tap copies its address. */}
              <a
                className="mark" title="Drag to your bookmarks bar" onClick={(e) => { e.preventDefault(); copy(); }}
                ref={(el) => el?.setAttribute('href', bookmark)}
              >
                Send to Eco-Thrift
              </a>
            </>
          )}
        </span>
        {isOwner && <button type="button" disabled={!run ? false : run.running} onClick={onRun}>{run?.running && <CircularProgress size={13} color="inherit" />}Run now</button>}
      </div>
      <button type="button" className="drop" onClick={() => file.current?.click()}><IconUpload style={{ fontSize: 20 }} />Drop manifests</button>
      <input ref={file} type="file" accept=".csv,text/csv" multiple hidden onChange={(e) => { onFiles([...(e.target.files ?? [])]); e.target.value = ''; }} />
      {/* What did not go in, and why. Last, so it moves nothing when it comes. */}
      {notes.length > 0 && <div className="notes">{notes.map((note, i) => <p key={i}>{note}</p>)}</div>}
    </Feed>
  );
}

function isLate(data: LiveLots | undefined, now: number): boolean {
  const read = readAt(data);
  return !!data && (!read || now - Date.parse(read) > PRICES_LATE_MS);
}

/** Why the prices are not read right now. */
function pausedText(daily: DailyBuying | undefined, now: number): string {
  if (daily?.calls?.off) return ', switched off';
  return daily?.calls?.paused_until ? `, paused to ${endsAt(daily.calls.paused_until, now)}` : '';
}

/** What the pill says, the most pressing first. */
export function feedState(data: LiveLots | undefined, daily: DailyBuying | undefined, now: number): { text: string; tone: '' | 'live' | 'late' } {
  if (daily?.run?.running) return { text: 'running', tone: 'live' };
  if (daily?.calls?.off) return { text: 'switched off', tone: 'late' };
  if (isLate(data, now)) return { text: age(readAt(data), now).replace(' ago', ' old'), tone: 'late' };
  if (daily?.run?.steps.some((step) => step.status === 'failed')) return { text: 'problem', tone: 'late' };
  const minutes = loginMinutes(daily, now);
  return minutes > 0 ? { text: `${minutes} min`, tone: 'live' } : { text: 'login off', tone: '' };
}

export default function TopBar(props: TopBarProps) {
  const { data, daily, filters, counts, onFilters, now } = props;
  const [at, setAt] = useState<HTMLElement | null>(null);
  const feed = feedState(data, daily, now);
  const views = viewsOf(filters.view, counts.buy_now);
  const tab = (view: View) => (
    <button key={view} type="button" role="tab" aria-selected={filters.view === view} className={`${view}${filters.view === view ? ' on' : ''}`} onClick={() => onFilters({ view })}>
      {VIEW_LABEL[view]}<span>{data ? counts[view] : '\u00a0'}</span>
    </button>
  );
  return (
    <PageHead>
      <Room><Bar>
        <div className="views" role="tablist" aria-label="Lots">
          {views.filter((view) => view !== 'buy_now').map(tab)}
        </div>
        <Seller data={data} filters={filters} onFilters={onFilters} />
        <Category data={data} filters={filters} onFilters={onFilters} />
        <Search text={filters.text} onText={(text) => onFilters({ text })} />
        <button type="button" className="pick" style={{ maxWidth: 220 }} aria-haspopup="dialog" onClick={(e) => setAt(e.currentTarget)}>
          <i className={feed.tone} />B-Stock<small className={feed.tone === 'late' ? 'late' : ''}>{feed.text}</small>
        </button>
        {/* At the end, where it moves nothing when the first one comes. */}
        {views.includes('buy_now') && <div className="views">{tab('buy_now')}</div>}
        <Popover
          open={!!at} anchorEl={at} onClose={() => setAt(null)} anchorOrigin={{ vertical: 'bottom', horizontal: 'left' }}
          slotProps={{ paper: { sx: { mt: 0.75, borderRadius: '12px' } } }}
        >
          <BstockFeed {...props} onFiles={(files) => { setAt(null); props.onFiles(files); }} />
        </Popover>
      </Bar></Room>
    </PageHead>
  );
}
