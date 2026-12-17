VERSION = "1.15.0"
RELEASE_NOTES = (
    'Workspaces: name this computer (Retail-1, Processing-3) and say which label is loaded in each printer; Dash prints '
    'every tag on the printer with the right label, and shows when the Windows paper size is wrong.'
)

# Default URL for the public version-check endpoint on the dashboard backend.
# Users can override this in settings.json via the /manage page (useful for local dev).
UPDATE_CHECK_URL = "https://dash.ecothrift.us/api/core/system/print-server-version-public/"

CHANGELOG = """\
## [1.15.0] — 2026-12-17 (install on every computer with a label printer)

Owner 2026-12-17 (Dash Update #322): "think of the cleverest way to set up a general work space with multiple printers".

- `GET` / `PUT /workspace`: this computer's name and one card per printer (number, brand, label loaded: size and color),
  in settings.json. Each label printer is answered with the paper size Windows has for it and whether that is its label.
  `GET /workspace/cards` is the cards alone. Saving also sets the label printer (the green one) and the receipt printer.
- `/print/tags` takes `send_size`: the label size goes to the driver with the job, so the Windows paper setting does not
  matter. The size is read back; a driver that does not take it prints as before.

## [1.14.0] — 2026-12-17 (install on the computers that print price tags or bin labels; replaces 1.13.0)

Owner 2026-12-17 (Dash Update #322): "2.25x1.25 this might be a good size for 1 pink bin size"; "Move Non over a lot. In
general take this from B to A+ (i HATE the Qr not filling the width"; "I do need a 1.5 x 1 option still".

- The `bin` label is redrawn, made for 2.25 x 1.25 and 1.5 x 1: the QR fills its column, with Retail and WEEKLY at the
  same width; Non sits in the middle of the list; a thin line where the weekend price ends; FREE white on black; the
  title always one line, cut at a whole word. Same data from Dash.

## [1.13.0] — 2026-12-17 (install on the computers that print price tags)

Owner 2026-12-17 (Dash Update #322): THE BINS go live Fri 12-18. Weekly bins get cheaper every day, Fri to Thu.

- `/print/tags` draws a new kind, `bin`: label F (owner 12-14): the title across the top, a line, then the QR (BN-<SKU>)
  with Retail and WEEKLY under it on the left, and Non / Mbr over the seven days on the right. Dash sends every price.
- Made for 1.5 x 1 and 3 x 2 pink stock (black print); a long title takes two lines on 3 x 2. Dash sends the printer
  for each size (retail: a pink small and a pink big printer).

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
  (``send_raw_paced``), so the printer's memory never fills. A long receipt takes about 3 seconds. The test receipt uses
  the same path.

## [1.9.4] — 2026-10-16 (install on every register: REG-01, REG-02, TRAIN)

### Changed
- **Member block:** ``+20.00 ThriftBucks today · 35.00 used``: no minus in front of the used amount (owner 2026-10-16).
- **Non-member block:** ``You missed out on:`` over ``12.60 ThriftBucks and 3-day returns`` (owner 2026-10-16).

## [1.9.3] — 2026-10-16 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-16: the whole receipt, decided line by line (rulebook V6, B12).

### Changed
- **Top:** the logo, then the address and hours; receipt number, date and cashier on one line.
- **Items in groups:** a member's under a black **3-DAY RETURN** bar and a **SOLD AS IS** heading, each with its own
  ITEM · THRIFTBUCKS · PRICE headers and a ``+9.60`` ThriftBucks column; a non-member's under **ALL SALES FINAL ·
  SOLD AS IS** with an IF MEMBER column. The per-item sub-lines are gone.
- **Totals:** Items total (when ThriftBucks paid part), ThriftBucks used, Subtotal, Tax, TOTAL; payment on one line.
- **The black block:** a member's ``+20.00 ThriftBucks today · -35.00 used`` (or ``-35.00 ThriftBucks instantly:
  $17.50 off``) and the B12 line at normal size, with new words: ``ThriftBucks are Thrift+ rewards. Use them starting
  tomorrow; they expire 30 days after you collect them. No cash value. Terms: ecothrift.us/terms``. A non-member's
  ``You missed +12.60 ThriftBucks and 1 return``, ``Join free: ecothrift.us/join``, ``All sales final · Sold AS IS``.
- No use-by dates, no balances, no thank-you line.

## [1.9.2] — 2026-10-16 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-16: 1.9.1's black block printed striped (the printer leaves a white strip between white-on-black
text lines). New design.

### Changed
- **The receipt prints as one picture** at the printer's width (576 dots, ESC/POS ``GS v 0`` in 128-row bands): a
  solid black block, the logo at the top, the same layout as the preview. If drawing it fails for any reason the
  text tape prints instead (``format_receipt_tape``), so a sale's receipt always prints.
- **Under the logo:** the address and store hours (the logo says the name; no phone, owner 2026-10-16).
- **A sub-line under every item, ThriftBucks first:** ``+9.60 ThriftBucks`` on the left and the mark (``3-day
  return`` or ``AS IS``) in bold on the right; a non-member's reads ``Join for +9.60 ThriftBucks`` and ``3-day return``
  when the line would be one for a member (from the line's ``bucks`` and ``join_mark``; an older dashboard's payload
  prints the mark alone).
- **The block says this trip, no balances:** a member's ``You collected 20.00 ThriftBucks, use by Nov 19`` and/or
  ``You used 35.00 ThriftBucks`` (or ``You used 35.00 ThriftBucks instantly: $17.50 off``), ``You have 2 items that
  qualify for 3-day returns``, ``SOLD AS IS unless marked 3-day return``, and the B12 line in small type; a
  non-member's ``You missed out on 12.60 ThriftBucks and 1 item that qualifies for a 3-day return``. Thrift+ credit
  that paid part of the total is a payment row. The 3-day returns explanation line is gone.
- **Google review line:** bigger and bold, still one line.

## [1.9.1] — 2026-10-16 (install on every register: REG-01, REG-02, TRAIN)

Owner 2026-10-16: the receipt was too busy. Everything Thrift+ moves into one black block at the bottom.

### Changed
- **The black block at the bottom** (ESC/POS white on black, so the registers print it as the preview shows):
  - a member: ``THRIFT+ MEMBER Pat``, this trip's ThriftBucks (``ThriftBucks collected 20.00, use by Nov 19``, or
    ``Redeemed instantly: 35.00 ThriftBucks, $17.50 off``; ``ThriftBucks used 35.00`` when kept ThriftBucks paid),
    Thrift+ credit used, the balances (a zero credit balance is left off), ``SOLD AS IS unless marked 3-day return
    above``, then the 3-day returns line and the B12 line word for word in small type;
  - a non-member: ``NON-MEMBER``, ``You missed 12.60 ThriftBucks today`` (from the dashboard's ``guest_line``), how to
    join, ``All sales final. Sold AS IS.``;
  - no Thrift+ on the receipt (Thrift+ off): the NO REFUNDS block as before.
- **Google review:** one small line right above the black block (``Google review: 5% off your next visit, max $5``).
  The framed coupon and its five lines of fine print are gone.
- The Thrift+ lines after payment, the non-member line under the items, the big THANK YOU and the "Questions?"
  lines are gone (the block says it all).

## [1.9.0] — 2026-10-16

Thrift+ receipts to the 10-12 Thrift+ policy (rules V4, A3, B2, B5, B12, W1, W9).
ESC/POS (the ``POST /print/receipt`` path), GDI text and PNG print the same lines.

### Added
- **Thrift+ block:** ``receipt_data.thrift_plus`` prints after payment. A member
  receipt shows:
  - ``THRIFT+ MEMBER Pat``: the member's first name, or nothing after the words
    (owner 2026-10-14: there is no Thrift+ card, so no card and no last 4);
  - ``ThriftBucks collected 35.00, use by Nov 19``, or
    ``Redeemed instantly: 35.00 ThriftBucks, $17.50 off`` (one choice per trip);
  - ``Thrift+ credit used $50.00`` when credit paid part of the total;
  - both balances: ``Your ThriftBucks 35.00, use by Nov 19`` and
    ``Thrift+ credit $12.20``;
  - the B12 line, word for word, ``ThriftBucks are Thrift+ rewards: use within
    30 days of collecting. No cash value. Terms: ecothrift.us/terms``, and the
    3-day returns line.

  ThriftBucks print as a number next to their label, never with "$"; Thrift+
  credit and the instant redemption print in dollars. A non-member receipt prints
  the dashboard's ``guest_line`` (what membership would have collected) and "Free
  to join Thrift+. Ask at the register."
- **ThriftBucks used:** ``thrift_plus.bucks_used`` prints ``ThriftBucks used 33.27``
  (no "$") above Subtotal, because kept ThriftBucks come off before tax.
- **Line marks:** on a member receipt each line prints its ``items[].mark`` under
  it, "3-day return" or "AS IS". A non-member receipt
  (``thrift_plus.guest_all_as_is``) prints "Non-member: All sales final. Sold AS
  IS." once, under the items (owner 2026-10-15: "Non-member" replaces "guest").
- **Member policy:** a member receipt ends with "All sales final except Thrift+
  3-day returns on lines marked 3-day return. Sold AS IS." (PNG card: SOLD AS IS).
  Non-member receipts and receipts without Thrift+ keep the NO REFUNDS block unchanged.
- **Training:** ``training: true`` prints "TRAINING - NOT A SALE" at the top and
  the bottom.
- A ThriftBucks row in the ``savings`` breakdown (e.g. "ThriftBucks used") prints
  without "$".

### Payload
- ``items[].mark``: ``"3-day return"``, ``"AS IS"`` or absent. ``training``: bool.
- ``thrift_plus``: ``member`` (the first name), ``collected``, ``use_by``,
  ``instant_off``, ``instant_bucks``, ``bucks_used``, ``credit_used``,
  ``balances`` {``bucks``, ``bucks_use_by``, ``credit``}, ``guest_all_as_is``
  (``false`` on a member receipt), ``guest_line``, ``non_member_line`` (the
  non-member line's words; without it the same words print). Amounts are decimal strings;
  dates are ISO and print as "Nov 19". A ``card_last4`` key is ignored.

### Compatibility
- Receipts without ``thrift_plus`` or ``training`` print exactly as in 1.8.0.
- Missing or bad keys never fail a print. The pre-10-12 ``thrift_plus`` shape
  prints only the member line and the two balances.
- Until 1.9.0 is on a register, its receipts leave out the Thrift+ block, the
  marks and the ThriftBucks used line (the items then won't add up to the
  subtotal).

---

## [1.8.0] — 2026-09-09

### Added
- **Drawer pin ``both``:** ``drawer_pin`` accepts ``0`` (pin 2), ``1`` (pin 5),
  or ``both`` (pulse pin 2 then pin 5). Default is ``both``. Selectable on
  ``/`` and via ``GET``/``PUT`` ``/settings``.
- **``POST /drawer/control`` pin:** optional ``pin`` overrides the saved
  setting for a test kick.

### Changed
- Kick pulse is ``60`` / ``120`` (2 ms units → 120 ms on / 240 ms off).
- ``POST /print/receipt`` with ``open_drawer`` prepends the kick bytes to
  the receipt RAW job so the pulse is not a second spooler job. Kick
  build failure still leaves ``drawer_opened: false`` and prints the
  receipt.

---

## [1.7.0] — 2026-09-09

### Added
- **Card surcharge block:** ``receipt_data.card_type`` / ``card_amount`` /
  ``card_surcharge`` / ``card_charged_total`` / ``card_surcharge_percent``
  print after payment on ESC/POS, GDI text, and PNG. Credit shows base,
  3% line, charged total, and a disclosure. Debit shows Card (Debit) only.
- **Drawer pin setting:** ``drawer_pin`` in ``settings.json`` (0 = pin 2,
  1 = pin 5), editable on the built-in ``/`` UI next to Open Drawer.

### Changed
- ``POST /print/receipt`` isolates the cash-drawer kick from the receipt
  ``try``. A kick failure logs a warning and sets ``drawer_opened: false``
  without marking the receipt as failed.

---

## [1.6.0] — 2026-09-07

### Added
- **YOU SAVED block:** ``receipt_data.savings`` (``{total, lines:[{label, amount}]}``)
  prints under TOTAL on ESC/POS, GDI text, and PNG. Breakdown lines are whatever
  the dashboard sends (Labor Day, Summer, Google Review, etc.).

### Changed
- Legacy ``you_saved`` (a single number) now prints under TOTAL instead of above
  Subtotal, so an un-updated dashboard still matches the new placement.

---

## [1.5.1] — 2026-09-05

### Added
- **1.25×1.25 paper preset:** square stock at 203 DPI, selectable with ``3x2`` and ``1.5x1``
  on the built-in ``/`` UI, ``GET``/``PUT`` ``/settings``, and dashboard Settings.

---

## [1.5.0] — 2026-08-26

### Changed
- **Receipts print raw ESC/POS:** ``POST /print/receipt`` and ``/print/test-receipt`` send
  ``format_receipt`` bytes through ``send_raw`` instead of GDI text. The driver no longer
  shrink-to-fits a short receipt onto a tall page, so type is full size edge to edge.
- **Receipt layout:** storefront header (name, tagline, address, phone, store hours), a
  ``THANK YOU`` block with the all-sales-final policy, and a framed Google review coupon —
  5% off the next visit, up to $5 — with its terms as the last thing on the tape.
- **Policy copy:** final sale plus “we test as much as we can… please test before you buy”
  (no used/donated / sold-as-is line).

### Fixed
- **Missing glyphs:** en/em dashes, bullets, curly quotes and the like are folded to ASCII
  before the cp437 encode, so they no longer print as ``?``.
- **GDI text fallback:** ``send_text`` now sizes a 72mm-wide page to the content height and
  paginates, for anyone still printing receipts through a driver page.

---

## [1.4.1] — 2026-07-09

### Fixed
- **Custom label print safety:** image/PDF requests now enforce decoded upload limits,
  PDFs are capped at 10 pages, and raster dimensions/pixel counts are validated before
  printing. Invalid jobs return a clean failed response.
- **Pre-sized image labels:** image-copy jobs bypass printable-area fitting so dashboard
  rasters keep their intended physical size; PDF jobs retain printable-area fitting.

---

## [1.4.0] — 2026-07-09

### Added
- **Custom label printing (Label Studio):** ``POST /print/image-copies`` prints a pre-rendered
  raster N times; ``POST /print/pdf-copies`` rasterizes a PDF (PyMuPDF, grayscale, 203 DPI) and
  prints it N times. Both use the existing GDI ``send_image`` path and the label printer role.
  Dependency: ``pymupdf``.

### Fixed
- **Installer / legacy cleanup:** V2 Startup-shortcut sweep now removes both
  ``Eco-Thrift Print Server.vbs`` and ``EcoThrift Print Server.vbs`` (no hyphen).

---

## [1.3.0] — 2026-06-12

### Added
- **Batch label printing:** ``POST /print/labels`` accepts a list of labels and spools them all in one request (printer resolved once; per-label failures don't stop the run). The dashboard sends one call per check-in instead of one per label.

---

## [1.2.38] — 2026-03-28

### Changed
- **Price stripe:** finer ``big_base`` ladder by dollar **digit count** (``nd`` 4–8+), so long comma-formatted amounts fit at **scale 1.0** on 1.5×1 / 3×2 without shrinking

---

## [1.2.37] — 2026-03-27

### Changed
- **Price stripe:** smaller **``$``** glyph; larger **dollar line** and **cents** (``big_base`` tiers + cent scale; fallback sizes aligned)

---

## [1.2.36] — 2026-03-27

### Changed
- **Price stripe:** when **whole dollars are 0** (e.g. ``$0.75``), draw **``$`` + cents only** — no large middle ``0`` line; separate fit loop for two glyphs

---

## [1.2.35] — 2026-03-27

### Changed
- **Price stripe:** fit loop uses scales **1.0 → 0.5** step **0.01** (``int()`` may plateau across steps); optional ``price_fit_stats`` on ``generate_label`` reports ``first_fit_scale`` and ``used_fallback``
- **Dev:** ``scripts/label_price_fringe_grid.py`` — fringe PNGs + console summary under ``output_label_fringe_review/`` (gitignored)

---

## [1.2.34] — 2026-03-26

### Changed
- **Price stripe:** large **dollar digits** use extra **left inset** (``pad_x + max(3, col1_w // 22)``); ``$`` stays at ``pad_x``; layout fit check uses the new x

---

## [1.2.33] — 2026-03-26

### Changed
- **Label QR:** **plain QR** (no center logo overlay); removed ``services.branded_qr``
- **Label footer:** **legacy** ``ecothrift_logo_bw.png`` only; removed wide lettermark (``ecothrift_logo_letters.png``) and lettermark-specific inset
- **PyInstaller:** bundle only ``ecothrift_logo_bw.png`` (no icon/letters assets)

---

## [1.2.32] — 2026-03-26

### Changed
- **Label QR:** **minimum QR version floor 1** so ``best_fit`` can pick **v1** for short SKUs (largest modules at a given pixel size); floors 3–4 were still forcing a denser grid when v1 fits
- **Local label test:** default data file ``workspace/testing/data/retag_e2e_10_items.json`` (``--sample`` for embedded rows; ``--file`` to override)

---

## [1.2.31] — 2026-03-26

### Changed
- **Label QR:** branded default **logo ratio 0.38**; **minimum QR version 3** (larger modules on short payloads; long payloads still upgrade)

---

## [1.2.29] — 2026-03-26

### Changed
- **Right column footer:** **wide wordmark** (``assets/ecothrift_logo_letters.png``) scales to **fill column width**; QR column still uses round branded icon. Slightly shorter footer band; legacy ``ecothrift_logo_bw.png`` still used if letters asset missing

---

## [1.2.28] — 2026-03-26

### Changed
- **Label QR:** default branded logo ratio **0.42**

---

## [1.2.27] — 2026-03-26

### Changed
- **Label QR:** default branded logo ratio **0.40** (ratios **~0.48+** often fail to scan on phones despite H correction)

---

## [1.2.26] — 2026-03-26

### Changed
- **Label QR:** **larger** branded center logo (``DEFAULT_LOGO_RATIO`` **0.42**)

---

## [1.2.25] — 2026-03-26

### Changed
- **Label QR:** enforce **minimum QR version** (default **4**) so short payloads still use a finer module grid; long payloads still auto-scale up as needed

---

## [1.2.24] — 2026-03-26

### Changed
- **Label QR:** center icon updated to **100×100** B/W source; **larger** default overlay (``DEFAULT_LOGO_RATIO`` **0.32**)

---

## [1.2.23] — 2026-03-26

### Changed
- **Label QR:** **branded** — circular logo composited in center (white pad ring) over QR; still **error correction H**; grayscale for thermal. Icon file ``assets/ecothrift_logo_icon.png`` (bundled in exe).

---

## [1.2.22] — 2026-03-26

### Changed
- **Right column:** title/brand clipped to **leading words** (ellipsis if cut); fewer lines (bold **2** + sub **1** + brand **1**); slightly **larger** title/sub/brand fonts

---

## [1.2.21] — 2026-03-26

### Changed
- **Label QR:** error correction **H** (high, ~30% recovery) instead of **L** (~7%)

---

## [1.2.20] — 2026-03-26

### Fixed
- **Price stripe:** cents used **wrong anchor** (``lb`` at the inner corner drew text to the **right** of the band). Now **``rb``** so cents sit bottom-right **inside** the black stripe.

---

## [1.2.19] — 2026-03-26

### Changed
- **Price stripe:** large **$** top-left; **cents** bottom-right (~23×fs); **dollar digits** left at ``pad_x``, vertically centered between ``$`` and cents; **equal** price/QR column heights (50/50)

---

## [1.2.18] — 2026-03-26

### Changed
- **Price stripe:** top-aligned stack (no vertical centering); **taller** left price band (~54% height); tighter internal gaps; larger **$** / dollar / cents sizes and **big_base** tiers (esp. 3–5 digit dollars)
- **Right column:** smaller **logo band** (~28% height); slightly higher text start

---

## [1.2.17] — 2026-03-26

### Changed
- **Margins:** slimmer price-stripe padding, column gap, right margin, QR inner margin, text column inset; slightly shorter logo band (~34% height); tighter line spacing for title/brand
- **Typography:** title **25×fs**, subtitle **20×fs**, brand **18×fs** bases
- **Price stripe:** larger **$** (23×fs) and **cents** (21×fs); dollar line tiers slightly larger; fallback fonts bumped

---

## [1.2.16] — 2026-03-26

### Changed
- **Right column:** larger **title** (22×fs), **subtitle** (17×fs), **brand** (15×fs) bases; N/A price uses same title weight
- **Price stripe:** larger **$** and **cents**; **dollar amount** line smaller; dollars **left-aligned** starting at ``pad_x + width($) + gap`` (no longer centered); removed post-loop dollar **growth** pass; slightly tighter dollars↔cents gap

---

## [1.2.15] — 2026-03-25

### Removed
- **Printed SKU** line under the logo (reverted)

### Changed
- **Logo** again **vertically centered** in the bottom band (~36% height); uniform contain-fit in full column × band unchanged

---

## [1.2.14] — 2026-03-25

### Added
- **SKU** under the logo: **`product_model`** if set, else **`qr_data`**, up to 2 centered lines (small type)

### Changed
- **Logo** pinned to the **top** of the bottom band with height above the SKU strip (~38% band); slightly **taller** band so the mark sits a bit higher

---

## [1.2.13] — 2026-03-25

### Changed
- **Logo:** scales with **uniform “contain”** in the full text-column width × logo band height (no inner margin); **taller band** (~36% height); **vertically centered** in the band (reads higher than bottom-pinned); **1px** clamp from outer border only

---

## [1.2.12] — 2026-03-25

### Changed
- **Price stripe:** larger **$** glyph; **dollars** line **horizontally centered** in the stripe; cents line unchanged (right)

---

## [1.2.11] — 2026-03-25

### Changed
- **Price stripe:** **$**, **dollars**, and **cents** on **separate lines** again (dollars left, cents right); **comma thousands** in dollar display; font tiers + extra scale step for long amounts (`$##,###` and similar)

---

## [1.2.10] — 2026-03-25

### Changed
- **Price stripe:** smaller **vertical** insets and **$**→dollars gap; **larger** dollar cap (+grow pass to fill usable height); **tighter** dollars↔cents gap; slightly smaller **$** / cents so the main figure dominates

---

## [1.2.9] — 2026-03-25

### Changed
- **Price stripe:** **``$``** small, upper-left of the band; **dollars** large, left-aligned; **cents** immediately to the right of dollars, **bottom-aligned** to dollars (reads as one figure, not three stacked lines)

---

## [1.2.8] — 2026-03-25

### Changed
- **Price stripe:** **``$``** small, **top-left**; **dollars** left-aligned under it; **cents** right-aligned (retail-style decomposition)

---

## [1.2.7] — 2026-03-25

### Changed
- **Price stripe:** larger vertical gaps; **dollars↔cents** gets extra spacing; lines drawn with **anchor ``lt``** and **y** advanced from each line’s ``textbbox`` bottom (fixes overlap from ascender/default metrics)
- **QR:** target side is **~98% of stripe column width** on all presets (same relative layout as before for 3×2 vs 1.5×1; no separate inch constants)

---

## [1.2.6] — 2026-03-25

### Fixed
- **GDI label print:** after fitting to the printable rect, bitmap is **top-aligned** vertically (``py = 0``). **Vertical centering** could place art in the middle of a driver page taller than one label, clipping the top and using **two** physical labels.

---

## [1.2.5] — 2026-03-25

### Fixed
- **Windows GDI printing:** label bitmap **fits** inside **HORZRES×VERTRES** and is **centered** (avoids left clip / right gap when driver DPI and printable area disagree)

---

## [1.2.4] — 2026-03-25

### Changed
- **Unified layout** for **3×2** and **1.5×1** (same 3:2 geometry): stripe column **⅓** width, text/logo **≈⅔**
- Column 1: **top half** black price band, **bottom half** white QR cell; square QR centered with modest margins
- QR target side: **~1″** (3×2) / **~0.5″** (1.5×1), clamped to the lower cell (snug, not wider than column)
- Right column: shared **logo zone** fraction (~32% height); title fonts scale only via `fs` (no preset-specific type sizes)

---

## [1.2.3] — 2026-03-25

### Changed
- **3×2 layout:** price column ~**48%** width; QR uses padded inner box with **~0.68″** max side (still square, still bounded by available height under the price band)
- **Logo:** scale to target **full text column width** first, then shrink by height if needed
- Title/meta font sizes tuned slightly for 3×2 vs 1.5×1

---

## [1.2.2] — 2026-03-25

### Changed
- Price column: **SKU removed** from black band; **$ / dollars / cents** laid out **vertically** using measured heights + font scaling so values do not overlap
- **QR size capped** (~0.52″ max side on 3×2, ~0.48″ on 1.5×1, also limited by column width) so it no longer fills the lower-left panel

---

## [1.2.1] — 2026-03-25

### Changed
- Label columns: **wider price band** (~44% width); **QR below price** in column 1, sized to column width with margins
- Column 2: **larger** title / brand / model (upper area); **logo scaled to column width** at bottom

---

## [1.2.0] — 2026-03-25

### Changed
- **Label design:** "Concept C: Side Stripe" (see `.ai/extended/print-server.md`): landscape image built directly (no rotation); left ~33% black column with white `$` / dollars / cents / separator / SKU; right area title (bold then regular lines), centered QR (`ERROR_CORRECT_H`, NEAREST resize), logo at bottom; 1px border; only black/white gray values (0/255)
- **Code128** linear barcode removed from labels (QR + SKU in stripe only)
- Layout scales from reference 305×203px to both `3x2` and `1.5x1` presets at 203 DPI

### Removed
- `python-barcode` dependency (no longer used)

---

## [1.1.1] — 2026-03-25

### Added
- Optional `product_brand` and `product_model` on `LabelPrintRequest` (right column under title)
- `label_test_data.SAMPLE_LABEL_ROWS` + `scripts/print_label_local_test.py` and `dev_print_label_test.bat` — print sample labels without starting the server (default queue: `DEFAULT_LABEL_PRINTER`); `--dry-run` writes PNGs to `output/`
- `generate_label(..., label_size_preset=...)` override for one-off renders

---

## [1.1.0] — 2026-03-25

### Added
- **Label redesign:** three-column layout (logo + wordmark | QR | vertical price + product title), optional tagline on 3×2
- **Paper presets:** `label_size_preset` in `settings.json` — `3x2` (3″×2″) for testing, `1.5x1` (1.5″×1″) for production; exposed on built-in `/` UI and `GET`/`PUT` `/settings`
- Bundled monochrome logo at `assets/ecothrift_logo_bw.png` (skipped gracefully if missing)

### Changed
- Label width/height are derived from preset × `LABEL_DPI` (203); legacy `LABEL_WIDTH_INCHES` / `LABEL_HEIGHT_INCHES` kept as documentation fallback only
- **Code128:** drawn only on `3x2` (narrow bottom strip); omitted on `1.5x1` for scan reliability

---

## [1.0.7] — 2026-03-25

### Added
- Windows installer (`setup.py`) runs `cleanup_legacy_prior()` on **Install** and at start of **Uninstall**:
  stops `ecothrift-printserver.exe` and listeners on port 8888, removes V2 Startup
  `Eco-Thrift Print Server.vbs`, deletes `%SystemDrive%\\DashPrintServer` / `%SystemDrive%\\PrintServer` only when
  both `print_server.py` and `venv\\` are present (avoids wiping unrelated folders)
- Optional IT batch: `printserver/installer/uninstall_legacy_prior.bat` (best-effort CMD mirror)

---

## [1.0.6] — 2026-02-25

### Fixed
- Update check no longer blocked by browser CORS policy — version check is now proxied
  through the print server itself (GET /manage/check-update) so no cross-origin request
  is ever made from the browser
- Auto-start toggle now shows an "Enabled" (green) / "Disabled" (grey) text label next
  to the switch so the current state is always unambiguous

---

## [1.0.5] — 2026-02-25

### Fixed
- Uninstall from /manage now works correctly (no longer requires setup.exe in install dir)
- Update check runs automatically on /manage page load — no button click required
- Update check URL defaults to production dashboard; no manual settings.json editing needed
- Download link on /manage now correctly resolves to the S3 download URL
- Installer now kills any process on port 8888 (not just ecothrift-printserver.exe) — fixes
  silent reinstall failure when dev server was running as python.exe
- distribute.py version check no longer breaks when Django shell prints import noise
- Post-uninstall page shows clear "Server stopped" message instead of silently failing window.close()

---

## [1.0.4] — 2026-02-25

### Fixed
- Setup exe is now self-contained: server exe is bundled inside the installer
- Users download one file (ecothrift-printserver-setup-vX.exe), run it, and it installs
- distribute.bat now uploads the setup exe (not the raw server exe) to S3

---

## [1.0.3] — 2026-02-25

### Added
- /manage page: status, uptime, auto-start toggle, latest-version check, changelog, uninstall

---

## [1.0.2] — 2026-02-25

### Fixed
- Installer GUI now appears correctly (Tkinter font keyword conflict resolved)
- Print/test calls no longer time out when using PDF or virtual printers (timeout raised to 120s)
- Build script now kills locked exe before rebuilding (no more PermissionError if server is running)

---

## [1.0.1] — 2026-02-25

### Fixed
- Labels and receipts now print correctly on all Windows printers (GDI via win32ui instead of raw bytes)
- Print server no longer crashes when launched silently via the installer (--noconsole PyInstaller mode)
- Distribution script no longer requires credentials - uses Django management commands directly

---

## [1.0.0] — 2026-02-25

### Added
- Initial release
- FastAPI server on localhost:8888
- GET /health - server status, version, printer count
- GET /printers - enumerate Windows printers with status
- GET /settings / PUT /settings - persist label/receipt printer assignment
- GET / - built-in browser-based configuration UI
- POST /print/label - print inventory labels (GDI, works with any Windows printer)
- POST /print/test - test label
- POST /print/receipt - print POS receipts (GDI text, monospace)
- POST /print/test-receipt - test receipt
- POST /drawer/control - ESC/POS cash drawer kick via receipt printer
- Windows installer (setup.exe) with auto-start option
- Settings persisted to settings.json next to executable\
"""

HOST = "127.0.0.1"
PORT = 8888

LABEL_DPI = 203
# Default Windows printer queue for local/dev label scripts (Rollo thermal, etc.).
DEFAULT_LABEL_PRINTER = "Rollo Printer"
# Default Windows queue name for receipt role when unset / not saved (must match an installed printer).
DEFAULT_RECEIPT_PRINTER = "Receipt Printer"
# Legacy fallback if preset unknown (prefer label_size_preset in settings.json).
LABEL_WIDTH_INCHES = 2.25
LABEL_HEIGHT_INCHES = 1.25

# Landscape label sizes: preset key -> (width_inches, height_inches).
LABEL_SIZE_PRESETS: dict[str, tuple[float, float]] = {
    "3x2": (3.0, 2.0),
    "1.5x1": (1.5, 1.0),
    "1.25x1.25": (1.25, 1.25),
}
DEFAULT_LABEL_SIZE_PRESET = "3x2"

RECEIPT_WIDTH_CHARS = 48  # 80mm thermal printers ≈ 48 chars at standard font

# Native render scale for ``render_receipt_to_image`` (canvas, fonts, spacing) and matching
# ``send_image(..., source_dpi=LABEL_DPI * RECEIPT_RENDER_SCALE)`` so physical width stays ~80mm
# while Pillow rasterizes at higher resolution.
RECEIPT_RENDER_SCALE = 3

DRAWER_PIN = "both"  # 0 = pin 2, 1 = pin 5, "both" = pulse pin 2 then pin 5
DRAWER_ON_MS = 60
DRAWER_OFF_MS = 120
