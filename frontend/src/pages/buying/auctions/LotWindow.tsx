/**
 * One lot's work window on a computer: the same size and the same places for every lot. Left: what it is, his number,
 * what that number does, the next step. Right: every line. Lots opened before stay as tabs; the arrows walk the list.
 */
import { useEffect, useRef, useState } from 'react';
import { CircularProgress, Dialog } from '@mui/material';
import { styled } from '@mui/material/styles';
import type { Lot, LotDetail } from '../../../types/buying.types';
import { Cross } from './bits';
import { c, CUT, NARROW, SHORT } from './look';
import { bidOf, Closes, Foot, Go, Identity, MaxBox, Money, Note, Numbers, ReceiptTable, WatchPass } from './LotMoney';
import { Proof } from './LotProof';
import { leftText, msLeft, phaseOf, URGENT_MS, words } from './lots';
import { useGetManifest, useLot, useNow, type Mark } from './useAuctions';

export interface Tab { id: number; name: string; ends: string | null; closed: boolean; mine: boolean }

interface Props {
  id: number;
  /** The row behind, so the window has its lot before the lines arrive. */
  row: Lot | undefined;
  tabs: Tab[];
  /** The loaded lot fills its tab: one opened from a link may not be in the list, and a late bid moves the end. */
  onTabOf: (tab: Tab) => void;
  onTab: (id: number) => void;
  onCloseTab: (id: number) => void;
  onStep: (by: 1 | -1) => void;
  canStep: { back: boolean; next: boolean };
  onClose: () => void;
  onMark: Mark;
  onFiles: (files: File[], lot?: number) => void;
  isOwner: boolean;
  loggedIn: boolean;
}

const Shell = styled('div')({
  height: '100%', display: 'grid', gridTemplateRows: '42px minmax(0,1fr)',
  '& .tabs': { background: '#ECEEEB', display: 'flex', alignItems: 'flex-end', gap: 3, padding: '0 8px 0 10px', minWidth: 0, fontSize: 13, fontVariantNumeric: 'tabular-nums' },
  '& .tab': { display: 'flex', alignItems: 'center', height: 34, flex: '0 1 250px', minWidth: 96, borderRadius: '8px 8px 0 0', color: c.mid },
  '& .tab:hover': { background: '#F6F7F5' },
  '& .tab.on': { background: '#fff', color: c.ink, fontWeight: 600 },
  '& .tab button': { font: 'inherit', color: 'inherit', border: 0, background: 'none', cursor: 'pointer', height: 34, padding: '0 0 0 12px', textAlign: 'left', flex: 1, minWidth: 0, ...CUT },
  '& .tab small': { font: 'inherit', fontWeight: 500, color: c.soft, whiteSpace: 'nowrap', padding: '0 4px 0 8px', flex: 'none' },
  '& .tab small.soon': { color: c.red, fontWeight: 700 },
  '& .tab button.x': { flex: 'none', width: 24, height: 22, padding: 0, marginRight: 5, borderRadius: 5, display: 'grid', placeItems: 'center', color: c.soft },
  '& .tab button.x:hover': { background: '#DFE3DE', color: c.ink },
  '& .gap': { flex: 1 },
  '& .step': { width: 34, height: 34, border: 0, borderRadius: 8, background: 'none', display: 'grid', placeItems: 'center', cursor: 'pointer', color: c.mid, marginBottom: 4, flex: 'none' },
  '& .step:hover': { background: '#DFE3DE' },
  '& .step:disabled': { color: '#B4BAB5', background: 'none', cursor: 'default' },
  '& .body': { display: 'grid', gridTemplateColumns: '396px minmax(0,1fr)', minHeight: 0, [NARROW]: { gridTemplateColumns: '364px minmax(0,1fr)' } },
  '& .left': { borderRight: `1px solid ${c.line}`, display: 'flex', flexDirection: 'column', minHeight: 0, padding: '14px 20px 16px', [SHORT]: { padding: '10px 20px 12px' } },
  '& .mid': { flex: 1, minHeight: 0, overflowX: 'hidden', overflowY: 'auto', margin: '0 -20px', padding: '0 20px' },
  '& .foot': { paddingTop: 12, [SHORT]: { paddingTop: 8 } },
  '& .load': { display: 'grid', placeItems: 'center', color: c.soft },
});

const Chevron = ({ back }: { back?: boolean }) => (
  <svg width="9" height="14" viewBox="0 0 9 14" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
    <path d={back ? 'M7.5 1.5L2 7l5.5 5.5' : 'M1.5 1.5L7 7l-5.5 5.5'} />
  </svg>
);

export const tabOf = (lot: Lot): Tab => ({ id: lot.id, name: `${lot.seller} · ${words(lot)}`, ends: lot.ends, closed: lot.closed, mine: lot.mine });

function Tabs({ id, tabs, onTab, onCloseTab }: Pick<Props, 'id' | 'tabs' | 'onTab' | 'onCloseTab'>) {
  const now = useNow(15_000);
  return tabs.map((tab) => {
    const asked = tab.mine || tab.id === id;
    const soon = phaseOf(tab, now, asked) !== 'closed' && msLeft(tab.ends, now) < URGENT_MS;
    return (
      <div key={tab.id} className={`tab${tab.id === id ? ' on' : ''}`}>
        <button type="button" title={tab.name} aria-current={tab.id === id} onClick={() => onTab(tab.id)}>{tab.name}</button>
        <small className={soon ? 'soon' : ''}>{tab.ends ? leftText(tab, now, 0, asked) : ''}</small>
        <button type="button" className="x" aria-label={`Close ${tab.name}`} onClick={() => onCloseTab(tab.id)}><Cross size={11} /></button>
      </div>
    );
  });
}

/** He is writing, so the arrows are his; not in the max box before he touches it (it has the focus from the start). */
const isTyping = (el: EventTarget | null) => el instanceof HTMLElement && /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) && !el.dataset.steps;

function Left({ detail, typed, onTyped, onMark, isOwner, loggedIn }: {
  detail: LotDetail; typed: string | null; onTyped: (text: string | null) => void; onMark: Mark; isOwner: boolean; loggedIn: boolean;
}) {
  const { lot } = detail;
  const note = useRef<HTMLInputElement>(null);
  const get = useGetManifest();
  const bid = bidOf(lot, typed);
  const typing = { detail, typed, onTyped, onMark };
  return (
    <>
      <Money className="mid">
        <MaxBox {...typing} autoFocus onDone={() => note.current?.focus()} />
        <ReceiptTable detail={detail} bid={bid} onMark={onMark} canQuote={isOwner && loggedIn} />
        <Closes detail={detail} bid={bid} />
      </Money>
      <Foot className="foot">
        <Note lot={lot} onMark={onMark} inputRef={note} />
        <Go {...typing} isOwner={isOwner} loggedIn={loggedIn} asking={get.isPending} onAsk={() => get.mutate(lot.id)} />
        <WatchPass lot={lot} live={detail.live} onMark={onMark} />
      </Foot>
    </>
  );
}

export default function LotWindow({ id, row, tabs, onTabOf, onTab, onCloseTab, onStep, canStep, onClose, onMark, onFiles, isOwner, loggedIn }: Props) {
  const query = useLot(id, row);
  const detail = query.data;
  const lot = detail?.lot ?? row;
  // What he types is a try until he sets it; another lot starts clean.
  const [typed, setTyped] = useState<{ id: number; text: string | null }>({ id, text: null });
  const text = typed.id === id ? typed.text : null;
  useEffect(() => { if (lot) onTabOf(tabOf(lot)); }, [lot, onTabOf]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (isTyping(e.target) || e.altKey || e.ctrlKey || e.metaKey) return;
      const by = e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : 0;
      if (!by || !(by < 0 ? canStep.back : canStep.next)) return;
      e.preventDefault();
      onStep(by);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [canStep.back, canStep.next, onStep]);

  return (
    <Dialog
      open onClose={onClose} maxWidth={false} transitionDuration={0} aria-label={lot ? tabOf(lot).name : 'Lot'}
      slotProps={{ paper: { sx: { width: 'min(1480px, calc(100vw - 56px))', height: 'min(960px, calc(100vh - 44px))', maxHeight: 'none', m: 0, borderRadius: '12px', overflow: 'hidden' } } }}
    >
      <Shell>
        <div className="tabs">
          <Tabs id={id} tabs={tabs} onTab={onTab} onCloseTab={onCloseTab} />
          <div className="gap" />
          <button type="button" className="step" aria-label="Previous lot" disabled={!canStep.back} onClick={() => onStep(-1)}><Chevron back /></button>
          <button type="button" className="step" aria-label="Next lot" disabled={!canStep.next} onClick={() => onStep(1)}><Chevron /></button>
          <button type="button" className="step" aria-label="Close" onClick={onClose}><Cross size={17} /></button>
        </div>
        <div className="body">
          <section className="left">
            {lot && <Money><Identity lot={lot} /><Numbers lot={lot} /></Money>}
            {detail ? <Left key={id} detail={detail} typed={text} onTyped={(t) => setTyped({ id, text: t })} onMark={onMark} isOwner={isOwner} loggedIn={loggedIn} /> : <div className="mid" />}
          </section>
          {detail ? <Proof key={id} detail={detail} top={bidOf(detail.lot, text).value} onFiles={(files) => onFiles(files, id)} />
            : <section className="load">{query.isError ? 'This lot did not load' : <CircularProgress size={26} color="inherit" />}</section>}
        </div>
      </Shell>
    </Dialog>
  );
}
