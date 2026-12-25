/**
 * What Quick reprice does with a scan: change the item, print its label, and later switch, undo or print again. One job
 * at a time, so the labels come out in the order the tags were scanned; the scan box never waits for any of it.
 *
 * None of it belongs to the page on screen: a page that is left goes on, and the page that comes back shows the same work.
 */
import { useMemo, useState } from 'react';
import type { BinItemInfo } from '../../api/bins.api';
import { getItems, quickReprice, type QuickRepriceType } from '../../api/inventory.api';
import { chooseForItem, switchChoice, undoAttention } from '../../api/retail.api';
import type { Item, ItemStatus } from '../../types/inventory.types';
import { serverErrorText } from '../../utils/apiError';
import {
  addScan, changeScan, chosenLabel, codeOf, forgetToday, needsPink, oldPriceLabel, priceLabel, printScanLabel, sameScan, scansNow,
  setTurn, useToday, type RepriceAs, type Scan,
} from './quickReprice';

const QUICK_REPRICE_ALLOWED_STATUSES = new Set<ItemStatus>(['intake', 'processing', 'on_shelf', 'returned']);

let queue: Promise<void> = Promise.resolve();
/** Print anyway, chosen once, holds until the browser loads Dash anew: nobody has to choose it for every pink label. */
let anyway = false;
/** The scan whose label prints right now: it is not finished before that. */
let printing: number | null = null;

/** What a reload of the browser does. For tests. */
export function startOver() {
  [queue, anyway, printing] = [Promise.resolve(), false, null];
  forgetToday();
}

function formatStatusLabel(status: string): string {
  return status.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

async function findItem(sku: string): Promise<Item | undefined> {
  const { data } = await getItems({ sku, page_size: 5 });
  return data.results?.[0];
}
const whoOf = (item: Item): Partial<Scan> => ({ itemId: item.id, sku: item.sku, title: item.product_title || item.title });

/** Why it was not done, in the server's words and code. With no answer at all nobody knows if it was done. */
function problemOf(err: unknown): { code: string; text: string; bin?: BinItemInfo | null } {
  const answer = (err as { response?: { data?: { code?: string; bin?: BinItemInfo | null } } })?.response;
  return {
    code: answer?.data?.code ?? '',
    text: serverErrorText(answer?.data) ?? (answer ? 'Not done. Try again.' : 'No answer. Check its Price, then try again.'),
    bin: answer?.data?.bin,
  };
}

function inTurn(job: () => Promise<void>) {
  // A job that breaks never holds up the scans after it.
  queue = queue.then(job).catch(() => undefined);
}

async function print(id: number) {
  const sku = scansNow().find((s) => s.id === id)?.sku;
  // The label of the item's newest scan: an older row never prints a Price the item no longer has.
  const label = scansNow().find((s) => s.sku === sku && s.label)?.label;
  if (!label) return;
  printing = id;
  const error = await printScanLabel(label, anyway);
  printing = null;
  changeScan(id, { unprinted: !!error, note: error });
}

/** Done: say so at once, then print its label. */
async function finish(id: number, part: Partial<Scan>) {
  changeScan(id, { ...part, state: 'done', doneAt: Date.now(), problem: null, unprinted: false, note: '' });
  await print(id);
}
const fail = (id: number, code: string, text: string, part: Partial<Scan> = {}) =>
  changeScan(id, { ...part, state: 'problem', problem: { code, text } });

async function choose(id: number, sku: string) {
  try {
    const done = await chooseForItem({ sku });
    await finish(id, { chosen: done, itemId: done.item_id, sku: done.sku, title: done.title, label: chosenLabel(done) });
  } catch (err) {
    const { code, text, bin } = problemOf(err);
    // The sold window needs the item; the answer has only the code.
    const item = code === 'ITEM_SOLD' ? await findItem(sku).catch(() => undefined) : undefined;
    if (item) changeScan(id, { ...whoOf(item), state: 'sold' });
    // Already in THE BINS: its label can print again.
    else fail(id, code, text, bin ? { sku: bin.sku, title: bin.title, label: { kind: 'bin', tag: bin.tag } } : {});
  }
}

async function reprice(id: number, sku: string, type: QuickRepriceType, { value, min }: RepriceAs) {
  try {
    const item = await findItem(sku);
    if (!item) return fail(id, 'NOT_FOUND', `Item not found: ${sku}`);
    if (item.status === 'sold') return changeScan(id, { ...whoOf(item), state: 'sold' });
    if (!QUICK_REPRICE_ALLOWED_STATUSES.has(item.status)) {
      return fail(id, 'NOT_ACTIVE', `Its status is ${formatStatusLabel(item.status)}. Nothing changed.`, whoOf(item));
    }
    changeScan(id, whoOf(item));
    const { data: done } = await quickReprice(item.id, { discount_type: type, discount_value: value, min_price: min });
    await finish(id, { repriced: done, sku: done.sku, title: done.title, label: priceLabel(done, done.new_price) });
  } catch (err) {
    const { code, text } = problemOf(err);
    fail(id, code, text);
  }
}

const run = (id: number, sku: string, as: RepriceAs) => inTurn(() => {
  setTurn(id);
  return as.mode === 'ai' ? choose(id, sku) : reprice(id, sku, as.mode, as);
});

/** Change a scan that was done. When that fails it stays as it was and says why. */
function redo(scan: Scan, job: () => Promise<void>) {
  changeScan(scan.id, { state: 'working', unprinted: false, note: '' });
  inTurn(() => job().catch((err) => changeScan(scan.id, { state: 'done', note: problemOf(err).text })));
}

/** The item's other scans that show this same choice: the tag was scanned again, and only its label came out. */
const sameChoice = ({ id, chosen }: Scan) => scansNow().filter((s) => s.id !== id && s.state === 'done' && s.chosen && chosen
  && s.chosen.item_id === chosen.item_id && s.chosen.action === chosen.action
  && s.chosen.old_price === chosen.old_price && s.chosen.new_price === chosen.new_price);

/** The other choice instead. */
function switchTo(scan: Scan) {
  const other = scan.chosen?.other;
  if (!other) return;
  redo(scan, async () => {
    const done = await switchChoice({
      sku: scan.sku, to: other.action, ...(other.action === 'price' && other.new_price ? { new_price: other.new_price } : {}),
    });
    sameChoice(scan).forEach((s) => changeScan(s.id, { chosen: { ...done, repeat: true }, label: chosenLabel(done) }));
    await finish(scan.id, { chosen: done, label: chosenLabel(done) });
  });
}

/** Back to its old Price, or out of THE BINS. Print again then prints its old price tag. */
function undo(scan: Scan) {
  const { chosen } = scan;
  if (!chosen) return;
  redo(scan, async () => {
    const { undone } = await undoAttention({ action: chosen.action, item_ids: [chosen.item_id], old_price: chosen.old_price });
    if (!undone) return changeScan(scan.id, { state: 'done', note: 'Not undone: it changed since' });
    [scan, ...sameChoice(scan)].forEach((s) => changeScan(s.id, { state: 'undone', label: oldPriceLabel(chosen) }));
  });
}

function printAgain(scan: Scan) {
  if (needsPink(scan)) anyway = true;
  changeScan(scan.id, { unprinted: false, note: '' });
  inTurn(() => print(scan.id));
}

const leaveSold = (scan: Scan) => fail(scan.id, 'ITEM_SOLD', 'Nothing changed.');

export function useRepriceWork() {
  const { scans, turn } = useToday();
  /** One picked in the list, or read twice, is shown until the next scan; else the one whose turn it is or was last. */
  const [picked, setPicked] = useState<number | null>(null);

  const scanning = useMemo(() => ({
    scan: (raw: string, as: RepriceAs) => {
      const sku = codeOf(raw, as.mode);
      if (!sku) return;
      const twice = sameScan(scansNow(), sku, as.mode, printing);
      setPicked(twice?.id ?? null);
      if (!twice) run(addScan(sku, as), sku, as);
    },
    /** The sold window's answer: go on with this item (a copy, or the same one back on the shelf). */
    goOn: (scan: Scan, item: Item) => {
      changeScan(scan.id, { ...whoOf(item), state: 'working' });
      setPicked(scan.id);
      run(scan.id, item.sku, scan.as);
    },
  }), []);

  return {
    ...scanning, switchTo, undo, printAgain, leaveSold,
    scans,
    shown: scans.find((s) => s.id === (picked ?? turn)) ?? null,
    show: setPicked,
    /** The sold item to ask about: the first one scanned. */
    sold: scans.filter((s) => s.state === 'sold').at(-1) ?? null,
  };
}
