# Eco-Thrift Print Server — Changelog

All notable changes to the print server are documented here.
Ship: `.ai/protocols/ship-print-server.md`. Script: `python printserver/distribute.py --install-local`.

---

## [1.12.0] — 2026-12-11 (install on the computers that print price tags)

Owner 2026-12-11 (Dash Update #285): White Elephant gifts. "Generic 1.5x1 tag with QR ... Tag needs to say Type and
Cost ... not give anything away ... Festive looking and Advertize Ecothrift a bit." He picked design BC2.

- `/print/tags` draws a new kind, `white_elephant`: a snowflake frame, a ribbon and bow, WHITE ELEPHANT, the type
  (KIDS, FOR ANYONE, ADULTS 18+), the price big, ecothrift.us, and the QR the register scans. Nothing about the item.
- `cheeky: true` (the X-rated $5 boxes): NAUGHTY across the frame and devil horns on the bow.
- Made for 1.5 x 1; other sizes are drawn in proportion.

## [1.11.0] — 2026-12-09 (install on the computer with the 3 x 2 label printer)

Owner 2026-12-09 (Dash Update #282): "I like Our tags to be on pallets too. This will be printed on 3x2 ... Order
number: pallet # or simply pallet 1...2...etc".

- `/print/tags` draws a new kind, `pallet`: a black band with the order number, a QR, the pallet big (the manifest's
  pallet id, or PALLET 3) and the seller with "3 of 6" under it. Made for 3 x 2; whole at the smaller sizes.
- The QR is what the phone's Next pallet reads: the manifest pallet id, `#3` for a numbered pallet, or `EXTRA-1` for a pallet beyond the manifest's (Dash sends it; the print server draws any text).

## [1.10.1] — 2026-11-20 (install on every register once the Dash release with #204 is live)

Owner 2026-11-20: what a non-member missed is the main thing, and they can still get it by joining the same day
(option C of five printed; Dash Update #204).

- Non-member block, when the trip would have collected ThriftBucks: "Claim 12.60 ThriftBucks" as the big line, then
  "You missed them at checkout." / "Join free today and they are yours." / "Scan to join in 2 seconds" / "or visit
  www.ecothrift.us". No "NON-MEMBER" label and no AS IS line in the box. With nothing to claim: "Missed 3-day
  returns" or "Thrift+ is free", "Join Thrift+ free to collect next time.", "Scan to join or visit www.ecothrift.us".
- The non-member QR carries the sale when Dash sends `thrift_plus.claim_url` (HTTPS://ECOTHRIFT.US/J/<TOKEN>, in
  capitals so the code stays the member QR's size): joining that day adds the trip's ThriftBucks. Without it (an
  older Dash, a reprint another day) it opens https://ecothrift.us/join.
- ALL SALES FINAL · SOLD AS IS heads a non-member's items on every layout (thermal picture, text tape, preview).
- Member block: the QR now opens the Thrift+ page (https://ecothrift.us/thriftplus); the words are unchanged.

## [1.10.0] — 2026-11-20 (install on every register)

Owner 2026-11-20 (Dash Update #193): "Thrift+ section in receipt needs more valuable info and less not value."

- A member's receipt block now says: "+13.68 ThriftBucks today, expires Dec 20" (a redeemed-instantly trip keeps
  "-35.00 ThriftBucks instantly: $17.50 off"), "Your balance: 42.10 ThriftBucks" (the total after this sale; a
  "Thrift+ credit: $12.50" line only when there is credit), "See expiration details and more at www.ecothrift.us",
  and a QR to https://www.ecothrift.us under it.
- Gone from the block: the fine print paragraph and "· 35.00 used" (ThriftBucks used stays as the row above
  Subtotal). The non-member block and receipts without Thrift+ are unchanged. A return receipt prints no balance line.

## [1.9.13] — 2026-11-05 (install on register 2 and any PC where the print server will not start)

Owner 2026-11-05: register 2's print server crashed on start with "DLL load failed while importing win32ui".

- The build now packs `mfc140u.dll` (Microsoft's MFC runtime, which `win32ui` needs) inside the exe. PCs without
  the Visual C++ runtime installed no longer fail to start. Printing is unchanged.

## [1.9.12] — 2026-11-03 (install on the processing label PCs and every PC that prints price tags)

Owner 2026-10-29: "Always update print server, do not do that shortcut of making an image to print." The new price
tag drawings printed shrunk and cut off on the store's thermal driver because Dash drew them as pictures. The print
server now draws them itself from data.

- `POST /print/tags` also draws price tags: `kind: "price"` (the Classic side-stripe tag, as the new drawing in Dash
  had it) and `kind: "perks"` (Thrift+ Perks: retail struck, OUR PRICE, price, title, SKU, THRIFT+ PERKS header, QR of
  `HTTPS://ECOTHRIFT.US/I/<SKU>`, promise lines, and the 3-DAY RETURNS WITH THRIFT+ / AS IS strip), at the width,
  height and dpi Dash sends, fitted to the label like the other tags.
- The price tag drawn from `/print/label` and `/print/labels` (the default) is unchanged.
- Settings > Printing > "Use the new price tag drawing" and "Price tag design" still pick what Dash sends.
- 1.5" x 1" (owner 11-03: the store stays on 1.5" x 1" labels): the Perks tag's QR prints at 4 dots a module (it was
  3) by using the error correction that gives the biggest dots, with a slightly slimmer bottom strip. Same link.

## [1.9.11] — 2026-11-02 (install on every register)

Owner 2026-11-02: the store is open Mondays again.

- Receipts print "Mon - Sat 9 AM - 6 PM" and "Sun Closed" (they said Tue - Sat and Sun & Mon Closed).

## [1.9.10] — 2026-10-29 (install on the processing label PCs and every PC that prints restoration tags)

Owner 2026-10-29: restoration tags and the test label printed shrunk and cut off the left edge (they were pictures
drawn in Dash and printed at exact size from the paper edge). The print server now draws them itself.

- New `POST /print/tags`: restoration tags and the test label, drawn here at the label size Dash sends (width,
  height, dpi), printed one job per tag and fitted to the label like the price tag.
- Price tags are unchanged.

## [1.9.9] — 2026-10-22 (install on every register and the processing label PCs)

Owner 2026-10-21 (retail_tags_and_social Phase 1): retail on the tag only when it passed the check at check-in.

- **Price tags:** a "Retail $x" line above the logo when Dash sends `retail_text` (Dash v2.207.0 sends it only for a
  checked retail; Settings → Inventory → Price tags and the retail check). Without it the tag prints exactly as before.

## [1.9.8] — 2026-10-21 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-21 (critic review point 3; non-profit sales).

- **Reprints:** a receipt reprinted from Dash prints a big "COPY - NOT THE ORIGINAL" band at the top and bottom
  (picture, tape and text), like TRAINING. Dash already marks the receipt number COPY and logs who reprinted.
- **Tax-exempt sales:** "Tax exempt: <organization> #<number>" prints under the totals when Dash sends `tax_exempt`.
- Older Dash payloads print exactly as before.

## [1.9.7] — 2026-10-20 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-20: the receipt says the last return day and what comes back, and that AS IS items can't come back.

- **3-DAY RETURN box:** inside the frame, under the heading: "Returns through Fri Oct 23 · 80% of value as store credit".
  The date is the register's `returns_until` (sent by Dash), or the sale day + 3 from an older Dash.
- **SOLD AS IS box** (and a non-member's ALL SALES FINAL · SOLD AS IS box): "Items below are final sale and can't be
  returned."
- The text tape and the plain-text receipt print the returns line under the items.
- Still no solid black anywhere (1.9.6); paced 64-row bands unchanged.

## [1.9.6] — 2026-10-19 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-19: receipts still printed their top over and over (1.9.5 too), most often a member's with 3-day returns.
Test prints on the office POS-80: the receipt with the solid black 3-DAY RETURN bar repeated its top; the same receipt
with the bar as an outline printed clean; three solid black bars stalled the printer. Raising or lowering the driver's
density did not change it (our receipts go to the printer as raw commands).

### Fixed
- **No solid black anywhere.** Solid black heats every dot of a line at once, and this printer stalls or restarts on
  it (Windows then sends the job again, which reprinted the top). Instead:
  - **3-DAY RETURN** and **SOLD AS IS** (a non-member's **ALL SALES FINAL · SOLD AS IS**) are the same heading: a
    double frame (a 4-dot outer line, a thin inner one) with heavy black type (Arial Black).
  - **The Thrift+ box** at the bottom is a double-framed box with black text: the member line in heavy type, a rule
    under it. (A 50% gray dot fill was tried and printed badly.)
  - **YOU SAVED** and the training band are outlines too.
  - A test fails if any receipt has more than 4 full-width black lines in a row.

## [1.9.5] — 2026-10-17 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-17: now and then a receipt (most often a member's with 3-day returns) printed its top, from the logo to
the 3-DAY RETURN bar, ten times over before the whole receipt.

### Fixed
- **No more repeated receipt tops.** The receipt picture was handed to Windows in one piece (~80 KB). Solid black (the
  logo, then the black bar) makes a thermal printer slow down to protect its head; its memory filled, the send stalled
  past Windows' limit, and Windows restarted the job from the top, again and again. Now the picture goes out in small
  strips (64 rows, under 5 KB each) in one job, at about the printer's own speed, with more time for dark strips
  (`send_raw_paced`), so the printer's memory never fills. A long receipt takes about 3 seconds. The test receipt uses
  the same path.

## [1.9.4] — 2026-10-16 (install on every register: REG-01, REG-02, TRAIN)

### Changed
- **Member block:** `+20.00 ThriftBucks today · 35.00 used`: no minus in front of the used amount (owner 2026-10-16).
- **Non-member block:** `You missed out on:` over `12.60 ThriftBucks and 3-day returns` (owner 2026-10-16).

## [1.9.3] — 2026-10-16 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-16: the whole receipt, decided line by line (rulebook V6, B12).

### Changed
- **Top:** the logo, then the address and hours; receipt number, date and cashier on one line.
- **Items in groups:** a member's under a black **3-DAY RETURN** bar and a **SOLD AS IS** heading, each with its own
  ITEM · THRIFTBUCKS · PRICE headers and a `+9.60` ThriftBucks column; a non-member's under **ALL SALES FINAL ·
  SOLD AS IS** with an IF MEMBER column. The per-item sub-lines are gone.
- **Totals:** Items total (when ThriftBucks paid part), ThriftBucks used, Subtotal, Tax, TOTAL; payment on one line.
- **The black block:** a member's `+20.00 ThriftBucks today · -35.00 used` (or `-35.00 ThriftBucks instantly:
  $17.50 off`) and the B12 line at normal size, with new words: `ThriftBucks are Thrift+ rewards. Use them starting
  tomorrow; they expire 30 days after you collect them. No cash value. Terms: ecothrift.us/terms`. A non-member's
  `You missed +12.60 ThriftBucks and 1 return`, `Join free: ecothrift.us/join`, `All sales final · Sold AS IS`.
- No use-by dates, no balances, no thank-you line.

## [1.9.2] — 2026-10-16 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-16: 1.9.1's black block printed striped (the printer leaves a white strip between white-on-black
text lines). New design.

### Changed
- **The receipt prints as one picture** at the printer's width (576 dots, ESC/POS `GS v 0` in 128-row bands): a
  solid black block, the logo at the top, the same layout as the preview. If drawing it fails for any reason the
  text tape prints instead (`format_receipt_tape`), so a sale's receipt always prints.
- **Under the logo:** the address and store hours (the logo says the name; no phone, owner 2026-10-16).
- **A sub-line under every item, ThriftBucks first:** `+9.60 ThriftBucks` on the left and the mark (`3-day
  return` or `AS IS`) in bold on the right; a non-member's reads `Join for +9.60 ThriftBucks` and `3-day return`
  when the line would be one for a member (from the line's `bucks` and `join_mark`; an older dashboard's payload
  prints the mark alone).
- **The block says this trip, no balances:** a member's `You collected 20.00 ThriftBucks, use by Nov 19` and/or
  `You used 35.00 ThriftBucks` (or `You used 35.00 ThriftBucks instantly: $17.50 off`), `You have 2 items that
  qualify for 3-day returns`, `SOLD AS IS unless marked 3-day return`, and the B12 line in small type; a
  non-member's `You missed out on 12.60 ThriftBucks and 1 item that qualifies for a 3-day return`. Thrift+ credit
  that paid part of the total is a payment row. The 3-day returns explanation line is gone.
- **Google review line:** bigger and bold, still one line.

## [1.9.1] — 2026-10-16 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-16: the receipt was too busy. Everything Thrift+ moves into one black block at the bottom.

### Changed
- **The black block at the bottom** (ESC/POS white on black, so the registers print it as the preview shows):
  - a member: `THRIFT+ MEMBER Pat`, this trip's ThriftBucks (`ThriftBucks collected 20.00, use by Nov 19`, or
    `Redeemed instantly: 35.00 ThriftBucks, $17.50 off`; `ThriftBucks used 35.00` when kept ThriftBucks paid),
    Thrift+ credit used, the balances (a zero credit balance is left off), `SOLD AS IS unless marked 3-day return
    above`, then the 3-day returns line and the B12 line word for word in small type;
  - a non-member: `NON-MEMBER`, `You missed 12.60 ThriftBucks today` (from the dashboard's `guest_line`), how to
    join, `All sales final. Sold AS IS.`;
  - no Thrift+ on the receipt (Thrift+ off): the NO REFUNDS block as before.
- **Google review:** one small line right above the black block (`Google review: 5% off your next visit, max $5`).
  The framed coupon and its five lines of fine print are gone.
- The Thrift+ lines after payment, the non-member line under the items, the big THANK YOU and the "Questions?"
  lines are gone (the block says it all).

## [1.9.0] — 2026-10-16

Thrift+ receipts to the 10-12 Thrift+ policy (rules V4, A3, B2, B5, B12, W1, W9). ESC/POS (the `POST /print/receipt` path), GDI text and PNG print the same lines.

### Added
- **Thrift+ block:** `receipt_data.thrift_plus` prints after payment. A member receipt shows:
  - `THRIFT+ MEMBER Pat`: the member's first name, or nothing after the words (owner 2026-10-14: there is no Thrift+ card, so no card and no last 4);
  - `ThriftBucks collected 35.00, use by Nov 19`, or `Redeemed instantly: 35.00 ThriftBucks, $17.50 off` (one choice per trip);
  - `Thrift+ credit used $50.00` when credit paid part of the total;
  - both balances: `Your ThriftBucks 35.00, use by Nov 19` and `Thrift+ credit $12.20`;
  - the B12 line, word for word, `ThriftBucks are Thrift+ rewards: use within 30 days of collecting. No cash value. Terms: ecothrift.us/terms` (the legal disclosure that was to go on the card), and the 3-day returns line.

  ThriftBucks print as a number next to their label, never with "$"; Thrift+ credit and the instant redemption print in dollars. A non-member receipt prints the dashboard's `guest_line` (what membership would have collected) and "Free to join Thrift+. Ask at the register."
- **ThriftBucks used:** `thrift_plus.bucks_used` prints `ThriftBucks used 33.27` (no "$") above Subtotal, because kept ThriftBucks come off before tax.
- **Line marks:** on a member receipt each line prints its `items[].mark` under it, "3-day return" or "AS IS". A non-member receipt (`thrift_plus.guest_all_as_is`) prints "Non-member: All sales final. Sold AS IS." once, under the items (owner 2026-10-15: "Non-member" replaces "guest" wherever a customer reads).
- **Member policy:** a member receipt ends with "All sales final except Thrift+ 3-day returns on lines marked 3-day return. Sold AS IS." (PNG card: SOLD AS IS). Non-member receipts and receipts without Thrift+ keep the NO REFUNDS block unchanged.
- **Training:** `training: true` prints "TRAINING - NOT A SALE" at the top and the bottom.
- A ThriftBucks row in the `savings` breakdown (e.g. "ThriftBucks used") prints without "$".

### Payload
- `items[].mark`: `"3-day return"`, `"AS IS"` or absent. `training`: bool.
- `thrift_plus`: `member` (the first name), `collected`, `use_by`, `instant_off`, `instant_bucks`, `bucks_used`, `credit_used`, `balances` {`bucks`, `bucks_use_by`, `credit`}, `guest_all_as_is` (`false` on a member receipt, so one with no name still prints as a member's), `guest_line`, `non_member_line` (the non-member line's words, from the dashboard; without it the print server prints the same words). Amounts are decimal strings; dates are ISO and print as "Nov 19". A `card_last4` key is ignored.

### Compatibility
- Receipts without `thrift_plus` or `training` print exactly as in 1.8.0.
- Missing or bad keys never fail a print. The pre-10-12 `thrift_plus` shape prints only the member line and the two balances.
- Until 1.9.0 is on a register, its receipts leave out the Thrift+ block, the marks and the ThriftBucks used line (the items then won't add up to the subtotal).

---

## [1.8.0] — 2026-09-09

### Added
- **Drawer pin `both`:** `drawer_pin` accepts `0` (pin 2), `1` (pin 5), or `both` (pulse pin 2 then pin 5). Default is `both`. Selectable on `/` and via `GET`/`PUT` `/settings`.
- **`POST /drawer/control` pin:** optional `pin` overrides the saved setting for a test kick.

### Changed
- Kick pulse is `60` / `120` (2 ms units → 120 ms on / 240 ms off).
- `POST /print/receipt` with `open_drawer` prepends the kick bytes to the receipt RAW job so the pulse is not a second spooler job. Kick build failure still leaves `drawer_opened: false` and prints the receipt.

---

## [1.7.0] — 2026-09-09

### Added
- **Card surcharge block:** `receipt_data.card_type` / `card_amount` / `card_surcharge` / `card_charged_total` / `card_surcharge_percent` print after payment on ESC/POS, GDI text, and PNG.
- **Drawer pin setting:** `drawer_pin` in `settings.json` (0 = pin 2, 1 = pin 5), editable on `/`.

### Changed
- `POST /print/receipt` isolates the cash-drawer kick from the receipt try. Kick failure logs a warning and sets `drawer_opened: false` without failing the receipt.

---

## [1.6.0] — 2026-09-07

### Added
- **YOU SAVED block:** `receipt_data.savings` (`{total, lines:[{label, amount}]}`)
  prints under TOTAL on ESC/POS, GDI text, and PNG. Breakdown lines are whatever
  the dashboard sends (Labor Day, Summer, Google Review, etc.).

### Changed
- Legacy `you_saved` (a single number) now prints under TOTAL instead of above
  Subtotal, so an un-updated dashboard still matches the new placement.

---

## [1.5.1] — 2026-09-05

### Added
- **1.25×1.25 paper preset:** square stock at 203 DPI, selectable with `3x2` and `1.5x1` on the built-in `/` UI, `GET`/`PUT` `/settings`, and dashboard Settings.

---

## [1.5.0] — 2026-08-26

### Changed
- **Receipts print raw ESC/POS:** `POST /print/receipt` and `POST /print/test-receipt` send `format_receipt` bytes via `send_raw` instead of GDI text. The POS-80C driver was shrink-to-fitting a short receipt onto a tall page, which is what made the type small with a wide right margin; raw bytes print full width.
- **Receipt layout:** storefront header (name, tagline, address, phone, bold store hours), a `THANK YOU` block over the all-sales-final policy, then a framed Google review coupon — 5% off the next visit, up to $5 — with its terms last on the tape so they read as fine print, not as the offer.
- **Policy copy:** no “used or donated / sold as-is.” Body is final-sale plus “we test as much as we can… please test before you buy.”

### Fixed
- **Missing glyphs:** en/em dashes, bullets, ellipses and curly quotes are folded to ASCII before the cp437 encode; they were printing as `?`.
- **GDI text fallback:** `send_text` sizes a 72mm-wide user form to the content height, shrinks the Consolas fit until the widest line fits `HORZRES`, and paginates instead of overrunning one page. Not the live receipt path.

### Removed
- The `FIX #n` test-receipt banner and its persisted counter, used while diagnosing the scaling.

---

## [1.4.1] — 2026-07-09

### Fixed
- **Custom label print safety:** image/PDF requests now enforce decoded 5 MiB/20 MiB limits, PDFs are capped at 10 pages, and raster dimensions/pixel counts are validated before printing. Invalid jobs return a clean failed response.
- **Pre-sized image labels:** `POST /print/image-copies` bypasses printable-area fitting so dashboard rasters keep their intended physical size; PDF jobs retain printable-area fitting.

---

## [1.4.0] — 2026-07-09

### Added
- **Custom label printing (Label Studio):** `POST /print/image-copies` prints a pre-rendered raster N times; `POST /print/pdf-copies` rasterizes a PDF (PyMuPDF, grayscale, 203 DPI) and prints it N times. Both use the existing GDI `send_image` path and the label printer role. Dependency: `pymupdf`.

### Fixed
- **Installer / legacy cleanup:** the V2 Startup-shortcut sweep only matched `Eco-Thrift Print Server.vbs`; real V2 installs also wrote `EcoThrift Print Server.vbs` (no hyphen), so the dead pointer survived upgrades. Both `installer/setup.py` and `installer/uninstall_legacy_prior.bat` now remove both name variants. (Found 2026-06-10 on the owner's machine: dead VBS pointing at the removed `C:\DashPrintServer\start.bat` alongside the correct HKCU Run-key autostart; VBS deleted manually there.)

---

## [1.2.38] — 2026-03-28

### Changed
- **Price stripe:** finer `big_base` ladder by dollar digit count (`nd` 4–8+), so long comma-formatted amounts fit at scale **1.0** on 1.5×1 / 3×2 without shrinking

---

## [1.2.37] — 2026-03-27

### Changed
- **Price stripe:** smaller **$** glyph; larger **dollar line** and **cents** (`big_base` tiers + cent scale; fallback sizes aligned)

---

## [1.2.36] — 2026-03-27

### Changed
- **Price stripe:** when **whole dollars are 0** (e.g. `$0.75`), draw **`$` + cents only** — no large middle `0` line; separate two-glyph fit loop

---

## [1.2.35] — 2026-03-27

### Changed
- **Price stripe:** fit loop uses scales **1.0 → 0.5** step **0.01**; optional `price_fit_stats` on `generate_label` reports `first_fit_scale` and `used_fallback`
- **Dev:** `scripts/label_price_fringe_grid.py` — fringe PNGs + console summary under `output_label_fringe_review/` (gitignored)

---

## [1.2.34] — 2026-03-26

### Changed
- **Price stripe:** large **dollar digits** use extra **left inset** (`pad_x + max(3, col1_w // 22)`); `$` stays at `pad_x`; layout fit check uses the new x

---

## [1.2.33] — 2026-03-26

### Changed
- Label QR: **plain QR** (no center logo); removed `services/branded_qr.py`
- Label footer: **legacy** `ecothrift_logo_bw.png` only; removed wide lettermark asset path and footer inset
- PyInstaller: bundle `ecothrift_logo_bw.png` only (no icon/letters)

---

## [1.2.32] — 2026-03-26

### Changed
- Branded QR: **minimum QR version floor 1** so short SKUs can use **v1** (fewest modules / largest cells at a given label QR size); previous floor still forced v3+ when v1 fit
- `print_label_local_test.py`: default rows from **`workspace/testing/data/retag_e2e_10_items.json`**; `--sample` for `SAMPLE_LABEL_ROWS`; `--file` / `--limit`

---

## [1.2.31] — 2026-03-26

### Changed
- Branded QR: default **logo ratio 0.38**; **minimum QR version 3** (larger modules vs v4 floor; long payloads still upgrade)

---

## [1.2.30] — 2026-03-26

### Changed
- Label footer lettermark: small **horizontal/vertical inset** so the wordmark is not flush to band edges

---

## [1.2.29] — 2026-03-26

### Changed
- Label footer: **wide lettermark** (`ecothrift_logo_letters.png`) width-first in the bottom band; bundled in PyInstaller

---

## [1.2.28] — 2026-03-26

### Changed
- Branded QR default logo ratio **0.42**

---

## [1.2.27] — 2026-03-26

### Changed
- Branded QR: default logo ratio **0.40** (very large overlays e.g. **0.48** are unreliable for scanning)

---

## [1.2.26] — 2026-03-26

### Changed
- Branded QR center logo: **larger** default (ratio **0.42**)

---

## [1.2.25] — 2026-03-26

### Changed
- Branded QR: **minimum QR version** (default **4**) for denser modules on short SKUs; longer payloads still upgrade as needed

---

## [1.2.24] — 2026-03-26

### Changed
- Branded QR center icon: **100×100** B/W asset; default logo overlay **larger** (ratio **0.32**)

---

## [1.2.23] — 2026-03-26

### Changed
- Label QR codes: **branded** center logo (Eco-Thrift icon + white pad) on top of QR; still **H** error correction; icon added to frozen `assets/`

---

## [1.2.22] — 2026-03-26

### Changed
- Label right column: **word limits** on title and brand (first words + `…`), tighter line caps, slightly **larger** fonts for readability

---

## [1.2.21] — 2026-03-26

### Changed
- Label QR codes use error correction **H** (high, ~30% recovery) instead of **L**

---

## [1.2.20] — 2026-03-26

### Fixed
- Price stripe: cents anchor corrected (`rb` at inner bottom-right) so `.XX` is not drawn past the right edge of the black band

---

## [1.2.19] — 2026-03-26

### Changed
- Price stripe: **diagonal layout** — large `$` top-left, cents bottom-right, dollar digits **left-justified** at `pad_x` and **vertically centered** between `$` and cents
- Left column: **equal** price band and QR band height (50/50)

---

## [1.2.18] — 2026-03-26

### Changed
- Price stripe: **top-aligned** (was vertically centered), **taller** black band (~54% height), larger dollar/`$`/cents and tier bumps for multi-digit prices
- Right column: **smaller logo band** (~28% height), slightly less top inset on title block

---

## [1.2.17] — 2026-03-26

### Changed
- Tighter margins (price band, columns, text inset, QR inset); slightly more room for copy (smaller logo band)
- Larger title, subtitle, and brand fonts; larger price-stripe `$` and cents

---

## [1.2.16] — 2026-03-26

### Changed
- **Typography:** larger title, title overflow, and brand on the label
- **Price stripe:** larger `$` and cents; smaller main dollar figure; dollars left-aligned to the right of the `$` column; cents still right-aligned on the third line

---

## [1.2.15] — 2026-03-25

### Removed
- Printed SKU under logo

### Changed
- Logo vertically centered in bottom band again

---

## [1.2.14] — 2026-03-25

### Added
- **SKU** text under the logo (`product_model` or `qr_data`)

### Changed
- **Logo** top-aligned in a slightly taller bottom band (room reserved above SKU)

---

## [1.2.13] — 2026-03-25

### Changed
- **Logo:** larger fit (uniform scale to cell), uses full column width and logo band; centered vertically in band

---

## [1.2.12] — 2026-03-25

### Changed
- **Price stripe:** bigger `$`; centered dollar amount line; cents still right-aligned

---

## [1.2.11] — 2026-03-25

### Changed
- **Price stripe:** stacked lines ($ / dollars / cents); thousands separators; scaling for long dollar strings

---

## [1.2.10] — 2026-03-25

### Changed
- **Price stripe:** tighter vertical padding and symbol gap; larger dollars with optional one-point grow to fill band height; cents closer to dollars

---

## [1.2.9] — 2026-03-25

### Changed
- **Price stripe:** `$` tucked upper-left; dollars + cents as one horizontal unit with cents tight to bottom-right of dollars

---

## [1.2.8] — 2026-03-25

### Changed
- **Price stripe:** `$` top-left, whole dollars left-aligned, cents right-aligned

---

## [1.2.7] — 2026-03-25

### Changed
- **Label price stripe:** clearer vertical spacing between `$` / dollars / cents (`anchor="lt"` + bbox-based advance; extra gap before cents)
- **QR sizing:** single rule from stripe width (~98% of column) so 3×2 and 1.5×1 share the same proportional logic

---

## [1.2.6] — 2026-03-25

### Fixed
- **GDI label print:** vertical placement is **top-aligned** (`py = 0`) after fit; horizontal **centering** unchanged. Vertical centering could split one label across **two** feeds when `VERTRES` is taller than a single label.

---

## [1.2.5] — 2026-03-25

### Fixed
- **GDI label print:** `send_image` now **fits** the bitmap inside the driver’s **printable** rectangle (`HORZRES`×`VERTRES`) and **centers** it. Drawing only from `LOGPIXELSX` at `(0,0)` often mis-sized or mis-aligned on thermal/Rollo (left clip + empty right when logical DPI and printable width disagree).

---

## [1.2.4] — 2026-03-25

### Changed
- Stripe column **⅓** width; **50/50** split: price band top half, QR bottom half (same proportions on 3×2 and 1.5×1)
- QR targets **~1″** (3×2) and **~0.5″** (1.5×1), snug within the lower cell

---

## [1.2.2] — 2026-03-25

### Changed
- Black price band: no SKU; price drawn as stacked lines (no overlap)
- QR code max size capped (especially on 3×2)

---

## [1.2.1] — 2026-03-25

### Changed
- Wider price column; QR placed under the price block in that column (full column width, margined)
- Second column: larger product text on top; logo fills column width at the bottom

---

## [1.2.0] — 2026-03-25

### Changed
- **Side Stripe label** (consultant Concept C): black left column for price + SKU, product copy + QR + logo on white; no rotation; no Code128; scaled for 3×2 and 1.5×1 stock at 203 DPI

### Removed
- Code128 strip and `python-barcode` dependency

---

## [1.1.1] — 2026-03-25

### Added
- Optional **brand** and **model** lines on labels (`product_brand`, `product_model` on `POST /print/label`)
- **Local test:** `dev_print_label_test.bat` / `scripts/print_label_local_test.py` — print sample rows without FastAPI (`--dry-run` → PNGs in `output/`)

---

## [1.1.0] — 2026-03-25

### Added
- V2-inspired label layout: branding column (logo + Eco-Thrift + tagline on large stock), centered QR, rotated price and product title with vertical rule
- `label_size_preset` in persisted settings: `3x2` or `1.5x1` (landscape inches at 203 DPI); configurable on built-in `http://127.0.0.1:8888/` and dashboard Settings when the print server is online
- Optional bundled logo `printserver/assets/ecothrift_logo_bw.png` for the branding column

### Changed
- Code128 linear barcode: **3×2** only (thin strip under content); **1.5×1** is QR-only

---

## [1.0.7] — 2026-03-25

### Added
- Installer (`installer/setup.py`) removes legacy **V2** print stack before installing **V3**: Startup VBS, `C:\DashPrintServer` / `C:\PrintServer` when they look like Python+v2 installs (`print_server.py` + `venv\`), plus existing port-8888 / frozen-exe stop
- `installer/uninstall_legacy_prior.bat` — optional manual cleanup for IT (same goals, CMD best-effort)

---

## [1.0.6] — 2026-02-25

### Fixed
- Update check no longer blocked by browser CORS policy — version check is now proxied through the print server itself (`GET /manage/check-update`) so no cross-origin request is ever made from the browser
- Auto-start toggle now shows an **"Enabled"** (green) / **"Disabled"** (grey) text label next to the switch so the current state is always unambiguous
- Added `http://127.0.0.1:8888` to Django `CORS_ALLOWED_ORIGINS` as an additional fallback

---

## [1.0.5] — 2026-02-25

### Fixed
- Uninstall from `/manage` now works correctly — no longer requires `setup.exe` in the install directory; cleanup is performed inline with a detached process
- Update check runs automatically on `/manage` page load — no manual button click required
- Update check URL defaults to the production dashboard (`dash.ecothrift.us`) out of the box; no manual `settings.json` editing needed
- Download link on `/manage` now correctly resolves to the S3 file URL (`download_url` field added to public version endpoint)
- Installer now kills any process listening on port 8888 (not just `ecothrift-printserver.exe`) — fixes silent reinstall failure when a dev server was running as `python.exe`
- `distribute.py` version check no longer breaks when Django shell prints import noise to stdout
- Post-uninstall page shows a clear "Server stopped — close this window" message instead of a silently failing `window.close()` call

---

## [1.0.4] — 2026-02-25

### Fixed
- Setup exe is now self-contained: server exe is bundled inside the installer
- Users download one file (`ecothrift-printserver-setup-v1.0.4.exe`), run it, installs everything
- `distribute.bat` now uploads the setup exe (not the raw server exe) to S3

---

## [1.0.3] — 2026-02-25

### Added
- `/manage` page: status, uptime, auto-start toggle, latest-version check, full changelog, uninstall
- Public (no-auth) Django endpoint for version checking from the management page
- Installer now opens `http://127.0.0.1:8888/manage` in browser automatically after install
- `--uninstall` CLI flag on `setup.exe` for headless uninstall triggered from `/manage`

---

## [1.0.2] — 2026-02-25

### Fixed
- Installer GUI now appears correctly (Tkinter `font` keyword conflict resolved)
- Print/test calls no longer time out when using PDF or virtual printers (timeout raised to 120 s)
- Build script now kills locked exe before rebuilding (no more `PermissionError` if server is running)

---

## [1.0.1] — 2026-02-25

### Fixed
- Labels and receipts now print correctly on all Windows printers (GDI via `win32ui` instead of raw bytes)
- Print server no longer crashes when launched silently via the installer (`--noconsole` PyInstaller mode)
- Distribution script no longer requires credentials — uses Django management commands directly

---

## [1.0.0] — 2026-02-25

### Added
- Initial release
- FastAPI server on localhost:8888
- `GET /health` — server status, version, printer count
- `GET /printers` — enumerate Windows printers with status
- `GET /settings` / `PUT /settings` — persist label/receipt printer assignment
- `GET /` — built-in browser-based configuration UI
- `POST /print/label` — print inventory labels (GDI, works with any Windows printer)
- `POST /print/test` — test label
- `POST /print/receipt` — print POS receipts (GDI text, monospace)
- `POST /print/test-receipt` — test receipt
- `POST /drawer/control` — ESC/POS cash drawer kick via receipt printer
- Windows installer (`setup.exe`) with auto-start option
- Settings persisted to `settings.json` next to executable
