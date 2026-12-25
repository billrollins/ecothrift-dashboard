/**
 * What happened to the rows of Needs attention since the list was loaded: being done, done (with its labels, for Print
 * again and Undo), done by someone else first, or why not. It is kept on this screen only: a list loaded after a change
 * already has it. Labels that did not print are the exception: when their row leaves the screen, a message keeps them.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { Button, IconButton } from '@mui/material';
import { useSnackbar } from 'notistack';
import {
  actOnAttention, undoAttention, type AttentionDone, type AttentionRow, type PriceLabel, type RetailAction,
} from '../../api/retail.api';
import { IconClose } from '../../icons/ecoIcons';
import { LOAD_PINK, printBinTags } from '../../printing/binTag';
import { printPriceTags } from '../../printing/printTags';
import { printErrorMessage } from '../../services/localPrintService';
import { serverErrorText } from '../../utils/apiError';

export interface RowWork {
  /** What is going on now: the row's buttons are off. */
  busy: '' | 'doing' | 'printing' | 'undoing';
  /** When the server answered (ms). */
  at: number;
  done: AttentionDone | null;
  /** Its labels went to the printer, also when some of them failed. */
  printed: boolean;
  /** The last print did not finish: labels are still owed. */
  owed: boolean;
  /** The price tags a failed print still owes; null: Print again prints every label. */
  left: PriceLabel[] | null;
  /** Someone else did this row first. */
  gone: boolean;
  /** They did not all fit in THE BINS after all: how many do. */
  room: number | null;
  /** What went wrong, in red in the row. */
  problem: string;
}

const IDLE: RowWork = { busy: '', at: 0, done: null, printed: false, owed: false, left: null, gone: false, room: null, problem: '' };
/** What Print is called when all it waits for is the pink roll. */
export const printOwedWords = (work: RowWork) => (work.problem === LOAD_PINK ? 'Print anyway' : 'Print again');

/** Why the server refused, in its own words (else `words`). With no answer nobody knows if it was done: a second try says. */
function refusal(err: unknown, words: string): { answered: boolean; code: string; room: number; text: string } {
  const answer = (err as { response?: { data?: { code?: string; room?: number } } })?.response;
  return {
    answered: !!answer,
    code: answer?.data?.code ?? '',
    room: answer?.data?.room ?? 0,
    text: serverErrorText(answer?.data) ?? (answer ? words : 'No answer. Try again.'),
  };
}

type Printed = Pick<RowWork, 'left' | 'problem'>;

async function printPrices(labels: PriceLabel[]): Promise<Printed> {
  try {
    const { printed, failed, error = '' } = await printPriceTags(labels);
    if (!failed && !error) return { left: null, problem: '' };
    // It stops at the first one that fails, so what is left is the end of the list.
    const left = labels.slice(printed);
    return { left, problem: printed ? `${left.length} of ${labels.length} did not print. ${error}` : error || 'Nothing printed.' };
  } catch (err) {
    return { left: labels, problem: printErrorMessage(err) };
  }
}

async function printPink(row: AttentionRow, done: AttentionDone, anyway: boolean): Promise<Printed> {
  try {
    return { left: null, problem: (await printBinTags(done.bin_tags, `Bins-${row.product_id}`, { anyway })) ?? '' };
  } catch (err) {
    return { left: null, problem: printErrorMessage(err) };
  }
}

export function useAttentionWork(rows: AttentionRow[]) {
  const { enqueueSnackbar, closeSnackbar } = useSnackbar();
  const [work, setWork] = useState<Record<string, RowWork>>({});
  /** `work` as of this moment, also when React has not drawn it yet. */
  const now = useRef(work);
  // One row's labels after the other's, never mixed on the roll. It goes on when the page is left.
  const printer = useRef<Promise<void>>(Promise.resolve());
  // Print anyway, chosen once, holds for the rows after it: nobody has to choose it for every row.
  const anyway = useRef(false);
  /** Rows whose last answer was lost: nobody knows if they were done. */
  const lost = useRef(new Set<string>());
  /** The rows on the screen, by key. */
  const shown = useRef(new Map<string, AttentionRow>());

  /** A message that stays, for a row that is not on the screen: what is wrong, and Print for the labels it still owes. */
  const tell = useCallback((row: AttentionRow, w: RowWork) => {
    enqueueSnackbar(`${row.title}: ${w.problem}`, {
      variant: 'error', persist: true, preventDuplicate: true,
      action: (key) => (
        <>
          {w.owed ? (
            <Button size="small" color="inherit" sx={{ textTransform: 'none', fontWeight: 800 }}
              onClick={() => { closeSnackbar(key); printOwed.current(row, w); }}>
              {printOwedWords(w)}
            </Button>
          ) : null}
          <IconButton size="small" color="inherit" aria-label="Dismiss" onClick={() => closeSnackbar(key)}><IconClose fontSize="small" /></IconButton>
        </>
      ),
    });
  }, [enqueueSnackbar, closeSnackbar]);
  const show = useCallback((next: AttentionRow[]) => {
    const before = shown.current;
    shown.current = new Map(next.map((r) => [r.key, r]));
    before.forEach((row, key) => {
      const w = now.current[key];
      if (w?.owed && !w.busy && !shown.current.has(key)) tell(row, w);
    });
  }, [tell]);
  useEffect(() => show(rows), [show, rows]);
  useEffect(() => () => show([]), [show]); // the page is left

  const set = useCallback((row: AttentionRow, change: Partial<RowWork>) => {
    const next = { ...IDLE, ...now.current[row.key], ...change };
    now.current = { ...now.current, [row.key]: next };
    setWork(now.current);
    // The row left the screen while it worked (another search, another page).
    if (change.problem && !shown.current.has(row.key)) tell(row, next);
  }, [tell]);

  const print = useCallback((row: AttentionRow, done: AttentionDone, labels: PriceLabel[]) => {
    printer.current = printer.current.then(async () => {
      const printed = done.action === 'bins' ? await printPink(row, done, anyway.current) : await printPrices(labels);
      set(row, { busy: '', owed: !!printed.problem, ...printed });
    });
  }, [set]);

  /** Do the row and print its labels, or leave them for Print. A New Price is always sent as the button showed it. */
  const act = useCallback(async (row: AttentionRow, action: RetailAction, newPrice?: string, noTags?: boolean) => {
    set(row, { ...IDLE, busy: 'doing' });
    try {
      const done = await actOnAttention({
        product_id: row.product_id, price: row.price, action, ...(newPrice ? { new_price: newPrice } : {}),
      });
      lost.current.delete(row.key);
      set(row, { busy: noTags ? '' : 'printing', at: Date.now(), done, printed: !noTags });
      if (!noTags) print(row, done, done.labels);
    } catch (err) {
      const { answered, code, room, text } = refusal(err, 'Not done. Try again.');
      const gone = code === 'GONE';
      // Done already, by the click whose answer was lost: its labels never came.
      const problem = !gone ? text : lost.current.has(row.key) ? 'Done, but no labels printed' : '';
      if (answered) lost.current.delete(row.key);
      else lost.current.add(row.key);
      set(row, { busy: '', at: Date.now(), gone, room: code === 'BINS_ROOM' ? room : null, problem });
    }
  }, [print, set]);

  const printAgain = useCallback((row: AttentionRow, { done, left, problem }: RowWork) => {
    if (!done) return;
    if (problem === LOAD_PINK) anyway.current = true;
    set(row, { busy: 'printing', printed: true, problem: '' });
    print(row, done, left ?? done.labels);
  }, [print, set]);
  const printOwed = useRef(printAgain);

  const undo = useCallback(async (row: AttentionRow, { done }: RowWork) => {
    if (!done) return;
    set(row, { busy: 'undoing', problem: '' });
    try {
      const { undone, skipped } = await undoAttention({ action: done.action, item_ids: done.item_ids, old_price: done.old_price });
      if (undone) set(row, { ...IDLE, at: Date.now(), problem: skipped ? `${skipped} sold or changed since` : '' });
      else set(row, { busy: '', problem: 'All sold or changed since' });
    } catch (err) {
      set(row, { busy: '', problem: refusal(err, 'Not undone. Try again.').text });
    }
  }, [set]);

  return { work, act, printAgain, undo };
}
