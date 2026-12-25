import { describe, expect, it } from 'vitest';
import type { DailyBuying, LiveLots } from '../../../types/buying.types';
import {
  about, age, chance, closes, countdown, findListing, isOver, lagsBehind, leftText, listingId, loginMinutes, num, phaseOf, pickLots, priceName, readAt, readMoney, receipt,
  short, sizeOf, seenAt, sortLots, steady, timeLeft, topBid, topIsRough, usd, viewsOf, withMarks, words,
} from './lots';
import { canBid, maxLook, notesOf } from './bits';
import { detail, lot, NOW, roughLot } from './testLots';

const inMinutes = (m: number) => new Date(NOW + m * 60_000).toISOString();
const ids = (lots: { id: number }[]) => lots.map((x) => x.id);

describe('numbers', () => {
  it('writes a known number in full and a rough one in two figures', () => {
    expect(usd(6050)).toBe('$6,050');
    expect(usd(13642, true)).toBe('~$14k');
    expect(usd(3512, true)).toBe('~$3.5k');
    expect(usd(617, true)).toBe('~$620');
    expect(usd(-2100)).toBe('−$2,100');
    expect(usd(-2140, true)).toBe('~−$2.1k');
    expect(num(1525)).toBe('1,525');
    expect(num(null)).toBe('–');
    expect(usd(0)).toBe('$0');
  });

  it('never rounds into the wrong unit', () => {
    expect(short(995)).toBe('1.0k');
    expect(short(9960)).toBe('10k');
    expect(short(41_234)).toBe('41k');
    expect(short(1_240_000)).toBe('1,200k');
    expect(short(0)).toBe('0');
  });

  it('writes a forecast to the hundred', () => {
    expect(about(6567)).toBe('$6,600');
    expect(about(874)).toBe('$870');
    expect(about(-2130)).toBe('−$2,100');
    expect(about(6567, true)).toBe('~$6.6k');
    expect(about(null)).toBe('–');
  });

  it('writes a chance in steps of five', () => {
    expect(chance(0.86)).toBe('85%');
    expect(chance(0.97)).toBe('95%+');
    expect(chance(0.02)).toBe('<5%');
    expect(chance(0)).toBe('0%');
    expect(chance(0.72, true)).toBe('~70%');
    expect(chance(null)).toBe('–');
  });

  it('reads what he types', () => {
    expect(readMoney('6,050')).toBe(6050);
    expect(readMoney('$6.5k')).toBe(6500);
    expect(readMoney(' ')).toBe(0);
    expect(readMoney('lots')).toBeNull();
    expect([readMoney('1,234,567'), readMoney('$ 1,250.50'), readMoney('.5k')]).toEqual([1234567, 1250.5, 500]);
    expect(['$6,070700', '6,07', '5500.', '1,2345'].map(readMoney)).toEqual([null, null, null, null]);
  });
});

describe('what a lot is called', () => {
  it('leaves out what the row shows beside it', () => {
    expect(words({ short_title: '4 Pallets of Oral Care, Winter Sports & More' })).toBe('Oral Care, Winter Sports & More');
    expect(words({ short_title: 'Truckload (26 Pallet Spaces) of Home Decor' })).toBe('Home Decor');
    expect(words({ short_title: 'Fast Shipping - 1 Pallet of Amazon-Owned Beauty Goods' })).toBe('Beauty Goods');
    expect(words({ short_title: 'Truckload of ' })).toBe('Truckload of ');
  });

  it('says a truck or the pallets', () => {
    expect(sizeOf(lot(1))).toBe('4 pallets');
    expect(sizeOf(lot(1, { pallets: 1 }))).toBe('1 pallet');
    expect(sizeOf(lot(1, { truckload: true }))).toBe('Truck');
    expect(sizeOf(lot(1, { pallets: null }))).toBe('');
  });

  it('his own max beats ours and is never rough', () => {
    expect(topBid(roughLot(1))).toBe(13642);
    expect(topIsRough(roughLot(1))).toBe(true);
    expect(topBid(roughLot(1, { my_max: 6000 }))).toBe(6000);
    expect(topIsRough(roughLot(1, { my_max: 6000 }))).toBe(false);
  });
});

describe('time', () => {
  it('counts down', () => {
    expect(timeLeft(inMinutes(150), NOW)).toBe('2h 30m');
    expect(timeLeft(inMinutes(43 * 60), NOW)).toBe('1d 19h');
    expect(timeLeft(inMinutes(9.5), NOW)).toBe('9 min');
    expect(timeLeft(inMinutes(0.5), NOW)).toBe('<1 min');
    expect(timeLeft(inMinutes(-1), NOW)).toBe('Closed');
    expect(countdown(inMinutes(4.12), NOW)).toBe('4:07');
    expect(countdown(inMinutes(12), NOW)).toBe('12 min');
    expect(countdown(inMinutes(12), NOW, 60 * 60_000)).toBe('12:00');
  });

  it("asks about his lots past their end until B-Stock says closed: a late bid moves it", () => {
    const at = (minutes: number, over = {}) => lot(1, { ends: inMinutes(minutes), mine: true, ...over });
    expect(phaseOf(at(1), NOW)).toBe('open');
    expect(phaseOf(at(-1), NOW)).toBe('checking');
    expect(phaseOf(at(-1, { closed: true }), NOW)).toBe('closed');
    expect(phaseOf(at(-10), NOW)).toBe('closed');
    expect(phaseOf(at(300, { closed: true }), NOW)).toBe('closed'); // cancelled
    expect(phaseOf(at(-1, { mine: false }), NOW)).toBe('closed');
    expect(phaseOf(at(-1, { mine: false }), NOW, true)).toBe('checking'); // open on screen
    expect([leftText(at(4.12), NOW, 600_000), leftText(at(4.12), NOW), leftText(at(-1), NOW), leftText(at(-11), NOW)]).toEqual(['4:07', '4 min', 'Checking', 'Closed']);
  });

  it('shows the day, and minutes in the last hour', () => {
    const noon = new Date(2026, 11, 26, 12).getTime(); // his clock, wherever the test runs
    const at = (hours: number) => new Date(noon + hours * 3_600_000).toISOString();
    expect(closes(at(0.95), noon)).toMatchObject({ day: 'Today', time: '57 min', tone: 'soon' });
    expect(closes(at(5), noon)).toMatchObject({ day: 'Today', time: '5:00 PM', tone: 'today' });
    expect(closes(at(-1), noon)).toMatchObject({ day: 'Today', time: 'Closed', tone: 'over' });
    expect(closes(at(24), noon)).toMatchObject({ day: 'Sun', tone: 'later' });
    const far = closes(inMinutes(3 * 24 * 60), NOW);
    expect(far.day).toMatch(/^(Sun|Mon|Tue)$/);
    expect(closes(inMinutes(20 * 24 * 60), NOW).day).toMatch(/^Jan 1[34]$/);
    expect(closes(null, NOW).time).toBe('–');
  });

  it('says how old a price is', () => {
    expect(age(inMinutes(-0.9), NOW)).toBe('now');
    expect(age(inMinutes(-1), NOW)).toBe('1 min ago');
    expect(age(inMinutes(-76), NOW)).toBe('1h ago');
    expect(age(null, NOW)).toBe('never');
    expect(seenAt(null, NOW)).toBe('never');
    expect(seenAt(inMinutes(-30 * 24 * 60), NOW)).toMatch(/^Nov 2[45]$/);
    expect(seenAt(inMinutes(-3 * 24 * 60), NOW)).toMatch(/^(Mon|Tue) \d+:00 [AP]M$/);
  });

  it('goes by the middle lot, so one fresh price does not make the rest look fresh', () => {
    const data = { lots: [lot(1, { seen: inMinutes(0) }), lot(2, { seen: inMinutes(-50) }), lot(3, { seen: inMinutes(-52) })], last_listed_at: null } as unknown as LiveLots;
    expect(readAt(data)).toBe(inMinutes(-50));
    expect(lagsBehind(lot(1, { seen: inMinutes(-70) }), inMinutes(-50))).toBe(false);
    expect(lagsBehind(lot(1, { seen: inMinutes(-90) }), inMinutes(-50))).toBe(true);
    expect(lagsBehind(lot(1, { seen: null }), inMinutes(-50))).toBe(true);
  });

  it("knows how long his B-Stock login lasts", () => {
    const login = (connected: boolean, expires_at: string | null) => ({ run: null, login: { connected, expires_at } }) as unknown as DailyBuying;
    expect(loginMinutes(login(true, inMinutes(41.5)), NOW)).toBe(41);
    expect(loginMinutes(login(true, inMinutes(-3)), NOW)).toBe(0);
    expect(loginMinutes(login(false, inMinutes(41)), NOW)).toBe(0);
    expect(loginMinutes(undefined, NOW)).toBe(0);
  });
});

describe('a bid', () => {
  it('lands with the fee and the freight, and wins what closed at or under it', () => {
    const d = detail();
    const at = receipt(3000, d);
    expect(at).toMatchObject({ fee: 90, freight: 840, lands: 3930, sells: 9088, bins: 1512, profit: 6670 });
    expect(at.ofSells).toBeCloseTo(3930 / 14200);
    expect(at.ofRetail).toBeCloseTo(3930 / 34787);
    expect(at.win).toBeCloseTo(0.6);
    expect(receipt(20_000, d).win).toBe(0.97);
  });

  it('adds up as shown, rounded or not', () => {
    const odd = detail({ lot: lot(1, { freight: 651.55, sells_for: 14198.4, brings: 10601.6 }) });
    for (const rough of [false, true]) {
      for (const bid of [1634, 5555, 6070]) {
        const r = receipt(bid, odd, rough);
        expect(r.lands).toBe((rough ? Number(String(bid).slice(0, 2)) * 100 + (Number(String(bid)[2]) >= 5 ? 100 : 0) : bid) + r.fee + (r.freight ?? 0));
        expect(r.profit).toBe((r.sells ?? 0) + (r.bins ?? 0) - (r.lands ?? 0));
      }
    }
  });

  it('wins nothing and makes nothing under what B-Stock takes next', () => {
    expect(receipt(1500, detail())).toMatchObject({ win: 0, profit: null, lands: 2385 });
    expect(receipt(3000, detail({ lot: lot(1, { next_bid: 3100 }) }))).toMatchObject({ win: 0, profit: null });
  });

  it('names the price, and never calls the least next bid a price', () => {
    expect(priceName(lot(1), true)).toBe('Price');
    expect(priceName(lot(1, { next_bid: 1600 }), true)).toBe('Price, next $1,600');
    expect(priceName(lot(1, { price: 1600, next_bid: 1600 }), true)).toBe('Next bid');
    expect(priceName(lot(1, { buy_now: true }), true)).toBe('Buy now');
    expect(priceName(lot(1, { next_bid: 1600 }), false)).toBe('Last price');
  });

  it('adds the card fee, and says nothing it does not know', () => {
    const d = detail({ money: { ...detail().money, fee_rate: 0.05, card_rate: 0.03 } });
    expect(receipt(1000, d)).toMatchObject({ fee: 107, lands: 1947 }); // (1,050 + 840) x 1.03
    const unknown = receipt(1000, detail({ lot: lot(1, { freight: null, brings: null, at_price: null }), odds: [] }));
    expect(unknown).toMatchObject({ lands: null, ofRetail: null, profit: null, win: null });
  });

  it('knows whose number it is, and when there is one to bid', () => {
    expect(maxLook(lot(1))).toBe('firm');
    expect(maxLook(lot(1, { my_max: 500 }))).toBe('his');
    expect(maxLook(roughLot(1))).toBe('rough');
    expect(maxLook(roughLot(1, { my_max: 500 }))).toBe('his');
    expect(canBid(lot(1))).toBe(true);
    expect(canBid(roughLot(1))).toBe(false);
    expect(isOver(lot(1, { my_max: 1500 }))).toBe(true); // the price is 1,525
    expect(canBid(lot(1, { my_max: 1500 }))).toBe(false);
    expect(canBid(lot(1, { my_max: 1550, next_bid: 1600 }))).toBe(false); // over the price, under what B-Stock takes
  });
});

describe('what to know about a lot', () => {
  const flags = [{ tag: '8 wk Sports', text: 'Eight weeks', tone: 'info' as const }, { tag: 'Deep 30%', text: 'Deep', tone: 'warn' as const }];
  it('keeps weeks of stock for the window', () => {
    expect(notesOf(lot(1, { flags }), NOW).map((x) => x.tag)).toEqual(['Deep 30%']);
    expect(notesOf(lot(1, { flags }), NOW, null, true).map((x) => x.tag)).toEqual(['8 wk Sports', 'Deep 30%']);
  });

  it('puts what matters now first', () => {
    const late = lot(1, { flags: [...flags, { tag: 'Wrong manifest', text: 'x', tone: 'bad' }], seen: inMinutes(-200), manifest: 'requested' });
    expect(notesOf(late, NOW, inMinutes(-5)).map((x) => x.tag)).toEqual(['Manifest asked', 'Wrong manifest', 'Price 3h old', 'Deep 30%']);
    expect(notesOf(roughLot(1, { manifest: 'yes' }), NOW).map((x) => x.tag)).toEqual(['Pricing']); // a file just dropped
  });
});

describe('the list', () => {
  const lots = [
    lot(1, { ends: inMinutes(300), profit: 100 }),
    lot(2, { ends: inMinutes(100), profit: 900, seller: 'Walmart', seller_slug: 'walmart', short: false, mine: true, my_max: 500 }),
    lot(3, { ends: inMinutes(200), profit: null, passed: true }),
    lot(4, { ends: inMinutes(400), profit: 500, buy_now: true, notes: 'Good appliances' }),
  ];
  const all = { view: 'all', seller: '', category: '', text: '' } as const;

  it('filters by view, seller, category and words', () => {
    expect(ids(pickLots(lots, { ...all, view: 'best' }))).toEqual([1, 2, 4]); // the shortlist, and his own
    expect(ids(pickLots(lots, { ...all, view: 'mine' }))).toEqual([2]);
    expect(ids(pickLots(lots, { ...all, view: 'buy_now' }))).toEqual([4]);
    expect(ids(pickLots(lots, { ...all, seller: 'walmart' }))).toEqual([2]);
    expect(ids(pickLots(lots, { ...all, category: 'Sports & outdoors' }))).toHaveLength(4);
    expect(pickLots(lots, { ...all, category: 'Toys & games' })).toHaveLength(0);
    expect(ids(pickLots(lots, { ...all, text: 'good APPL' }))).toEqual([4]);
  });

  it('sorts blanks last both ways', () => {
    expect(ids(sortLots(lots, { key: 'ends', dir: 1 }))).toEqual([2, 3, 1, 4]);
    // 2 is over his max of $500, so its profit is a blank too.
    expect(ids(sortLots(lots, { key: 'profit', dir: -1 }))).toEqual([4, 1, 2, 3]);
    expect(ids(sortLots(lots, { key: 'profit', dir: 1 }))).toEqual([1, 4, 2, 3]);
    expect(ids(sortLots([lot(1, { top_profit: 5 }), lot(2, { top_profit: 9 })], { key: 'top_profit', dir: -1 }))).toEqual([2, 1]);
    expect(ids(sortLots(lots, { key: 'best', dir: 1 }))).toEqual([1, 2, 3, 4]);
  });

  it('keeps every row in its place while he reads', () => {
    const shown = [lots[1], lots[0]];
    const moved = [lot(1, { price: 9999 }), lots[3]];
    const next = steady(shown, moved, moved, [2, 77]);
    expect(ids(next)).toEqual([2, 1, 4]); // 2 left the list and stays; 4 is new
    expect(next.map((x) => x.closed)).toEqual([true, false, false]); // B-Stock sold or withdrew 2
    // Out of the list, but not gone at B-Stock (no login since yesterday): it stays open.
    expect(steady(shown, moved, moved, []).map((x) => x.closed)).toEqual([false, false, false]);
    expect(next[1].price).toBe(9999);
    expect(steady(next, lots, lots)[0].closed).toBe(false); // back on the list: open again
  });

  it('keeps a lot he passed or stopped watching, with the way back beside it', () => {
    const next = steady([lots[0], lots[1]], [], [lot(1, { passed: true }), lot(2, { mine: false })]);
    expect(ids(next)).toEqual([1, 2]);
    expect([next[0].passed, next[1].mine]).toEqual([true, false]);
  });

  it('shows Buy now only when there is one', () => {
    expect(viewsOf('best', 0)).toEqual(['best', 'mine', 'all']);
    expect(viewsOf('best', 2)).toEqual(['best', 'mine', 'all', 'buy_now']);
    expect(viewsOf('buy_now', 0)).toContain('buy_now');
  });

  it('finds a pasted B-Stock link', () => {
    const id = '65f0c0ffee65f0c0ffee65f0';
    expect(listingId(`https://bstock.com/buy/listings/details/${id}?x=1`)).toBe(id);
    expect(listingId(` ${id} `)).toBe(id);
    expect(listingId('kitchen')).toBe('');
    const data = { lots: [lot(7, { url: `https://bstock.com/buy/listings/details/${id}` })], ended: [] } as unknown as LiveLots;
    expect(findListing(data, id)?.id).toBe(7);
    expect(findListing(data, '')).toBeUndefined();
  });
});

describe('his marks', () => {
  it('a max watches the lot, and clearing it leaves the star', () => {
    const set = withMarks(lot(1), { max_bid: '5000' });
    expect(set).toMatchObject({ my_max: 5000, mine: true });
    expect(withMarks(set, { max_bid: null })).toMatchObject({ my_max: null, mine: true });
    expect(withMarks(lot(1, { passed: true }), { max_bid: '5000' })).toMatchObject({ passed: false, mine: true }); // he changed his mind
  });

  it('passing takes it out of Mine, and taking the pass back returns it only with a max', () => {
    expect(withMarks(lot(1, { mine: true }), { passed: true })).toMatchObject({ passed: true, mine: false });
    expect(withMarks(lot(1, { passed: true }), { passed: false })).toMatchObject({ passed: false, mine: false });
    expect(withMarks(lot(1, { passed: true, my_max: 900 }), { passed: false })).toMatchObject({ passed: false, mine: true });
  });

  it('a lot with a max cannot be unwatched', () => {
    expect(withMarks(lot(1, { my_max: 900, mine: true }), { watch: false }).mine).toBe(true);
    expect(withMarks(lot(1, { mine: true }), { watch: false })).toMatchObject({ mine: false });
  });
});
