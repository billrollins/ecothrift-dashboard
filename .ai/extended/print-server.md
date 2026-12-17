<!-- Last updated: 2026-12-09 (1.11.0 released: the pallet tag, #282; earlier 2026-11-20: 1.10.0 the member receipt block, #193; 2026-11-11: the return receipt, #90; one Printing screen, every choice per computer; tags 1.9.12) -->

# Print Server — Extended Context

## Overview

The print server is a **separate FastAPI application** at `http://127.0.0.1:8888`. Source: [`printserver/`](../../printserver/). Stores download **`ecothrift-printserver-setup.exe`** from the V3 dashboard (S3 + `PrintServerRelease`). **Not** a Windows Service — auto-start is **HKCU Run** (`EcoThriftPrintServer`).

## Architecture

- **Print server**: FastAPI on localhost:8888
- **Dashboard**: Django + React → HTTP (`frontend/src/services/localPrintService.ts`)
- **Timeouts**: ~5s normal, ~120s for print jobs (virtual PDF printers)

## Frontend: `localPrintService.ts`

| Method | Purpose |
|--------|---------|
| `isAvailable()` | Health check (2s timeout) |
| `getHealth()`, `listPrinters()` | Status and Windows printers |
| `getSettings` / `updateSettings` | **Requires V3** — persisted in `settings.json` next to installed exe |
| `printLabel`, `printTest`, `printReceipt`, `openCashDrawer`, etc. | Printing. `printReceipt` may return `drawer_opened` (`true`/`false`/`null`). Since 2026-10-21 `printReceipt` and `openCashDrawer` **throw `PrintFailedError`** when the server answers `success: false` (it answers 200 either way); `printErrorMessage(err)` gives the plain reason. |
| Receipt payload `copy: true` | A reprint (Dash logs it first). Print server **1.9.8** bands it **COPY - NOT THE ORIGINAL** at the top and the bottom (picture, tape and text, like TRAINING); Dash also puts COPY in `receipt_number` for older servers. |

Printer assignment is **on the print server**, shared by all browsers on the PC.

## Backend release tracking

- Models: `PrintServerRelease`, `S3File` in `apps/core/models.py`
- Authenticated: `/api/core/system/print-server-version/`, `print-server-releases/`
- Public (no auth): `/api/core/system/print-server-version-public/` — `@permission_classes([AllowAny])` so `/manage` can check without a JWT. Default `UPDATE_CHECK_URL` in [`printserver/config.py`](../../printserver/config.py); `/manage/check-update` proxies this (no browser CORS).

Upload path pattern: `print-server/ecothrift-printserver-setup-v{VERSION}.exe`. **Ship:** [`.ai/protocols/ship-print-server.md`](../protocols/ship-print-server.md) — skip-if-done build, S3, local + Heroku `PrintServerRelease`, and this-PC install. Script: [`printserver/distribute.py`](../../printserver/distribute.py) `--install-local`. Register: `manage.py publish_printserver` (idempotent). Silent install: `python printserver/installer/setup.py --install`. **Current release (prod download, 2026-12-09):** **1.11.0** (#282: `/print/tags` kind `pallet`, the pallet tag; see Pallet tags below; released 2026-12-09, installed on Bench, every other computer updates from its sidebar foot). Before it **1.10.1** (2026-11-20). Older history: **1.9.11** (2026-11-02: receipts show Mon - Sat hours, Sun closed). **1.10.0 prepared, not distributed (2026-11-20, #193):** the member block says today's ThriftBucks and their expiry, the balance, and www.ecothrift.us with a QR; the B12 fine print is gone. **1.9.12 prepared, not distributed:** `/print/tags` also draws the new price tag (`price`) and the Thrift+ Perks tag (`perks`). Before that 1.9.10 (2026-10-29: `/print/tags` draws restoration tags and the test label on the print server; tags are drawn here, never sent as pictures).

## V2 vs V3 (migration)

| | V2 (old dashboard) | V3 (this repo) |
|--|-------------------|----------------|
| Path | `%SystemDrive%\DashPrintServer` (or manual `%SystemDrive%\PrintServer`) | `%LOCALAPPDATA%\EcoThrift\PrintServer\` |
| Runtime | Python **venv** + `print_server.py` | Single **`ecothrift-printserver.exe`** |
| Auto-start | Startup folder **`Eco-Thrift Print Server.vbs`** | HKCU **Run** `EcoThriftPrintServer` |
| `/settings` | **No** (404) | **Yes** |

**Stores:** Running **Install** on `ecothrift-printserver-setup.exe` calls **`cleanup_legacy_prior()`** in [`printserver/installer/setup.py`](../../printserver/installer/setup.py): stops port **8888** + frozen exe, deletes V2 Startup VBS, removes `%SystemDrive%\DashPrintServer` / `%SystemDrive%\PrintServer` only when both `print_server.py` and `venv\` exist, then wipes old V3 dir and installs fresh. **Uninstall** from setup GUI also runs that cleanup after removing V3. If `%SystemDrive%\...` removal fails, **Run setup as Administrator**.

**IT optional:** [`printserver/installer/uninstall_legacy_prior.bat`](../../printserver/installer/uninstall_legacy_prior.bat) — best-effort CMD mirror (not uploaded separately to S3 by default).

**Not used:** Windows Services, Task Scheduler (for both stacks per reference).

## Return receipt (Dash Update #90, 2026-11-11)

A Thrift+ return prints its own receipt, one per original sale, through the **existing** `POST /print/receipt` with a payload print server **1.9.13** already draws (no print server release was needed). Dash builds it in `apps/thriftplus/services/return_receipt.py`.

- **What prints today:** the top line "RETURN R-20261104-045   Nov 11, 11:15 AM", centered (`receipt_number`, `date`, `time`; `cashier` is sent empty, because with three parts 1.9.13 centers the day and this long a number prints under it); the 3-DAY RETURN heading with "Returns through <the sale's last return day> · 80% of value as store credit" (`mark: "3-day return"` on every item, `returns_until`); one row per returned item, "Brass lamp. Reason: Does not work (buzzes)", with what came back for it and any ThriftBucks given back (`bucks`); Subtotal and Tax (the refund's two parts); one bold free line under them, "Taken by Carrie R. · From the sale of Wed Nov 4 · 28.00 ThriftBucks taken back" (sent as `tax_exempt`: the server prints that text as it is and adds no words of its own); TOTAL (the Thrift+ credit given); "Thrift+ credit added $68.48" (`payment_method` + `amount_tendered`); the THRIFT+ MEMBER block with the first name.
- **What 1.9.13 cannot do** (a later print server release; the payload already carries `kind: "return"` and a plain `return` block for it, which 1.9.13 ignores): a RETURN band across the top; the cashier on the top line; each reason on its own line under its item; "ThriftBucks taken back" as its own row; the sale's day as its own row; BACK instead of PRICE over the amounts; leaving out the Google review line.
- **Also for a print server release, not built:** a barcode of the ticket number on sale receipts, so the Return window's box can open a ticket from a scan of the receipt (the box already opens a ticket from its number).

## Receipt template (PNG vs print)

- **Data:** one `receipt_data` dict (JSON fixtures: [`printserver/fixtures/README.md`](../../printserver/fixtures/README.md), same shape as `ReceiptPrintRequest` in [`printserver/models.py`](../../printserver/models.py)).
- **Rich preview (mockup / marketing layout):** [`printserver/services/receipt_printer.py`](../../printserver/services/receipt_printer.py) **`render_receipt_to_image`** — logo from `assets/ecothrift_logo_bw.png`, themes `professional` / `cool` / `emoji`. Local PNG: [`printserver/scripts/print_receipt_local_test.py`](../../printserver/scripts/print_receipt_local_test.py).
- **Production print today (1.9.2):** [`receipt_raster.py`](../../printserver/services/receipt_raster.py) draws the whole receipt as one 576-dot picture and sends it as ESC/POS `GS v 0` bands; on any failure [`format_receipt`](../../printserver/services/receipt_printer.py) falls back to `format_receipt_tape`, the text tape below. White-on-black text lines (`GS B`) print striped, so never use them for a block. **Never solid black (1.9.6, owner 2026-10-19):** the store POS-80s stall or restart on full-width solid black (tested on the office printer; driver density made no difference), and the restart reprinted the receipt top. Headings and the Thrift+ box are double frames (`OUTLINE` 4 dots + a 1-dot inner line) with heavy type (`_heavy`, Arial Black); `test_paced_print.NoSolidBlackTests` fails on more than 4 full-width black lines in a row. **Send it paced (1.9.5):** `receipt_job_parts` gives 64-row strips with a wait each (`SEND_ROWS_PER_SECOND`, more for dark strips) and `printer_manager.send_raw_paced` writes them in one RAW job; one big write let solid black slow the printer until Windows restarted the job, reprinting the top over and over. The text tape: ESC/POS bytes → [`printer_manager.send_raw`](../../printserver/services/printer_manager.py) (MUNBYN / POS-80C). Storefront (name, tagline, address, phone, hours, thank-you, the one-line Google review note) is **hardcoded** in that module — POS `receipt_data` only supplies the sale (lines, totals, payment, optional `savings`, optional CardX fields). **`receipt_data.savings`** is `{total, lines:[{label, amount}]}`; when `lines` is non-empty it prints a YOU SAVED block under TOTAL. Legacy `you_saved` (a single number) also prints under TOTAL. **CardX (1.7.0):** `card_type`, `card_amount`, `card_surcharge`, `card_charged_total`, `card_surcharge_percent` print after payment. Credit shows base + 3% line + charged total + disclosure; debit shows `Card (Debit)` only. **1.9.1 (owner 10-16):** the receipt ends with one black block (ESC/POS `GS B` white on black): member or non-member, this trip's ThriftBucks (or what a non-member missed), SOLD AS IS unless marked, and for members the 3-day returns and B12 lines; one small Google review line sits right above it; no coupon box. Without `thrift_plus` the block is NO REFUNDS. **1.10.0 (owner 11-20, #193):** the member block is the first name, "+13.68 ThriftBucks today, expires Dec 20" (`collected`, `use_by`; or the instant line), "Your balance: 42.10 ThriftBucks" (`balances.bucks`; "Thrift+ credit: $X" only when `balances.credit` > 0; no line when `balances` is null, as on a return receipt), "See expiration details and more at" / "www.ecothrift.us", and a QR of `HTTPS://WWW.ECOTHRIFT.US` (`_block_qr`, `qr_picture`, 7 dots a module in the printed picture; the text tape prints the address only). No B12 line, and no "used" in the block. **1.9.7 (owner 10-20):** under a member's 3-DAY RETURN heading (and under the items on the text tape and plain-text receipts) one line, "Returns through Thu Oct 23 · 80% of value as store credit": the date is `receipt_data.returns_until` (ISO, sent by Dash from the cart's Thrift+ block, closed days counted), else the sale `date` + 3 days; with no date at all, "Returns within 3 days". Only a member receipt that has 3-day return lines prints it (`_returns_parts` in `receipt_printer.py`). Admin → Settings no longer shows `store_*` / `receipt_header` / `receipt_footer`. GDI `format_receipt_text` / `send_text` is the fallback path only. Policy: final sale + test-before-you-buy. Test receipts use the same layout as live sales.
- **Cash drawer (1.8.0):** `POST /print/receipt` with `open_drawer` **prepends** ESC/POS kick bytes to the receipt RAW job (same spooler job). Kick-build failure logs a warning and sets `drawer_opened: false`; the receipt stays `success: true`. `drawer_pin` in `settings.json` is `0` (pin 2), `1` (pin 5), or `both` (default — pulse pin 2 then pin 5). Selectable on `/`, Settings → Printing, and `GET`/`PUT` `/settings`. `POST /drawer/control` accepts optional `pin` for a test kick without saving. Pulse is 60/120 (2 ms units). `kick_drawer` / `build_kick_bytes` read that setting.

**Future parity** (if thermal output should match the PNG): (1) raster — `render_receipt_to_image` → crop → `send_image` with width/DPI tuned for 80mm; (2) richer plain text in `format_receipt_text`; (3) raw thermal — `format_receipt` + `send_raw`. Tracked initiative (pending): [`.ai/initiatives/_archived/print_server_receipt_format.md`](../initiatives/_archived/print_server_receipt_format.md).

## Design intent

Labels (GDI + Pillow), receipts (GDI text), cash drawer (ESC/POS). Built-in UI: `/` printers, `/manage` updates + uninstall trigger (server self-remove).

**Labels (shipped in source, v1.2.x):** “Concept C” side stripe — raster in [`printserver/services/label_printer.py`](../../printserver/services/label_printer.py); 203 DPI presets `3x2` / `1.5x1`. Price band: smaller `$` top-left; larger dollar digits and cents; dollar digits left-aligned with extra inset from the stripe edge when whole dollars > 0 (see `_draw_price_block`). **Sub-dollar** prices (e.g. `$0.75`): **`$` + cents only** — no large middle `0`. Fit loop tries scales **1.0 → 0.5** step **0.01** (integer font sizes may repeat across steps). Optional `price_fit_stats` on `generate_label` fills `first_fit_scale` and `used_fallback` for tooling. **Fringe harness:** [`printserver/scripts/label_price_fringe_grid.py`](../../printserver/scripts/label_price_fringe_grid.py) writes PNGs + a console summary under `printserver/output_label_fringe_review/` (gitignored). **GDI:** `printer_manager.send_image` fits the bitmap to `HORZRES`×`VERTRES`, centers horizontally, top-aligns vertically (thermal drivers). Quick local print: [`printserver/dev_print_e2e_3_labels.bat`](../../printserver/dev_print_e2e_3_labels.bat).

**Retail line (2026-10-21, needs a print-server release):** `LabelPrintRequest.retail_text` ("Retail $49.99") prints one line right above the logo band; title and brand stop above it. Dash sends it only when the retail passed its check (`tags.retail_on_tag`). An older print server ignores the field, so tags simply show no retail until stores update.

**Restoration tag (2026-10-28, no print-server release):** items a check-in sends to Restoration print a tag Dash draws
in the browser (`pages/restoration/tag/restorationTag.ts`). See [`restoration.md`](restoration.md).

## Label size (2026-10-28, no print-server release)

Owner: "our standard tag size as of now is 1.5 x 1 ... we often need to change tag sizes ... SUPER easy to adjust."

- **The Printing screen** (Bill, Dash Updates #9, 2026-11-03): one screen, `components/printing/PrintingSurface.tsx`, opened
  from the sidebar foot (**Print server · v1.9.12 · Online**, under the Dash version, on every page;
  `PrintServerButton.tsx`) and shown on Settings → Printing. Top to bottom: print server status with Update / Download;
  **This computer**: receipt printer, label printer, label size in one row, each with its test prints under it; **Tags**:
  big samples of the price tag (**Old | Thrift+**) and what an item going to Restoration gets (**Restoration | Price
  tag**). **Every choice is this computer's** (`frontend/src/printing/printPrefs.ts`, `localStorage.print_prefs`); the
  defaults are in code: 1.5 x 1, Thrift+, Restoration (Bill changes a default by telling the coder). Sizes are the presets
  (1.5x1, 2.25x1.25, 3x2) at 203 dpi; no custom size, no dpi pick. The store AppSettings `printing.label_size`,
  `price_tag_in_dash` and `price_tag_design` are no longer read by Dash. No drawer pin control.
- **Tags are drawn by the print server** (owner 2026-10-29: "Always update print server, do not do that shortcut of making an
  image to print"; browser-drawn pictures printed shrunk and cut off on the thermal driver). Dash sends data and the label
  size (w, h, dpi) to `POST /print/tags` (`kind` restoration / test since 1.9.10; `price` / `perks` since 1.9.11), and
  `printserver/services/tag_designs.py` draws one PIL picture per tag at exactly W x H x dpi, snapped to black and white,
  printed through `send_image` fitted to the label. `/print/image-copies` is for Label Studio only. A print server older
  than the tag's release answers 404 or `Unknown tag kind`; Dash says to update it (price tags fall back to `/print/labels`).
  Price tags always go this way: **Old** is kind `price` (`draw_price_tag`, a port of `printing/tags/priceTag.ts`, the
  side-stripe tag the store always printed), **Thrift+** is kind `perks`; a print server older than 1.9.12 falls back to
  `/print/labels` (its own drawing).
- **Kit:** `printing/tagCanvas.ts` (ops, fit/wrap, whole-dot QR, logo, render), `printing/printTags.ts` (`printTags`,
  `printPriceTags`, `printTestLabel`, `reprintLastTag`; `TAG_DESIGNS` registry). **A new tag design is one file** in
  `printing/tags/` exporting a `TagDesign` (its `layout(data, box, measure)` places ops in proportion to `box`), plus one
  line in `TAG_DESIGNS`.
- **Thrift+ Perks price tag** (owner 2026-10-28; the default since Dash Updates #9): **Thrift+
  Perks** (`printing/tags/perksTag.ts`, design G3 / G4, made for 2.25 x 1.25, laid out in proportion so 1.5 x 1 and 3 x 2 work):
  retail struck, OUR PRICE, price, title (2 lines), SKU on the left; THRIFT+ PERKS header, QR, two promise lines on the right;
  the full-width strip 3-DAY RETURNS WITH THRIFT+ or AS IS · NO RETURNS (rulebook A1). Short on room, the promise lines shrink,
  then go; never the QR (whole 3-dot modules), price or strip. Before drawing, `POST /api/core/printing/tag-marks/`
  (`{"items": [{"sku", "price"}]}`) says which items are AS IS (the scanner's rule, `thriftplus/services/scanner.py`
  `tag_marks`, at the printed price); when Dash can't answer, the tag prints AS IS.
- **The QR is a link** on the Perks tag: `HTTPS://ECOTHRIFT.US/I/<SKU>` (capitals: a smaller QR). `/i/<code>` (any case):
  7 characters is the interview short link, anything else goes to `/scan?tag=<SKU>`. Every scan box strips it to the SKU:
  `frontend/src/utils/scanCode.ts` `skuFromScan` and `apps/inventory/services/scan_code.py` `sku_from_scan` (register, Quick
  reprice, Returns, Count, PR Fix-it, Bad tag, Restoration queue and bench, Processing, Add item, Inventory search, Sold
  online, deliveries, the Thrift+ / Staff / Social scanners and the item lookups). Classic tags keep the plain SKU.
- **Test prints:** Test label (a frame on the edge, a 1/4 in ruler, the size text), Price tag and Restoration tag (samples
  in this computer's style), **Reprint last** (`localStorage.last_label_printed`), Member / Non-member receipt.

## Bin labels (Dash Update #322, print server 1.14.0, 2026-12-17)

- **What:** kind `bin` on `/print/tags` (`draw_bin_tag`), the pink weekly bin label, made for 2.25 x 1.25 and 1.5 x 1 (one
  pink printer at Retail, Bill 12-17). Title on one line, cut at a whole word; the QR (`BN-<SKU>`, 5 dots a module at
  2.25 x 1.25, 4 at 1.5 x 1) as wide as its column, with Retail and WEEKLY at that width; Non / Mbr over Fri to Thu, a thin
  line where the weekend price ends, FREE white on black. No % off on it (Bill 12-17: "too messy"). 1.13.0 drew the first
  version (label F).
- **Data:** Dash works out every price (`bins.tag_data`): `title`, `retail`, `band`, `days` [[day, non, mbr] x 7], `qr`, `sku`.
- **Where:** THE BINS in Retail and Processing (`pages/processing/bins/BinsPage.tsx`), through `printing/binTag.ts`. The
  printer is the one with the pink label (next section). A computer with no printer cards uses this browser's choice
  (`print_prefs`: `binPrinter`, `binSize`, Printing > THE BINS); a blank printer is the label printer.

## Workspaces and printer cards (Dash Update #322, print server 1.15.0, 2026-12-17)

Bill 12-17: nobody picks a printer; say which label is loaded where, and changing a roll is two taps.

- **Kept:** `settings.json` key `workspace`: `{area, number, printers: [{name, brand, number, size, color, send_size}]}`
  (`services/workspace.py`). `GET` / `PUT /workspace` answers each label printer's Windows paper size too;
  `GET /workspace/cards` is the cards alone, asked before each print. `PUT /settings` never touches it. Saving also sets
  `label_printer` (the green card) and `receipt_printer` (the first receipt card), so phone printing follows.
- **Routing:** `frontend/src/printing/workspace.ts` `cardFor`: the exact label, then the same color. Bins = pink, price /
  restoration / specials = green, pallets = 3 x 2. No card for a tag: as before, except bins ("Load 2.25 x 1.25 Pink").
- **Windows size:** `label_paper` reads the driver's page and answers ok / turned / wrong / unknown. The how-to gives
  millimeters. The Rollo steps come from its support pages; the Nelko steps are generic. Check both on a real printer.
- **`send_size`** on `/print/tags`: the label size goes in the job's DEVMODE and is read back; a driver that ignores it
  prints at Windows' setting. Checked on drivers only (POS-80C takes it; Print to PDF and the PRO-100 do not).
- **Test without printers:** a stand-in server with pretend printers is in the main checkout's
  `workspace/p322/fake_print_server.py` (port 8899, each print is a PNG).

## White Elephant tags (Dash Update #285, print server 1.12.0, prepared 2026-12-11, not distributed)

Owner 2026-12-11: generic 1.5 x 1 tags with a QR, "Type and Cost", festive, a little Eco-Thrift, nothing about the item;
he picked design BC2 (mockups: `workspace/p285/mockups/`).

- **Where:** Processing > Specials (`pages/processing/specials/SpecialsPage.tsx`). Print tags sends one `white_elephant`
  job per copy at the computer's label size; Convert prints one for the wrapped item.
- **Data:** `{band, type, price, qr, cheeky}` from `apps/pos/services/white_elephant.py` `tag_data`. The QR is
  `HTTPS://ECOTHRIFT.US/I/WE-K10` (generic) or `.../I/WE-<SKU>` (converted); every scan box strips it to the code.
- **Drawing:** `tag_designs.draw_white_elephant_tag`: snowflake frame, ribbon and bow, words left, QR right (whole 4-dot
  modules at 1.5 x 1, two modules of white before the frame). `cheeky`: NAUGHTY in the frame, devil horns on the bow.

## Pallet tags (Dash Update #282, print server 1.11.0)

Owner 2026-12-09: "Our tags to be on pallets too ... printed on 3x2 ... Order number: pallet # or simply pallet 1...2".

- **Where:** Receiving on a computer, top bar **Pallet tags** (`components/inventory/receiving/ReceivingPalletTagsButton.tsx`):
  a fixed-shape window with Pallets (count, default the order's expected / received / ledger count), Printer (this
  computer's pick, `localStorage.pallet_tag_printer`; blank = its label printer) and one row per tag to tick.
- **What Dash sends:** `frontend/src/printing/palletTags.ts` `palletTagList` gives one tag per pallet 1..N:
  `{order_number, pallet, qr, vendor, count}`. Always 3 x 2 at 203 dpi, whatever the computer's price tag size.
  What a tag is (QR in brackets):
  - a pallet with a code on the truck list: its short label (the label). A manifest id, or a shipper label scanned at
    unloading;
  - a truck whose manifest names no pallets: PALLET n, "n of N" (`#n`). Receiving numbers pallets in unload order,
    so the tags go on in that order: PALLET 1 on the first pallet off the truck;
  - a truck whose manifest names pallets, a slot with no code (a pallet beyond the manifest's): EXTRA k (`EXTRA-k`),
    never a number, because unload order decides which slot it lands on. k skips EXTRA codes already recorded.
- **Drawing:** `tag_designs.draw_pallet_tag`. An older print server answers `Unknown tag kind: pallet`; Dash says to
  update to 1.11.0. `test_qr_reads_back` needs `zxingcpp` and says skipped without it; the phone's own decoder
  (zxing-wasm) read every sample, EXTRA included (2026-12-09).
- **The phone:** Next pallet's scan (QR / Code 128 only): a manifest id picks that pallet (`codeForScan`); `#n`
  (`isNumberedPalletTag`) means no label, so it adds the next pallet without a code; `EXTRA-k` is recorded as the
  pallet's code, so Processing's pallet box (`find_pallet`) finds the pallet it is on.

## Custom labels (Label Studio, v1.4.1)

[`printserver/routers/custom.py`](../../printserver/routers/custom.py) — **`POST /print/image-copies`** prints a base64 pre-rendered raster × N (dashboard renders templates at 203 DPI in the browser, `renderTemplate.ts`); **`POST /print/pdf-copies`** rasterizes a base64 PDF per page with **PyMuPDF** (grayscale, 203 DPI) and prints × N. Both use `resolve_printer(role="label")` + GDI `send_image`; copies capped at 100. v1.4.1 adds decoded 5 MiB image / 20 MiB PDF limits, a 10-page PDF cap, safe raster bounds, and `fit_to_printable=False` for pre-sized template images so designer dimensions remain physical dimensions. PDF fitting is unchanged pending physical driver smoke. Label Studio shipped in **1.4.1** (distributed 2026-07-09). **Current print-server release:** **1.8.0**. Dashboard: `/admin/label-studio` + `apps.labels` (`/api/labels/`, including AI Create propose/generate). Initiative: [`custom_label_studio.md`](../initiatives/_archived/custom_label_studio.md) (completed **v2.48.0**–**v2.48.2**).

### Label Studio smoke (1.4.1)

1. Settings → install/update print server **1.4.1**.
2. Confirm health on `127.0.0.1:8888`.
3. Label Studio: PDF label → print × 2.
4. Fixed template → print × 2 and measure designer dimensions.
5. Increment template → print × 3 and verify sequence.
6. AI Create background/structure → approve, save, and print once.

## Initiatives (labels + receipts)

**Custom labels (completed):** [`.ai/initiatives/_archived/custom_label_studio.md`](../initiatives/_archived/custom_label_studio.md). **Receipts (pending):** [`.ai/initiatives/_archived/print_server_receipt_format.md`](../initiatives/_archived/print_server_receipt_format.md). **Labels — Concept C (closed):** [`.ai/initiatives/_archived/print_server_label_design.md`](../initiatives/_archived/print_server_label_design.md). **Labels — price layout & fringe (closed):** [`.ai/initiatives/_archived/print_server_label_price_layout.md`](../initiatives/_archived/print_server_label_price_layout.md). **Migration/install (closed):** [`print_server_v3_testing_and_migration.md`](../initiatives/_archived/print_server_v3_testing_and_migration.md).

## Current integration

- Admin **Settings**: download current release, printer dropdowns, tests, link to `127.0.0.1:8888/manage`
- **ProcessingPage**: `useLocalPrintStatus`, label print, offline degradation
- POS pages also use `localPrintService` for receipts

## V2 reference snapshot

A **`PrintServer (V2)`** folder previously lived under **`.ai/reference/`** (installer notes, **`LEGACY_UNINSTALL.md`**). That tree was **removed** from the repo; use git history if you need the exact text. V3 Windows installer still strips legacy V2 artifacts before install — see **`printserver/installer/`** and comments in **`printserver/installer/setup.py`**.
