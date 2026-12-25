/** Lots for the tests on this page. */
import type { Lot, LotDetail } from '../../../types/buying.types';

export const NOW = Date.parse('2026-12-25T07:00:00Z');
const later = (minutes: number) => new Date(NOW + minutes * 60_000).toISOString();

export function lot(id: number, over: Partial<Lot> = {}): Lot {
  return {
    id, seller: 'Costco', seller_slug: 'costco', title: `4 Pallets of Lot ${id}, 830 Units, Ext. Retail $34,787, Monroe Twsp, NJ`,
    short_title: `4 Pallets of Lot ${id}`, units: 830, url: `https://bstock.com/buy/listings/details/${String(id).padStart(24, 'a')}`,
    pallets: 4, truckload: false, city: 'Monroe Twsp, NJ', condition: 'Used Good', ends: later(150), closed: false, cancelled: false, seen: later(-3), retail: 34787, price: 1525,
    next_bid: null, buy_now: false, buy_now_ends: null, bids: 6, manifest: 'yes', can_pull: true, passed: false,
    mine: false, my_max: null, notes: '', result: '', po: null, rough: false, sells_for: 14200,
    categories: [{ name: 'Sports & outdoors', short: 'Sports', share: 0.6, units: 500, sells: 8000 }],
    brings: 10600, at_price: 9088, moves: 0.64, weeks: 8, freight: 840, freight_basis: 'estimate', max: 6070, stretch: 7450, max_landed_pct: 0.2,
    likely: { low: 2400, mid: 3100, high: 4900, win: 0.86 }, landed: 4033, profit: 6567, top_landed: 7092, top_profit: 3508, size: 'fits', score: 5600, short: true,
    verdict: 'bid', flags: [], reviewed_at: null, ...over,
  };
}

export const roughLot = (id: number, over: Partial<Lot> = {}): Lot => lot(id, {
  seller: 'Target', seller_slug: 'target', rough: true, manifest: 'none', verdict: 'check', price: 2650, sells_for: 31957, max: 13642,
  stretch: 16600, freight: 823, profit: 11712, brings: 16900, ...over,
});

export function detail(over: Partial<LotDetail> = {}): LotDetail {
  return {
    lot: lot(1),
    money: { fee_rate: 0.03, card_rate: 0, landed: 2411, max: 6070, stretch: 7450, landed_at_max: 7100, landed_at_stretch: 8520 },
    summary: {
      retail: 34787, sells_for: 14200, units: 830, lines: 3, products: 3,
      categories: [{ name: 'Sports & outdoors', short: 'Sports', share: 0.6, units: 500, sells: 8000 }],
      deep: [], deep_share: 0, top_share: 0.1, top_title: 'Vest', ours_share: 0.2, averaged_share: 0, skip_share: 0, seasons: {}, zero_lines: 0, wrong_manifest: false,
    },
    lines: {
      cols: ['title', 'brand', 'qty', 'retail', 'category', 'sells', 'to_bins', 'total', 'basis', 'sold', 'shelf'],
      rows: [
        ['Heated vest', '32 Degrees', 62, 49.99, 'Sports & outdoors', 21.08, 52, 7600, 'ours', 50, 12],
        ['Shaver', 'Philips', 8, 159.99, 'Health, beauty & personal care', 75.76, 0, 4600, 'category', 0, 0],
        ['Tent', 'Big Agnes', 2, 429.99, 'Sports & outdoors', 230.12, 0, 2000, 'seller category', 0, 0],
      ],
    },
    pricing: false,
    closes: [1800, 2100, 2400, 2700, 3100, 3300, 3900, 4900, 6000, 9000],
    similar: [
      { id: 901, ended: later(-60 * 24), title: '3 Pallets of Bikes', pallets: 3, retail: 20000, share: 0.1 },
      { id: 902, ended: later(-60 * 72), title: '5 Pallets of Kayaks', pallets: 5, retail: 40000, share: 0.2 },
    ],
    odds: [[2000, 0.2], [3000, 0.4], [5000, 0.3], [9000, 0.1]],
    live: true,
    ...over,
  };
}
