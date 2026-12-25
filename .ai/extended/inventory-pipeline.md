<!-- Last updated: 2026-12-10 (Receiving: delete any photo, bill of lading pages, #281) -->

# Inventory Pipeline — Extended Context

This document describes the full inventory pipeline, models, and flows for the Eco-Thrift Dashboard.

---

## Design Decision: ManifestRow spine + physical check-in

**Current direction (2026-06-06):** standardize creates permanent `ManifestRow` rows as the stable audit spine; preprocessing stores cleaned (`ai_*`) and approved (`final_*`) overlays; finalize creates fast `ProcessingRow` bookmarks; real `Product` / `Item` rows are created only when staff physically check in units.

`BatchGroup` remains legacy/optional and is not the long-term bulk identity; bulk grouping should come from `manifest_row_id`, `product_id`, or both.

This preserves:
- vendor-readable manifest evidence for disputes,
- future template/data-science access to standardized vendor rows,
- fast processor search against `ProcessingRow`,
- POS scanning only after a real physical `Item` exists.

---

## Pipeline Overview

```
Vendor → PurchaseOrder → CSV upload (S3) → Standardize (expression formulas + preview) → Preprocessing staging rows → offline cleanup CSV round-trip (download → edit → apply-cleanup-csv) → Final Review (staging) → finalize-preprocessing → Processing → Check-in + print tags
```

1. **Vendor** — Source of purchased inventory (liquidation, retail, direct, other).
2. **PurchaseOrder** — Order placed with a vendor; tracks status from ordered through completion.
3. **CSV manifest upload** — Staff uploads a vendor CSV via `POST /inventory/orders/{id}/upload-manifest/`. File is saved to S3, preview persisted in `manifest_preview` JSON field. (Done in the Order window, owner only, or on the Preprocessing page.)
4. **Standardize** (Step 1 of PreprocessingPage) — Uses persisted **`manifest_preview`** on the PO for headers/sample rows until **`POST .../process-manifest/`** commits (pulls full CSV from S3). Expression formulas map vendor columns to standard fields (preview-standardize / Formula Preview). Commit now creates/updates permanent **`ManifestRow`** rows (stable order + raw line spine, close-to-original standardized wording) and links **`PreprocessingRow.manifest_row_id`** overlays. Compatibility `standard_*` fields remain for now, but the long-term source for standardized data is `ManifestRow`.
5. **Clean** (Step 2 of PreprocessingPage) — **Primary (v2.28.0): in-app Run AI Cleanup** (`WebAiCleanupPanel` — browser pool of **`POST …/ai-cleanup-batch/`** calls, batch 10 / concurrency 4, resume via **`ai-cleanup-status`** `uncleaned_row_ids`, completion via **`ai-cleanup-complete`**). **Fallback: offline CSV** under the **Advanced** disclosure (`RowProcessingPanel` — **`GET …/download-cleanup-csv/`** exports **`row_id`** as stable **`ManifestRow.id`**; toolbar **Run Cleanup** applies in **50-row `partial: true` chunks** of **`POST …/apply-cleanup-csv/`**, then `ai-cleanup-complete`). Both paths merge into **`PreprocessingRow.ai_*`** / **`ai_title`** (optional **`ai_status`**) via the shared `services/ai_cleanup.py` helper and auto-generate **product match candidates** (`services/product_matching.py`) at completion. Local Grok harness: **`workspace/ai-cleanup-grok/`** (frozen; `.cleaned.csv` interchange). **Legacy `POST …/ai-cleanup-rows/`: 410 Gone on staging orders** — see § AI Row Cleanup below and archived initiative [`preprocessing_ai_cleanup_review`](../initiatives/_archived/preprocessing_ai_cleanup_review.md).
6. **Final Decisions** (Step 3 of PreprocessingPage; stepper label **Final Decisions**) — Staging-only review: **`GET/PATCH .../preprocessing-review/`** over **`PreprocessingRow`**, with standardized fallbacks from linked `ManifestRow`. Staff edits **`ai_*`** / **`final_*`** fields and pricing; substantive listing or price **`PATCH`** clears **`ai_status`** server-side. Review serializers expose **`match_candidates`**, **`final_matched_product`**, **`match_source`**, hydrated **`matched_product_detail`**, and peer **`same_product_row_numbers`**; match decisions **`PATCH`** immediately (sets `match_source='staff'`; match-only patches do **not** clear `ai_status`). **`POST …/regenerate-match-candidates/`** re-runs the P1 matcher (staff decisions preserved). Bulk pricing: **Scale AI prices** (Adjust % or Target total $, anchored to `proposed_price`) or **% of retail**; rows without a base are skipped. **`POST .../finalize-preprocessing/`** validates price + title/description, then creates/replaces **`ProcessingRow`** bookmarks linked to `manifest_row_id` **and copies the decided match to `ProcessingRow.matched_product`**; workspace row detail reads ProcessingRow match first. Re-standardize (`bulk_clear_preprocess_ai_and_final_layers`) resets match fields along with `ai_*`/`final_*`.
7. **Eco-Thrift Receiving** — `GET /api/inventory/orders/for-receiving/` uses the **same status set + milestone sort** as the Processing floor picker (`paid,shipped,delivered,processing,complete`; delivered→shipped→paid→ordered, nulls first). Staff open **`/inventory/receiving/:id`** from sidebar **Receiving** or the orders **Receive** control. **v2.24.1:** Receiving is operationally independent for now; staff do **not** need to complete Receiving before Processing. **Photo contract:** each upload stores a **2048px** high-res JPEG (`ReceivingAttachment.s3_file`) plus a **480px** thumbnail (`thumbnail_file`, target ≤100 KB). UI loads thumbnails by default; click opens full-res in shared **`ImageViewerDialog`** (fit zoom/pan, download, crop/rotate). Edits save via **`POST …/receiving/photos/{id}/replace/`** (same attachment; new high-res + thumb). Authenticated **`GET …/receiving/photos/{id}/download/`** for CORS-safe canvas/download. **Complete** requires BOL + truck + `front/right/back/left` for every declared pallet, or one non-blank per-slot reason in `photo_overrides[]` (`ReceivingPhotoOverride`, audited). Hard gates (pallet count, condition) cannot be overridden. Production thumbnail backfill: `python manage.py backfill_receiving_photo_thumbnails` (`--dry-run`, `--limit`, `--after-id`, `--order-id`, `--database`, `--no-input`).
8. **Processing handoff** — `ProcessingRow` is the fast processor/search surface immediately after finalize. `GET .../processing-workspace/` searches `ProcessingRow.search_string` (raw row bookmark tokens **plus** matched-product augment — both names stay searchable per design §3); list and detail payloads **coalesce identity display** (product wins title/brand/category/UPC when `ProcessingRow.matched_product` is set); row detail exposes read-only **`manifestEvidence`** when matched. **v2.32.0:** staff can add **unmanifested lines** (`row_kind='added'`, `POST …/processing-add-item/`) that stay out of manifest audit rollups; delete empty added rows via `POST …/processing-delete-added-row/`; **move one to another order** (Dash Update #240, 2026-11-30; `services/move_added_line.py`, `GET`/`POST /api/inventory/orders/<po>/processing-rows/<row>/move/`, window `MoveAddedLineDialog.tsx`): the line takes the other order's next line number (sub rows along) with its check-ins, their Restoration jobs, its items and the items made from them that have no check-in (a sold tag's twin, resale copies); cost = the other order's `compute_item_cost` on each item's retail; pallets come off (they belong to the truck it left) and bad-tag traces follow; SKU, tag, price, status and location never change. Targets are open orders with a queue (prep finished; not finalized, complete or cancelled, so never a `MISFIT-*` order). Record: `ProcessingRow.transforms` entry `op: move_order` (who, when, from and to) and an `ItemHistory` note per item; moving back is the undo. `_next_processing_row_number` holds the order, so two people adding or moving at once get their own numbers; queue supports multi-chip OR **`segments`** filters including **`unmanifested`**; UI persists search + open row in sessionStorage and shows client-only **Recent** row chips + scan search history. The old **Create Processing Data** / chunked build path remains only as a legacy compatibility path for bookmark-only orders.
9. **Arrival check-in** — `POST .../processing-row-check-in/` creates/matches a **`Product`** and creates real **`Item`** rows linked to `purchase_order_id` and `manifest_row_id`, then labels are printed. Added rows use `manifest_row_id=null` and `ItemCheckIn.ORIGIN_PRODUCT_AD_HOC`. Check-in **does not write `ManifestRow.matched_product`** (P3 Rule 3); match resolution is prior batch → **`ProcessingRow.matched_product`**. Prefill ladder: batch defaults → decided product (`keep`) → row bookmark (`new`); **set/part product links** scale default item price/retail by `manifestUnits / checkIns`. **P4 split:** when a row has ≥2 distinct checked-in products, implicit quick check-in is rejected (HTTP 400); staff pick product in Detailed check-in; **`POST …/processing-check-in-batch/{id}/remap-product/`** can re-point a batch's Items to another Product; denorm **`distinct_product_count`** + primary **`matched_product`** (most units) refresh on check-in/remap. **P5 collapse:** list exposes **`sameProductRowNumbers`** peer hints; queue **Group by product** + multi-select **Check in together** via **`POST …/processing-check-in-together/`** (shared defaults, per-row qty, separate Items/`manifest_row_id` per line; rejects mixed P4 rows). **P6 hint alignment:** when selected rows have different hints, bulk **Assign shared product** → **`POST …/processing-assign-shared-product/`** sets **`ProcessingRow.matched_product_id` only** (no manifest/Item writes); then **Check in together** applies. **`refresh_processing_rows_denorm`** and row detail read ProcessingRow-owned match only (no manifest match FK fallback). Over/under quantity is allowed; expected quantity comes from Manifest/Processing rows and actual count comes from Items.

### Receiving on phones and tablets (Dash Update #281, 2026-12-09)

- **Which layout:** `useReceivingTouchLayout` — touch layout when `(hover: none) and (pointer: coarse)`, or the window
  is under 768 px and has no `(pointer: fine)`. Width alone never decides: landscape phones (768+ px) and
  "Desktop site" mode (about 980 px, still a coarse pointer) keep the touch layout, and a computer with a mouse keeps
  the desktop workspace at any width (Bill 11-24). Tablets get the touch layout.
- **`/inventory/receiving` on touch** = the order list (`ReceivingOrderList.tsx`, rules in `receivingListRules.ts`).
  To receive: in progress (draft changed in the last 14 days) by last change, then paid / shipped / delivered in the
  last 14 days by the due date nearest today. Received: newest first. Older: every other row of the same page
  (100 orders), latest date first, chip = order status (never In progress), so no order is out of reach on a phone.
  Rows are one height (106 px at normal text size; bigger phone text grows them all, nothing is cut off), loading placeholders too. A computer still jumps to the first order.
- **Order screen on touch:** the top bar's **Receiving** button goes back to the list; the wizard header is one row
  (order, a fixed note line, In progress / Received chip).
- `GET /inventory/orders/for-receiving/` rows carry `received_pallet_count` and `receiving_updated_at`.
- Opening an order still creates its draft (`get_or_create_receiving`), so an opened order shows In progress.
- **Pallets step on touch (phase 2):** one data model with the computer. **Expected** = `PurchaseOrder.pallet_count`
  (receiving PATCH `expected_pallet_count`, detail field of the same name); it adds no pallets. Pallets received =
  `Receiving.received_pallet_count` (what completing checks, as before). **Next pallet** adds received pallet N+1:
  when the manifest names its pallets a sheet offers Scan label (camera, `useQrCamera`: QR + Code 128) or the
  not-yet-arrived manifest ids, else No label; without manifest ids it is simply the next number. A pick or scan calls
  `pallets/record` `{number: N+1, code}` (swaps codes as on the computer); No label records nothing; no manifest ids
  records the arrival without a code. Cards newest first; the last one has **Remove** while it has no photos. The
  label box on a phone shows a label only once recorded (`arrivedOnly`), never the slot's seeded manifest id.
  Receivings started before keep their pallets (WLMRT-ORC-KLRT: 21 of 21).
  The scan takes only QR and Code 128 (`isPalletLabelFormat`): the camera hook also reads UPC/EAN, and a pallet's
  boxes are covered in them. An emptied Expected box writes nothing. Remove also calls `pallets/take-back {number}`
  (`truck_pallets.take_back_arrival`): the slot is no longer arrived, a manifest id stays on it and is offered again,
  a label we did not know is cleared; refused once Processing started the pallet or it has units.
- **Pallet tags (#282, print server 1.11.0):** the computer's top bar has **Pallet tags**: 3 x 2 tags, one per pallet,
  order number + the manifest pallet id (QR = that id). A truck whose manifest names no pallets gets PALLET n / "n of
  N" (QR `#n`), stuck on in unload order; at Next pallet `#n` counts as No label. On a truck whose manifest names
  pallets, a pallet beyond them gets **EXTRA k** (QR `EXTRA-k`), never a number: Receiving numbers pallets in unload
  order, so a printed PALLET 7 could end on slot 3 while slot 7 holds a manifest id. Scanned at Next pallet, EXTRA-k
  is recorded as that pallet's code, and Processing's scan finds it there. Details:
  [`print-server.md`](print-server.md) § Pallet tags.
- **Pallet photos, many at once (Bill 2026-12-09, phone and computer):** any pallet side takes a pick of several photos
  (From files or Photo drawer). They go on oldest first (`photoTakenAt.ts`: the JPEG's EXIF camera time, else the
  file time; a drawer photo's file time is when it was dropped): up to 4 on the clicked pallet's empty sides (clicked
  side first when empty), then 4 to a pallet on the next pallet numbers with no photo yet, then new pallets ("Yes, add
  pallets"). A number that has a photo is skipped even above the count (a count lowered on the computer keeps its
  photos), so new photos never sit behind old ones; such a pallet comes back into the count. Stops at pallet 99. New
  pallets are added like Next pallet's No label: recorded on the truck list only when the manifest names no pallets.
  `palletPick.ts` `planPalletPhotos`; page handler `onPalletPick`. Quick Fill (computer) is unchanged.
- **Replace (12-09, Bill 12-10: "all photos need to be replacable in such the old is deleted"):** every receiving
  photo can be replaced and the old one is deleted. An upload with `replace=1` swaps the file of the photo shown in
  that slot (`slot_photo_to_replace`: a pallet side's or the truck's newest; a bill of lading's page `page`, default
  1) and keeps its row. `replace_receiving_photo` (also the viewer's Replace) then deletes the slot's older hidden
  copies an earlier Replace left (`drop_older_copies`; not for a bill of lading, whose other rows are pages).
  - Pallet side: one photo on a filled side replaces it; a pick of several never replaces. The card and viewer show
    the newest (`palletSidePhoto`).
  - Truck: a photo picked when it has one replaces it (computer Replace, phone Replace).
- **Bill of lading pages (Bill 12-10: "add a page should be availible for bill of lading for sure"):** the pages are
  the `bol` attachments in id order (`bolPages`).
  - Computer box: shows page 1 with "N pages", **Replace** (page 1) and **+ Page** (several at once, oldest first).
    The viewer pages through every page ("Bill of lading · page 2 of 3"), and its Replace swaps the open page;
    its **Delete page** (asks first) deletes the open page.
  - Phone: one **Page n** button per page (tap = replace that page) with a bin beside it (asks first, deletes that
    page), and **Add page**. An empty box takes several photos as pages.
  - A deleted page is gone for good (`DELETE receiving/photos/<id>/`); the pages after it move up.
- **Delete a truck or pallet photo (Bill 12-10):** the computer viewer's **Delete photo** (truck or pallet side open)
  and, on the phone, a bin beside the truck's Replace and beside each pallet side (its place is kept while the side
  is empty). Both ask first. The server delete also removes the slot's hidden older copies (`drop_older_copies`), so
  no old photo shows up in its place. A pallet with no photos left can then be taken off with the phone's Remove.
- A pallet pick past pallet 99 says how many photos were left out.
- **Remove asks first:** the phone calls `pallets/take-back` before lowering the count; a refusal (Processing started
  the pallet, units checked in) keeps the pallet and shows why; no answer at all (no signal, or none within 5 s: `TAKE_BACK_TIMEOUT_MS`) still
  removes it.
- **A lower count leaves no blank truck slot (Bill 12-10):** any receiving save that sets the count
  (`patch_receiving_draft`) calls `drop_slots_above_count`. It deletes the truck list's top slots above
  max(expected, received, manifest ids), top down, and stops at the first one that must stay: a manifest pallet,
  Processing started it, or units checked in. A typed label on a dropped slot goes with it.

### Truck pallets (E1, 2026-10-21)

Each truck's pallets are `TruckPallet` rows (number 1..N, `code`, arrived / started / done stamps), seeded by
`services/truck_pallets.ensure_truck_pallets`: one per manifest pallet id (`ManifestRow.tracking.pallet_id`, in
manifest order), then blanks up to the larger of `PurchaseOrder.pallet_count` and the receiving pallet count.
  A pallet id equal to the line's lot id does not count: Costco repeats the lot number in its Pallet ID column
  (`pallet_code_of`, 12-25), so its trucks get blank pallets, named from the labels at arrival.

- **Arrival:** each Receiving pallet card has **Label no.** (scan or type; manifest ids are offered). Enter marks the
  pallet arrived. A label that is another slot's manifest id swaps the two codes (refused once either has items).
  `POST /inventory/orders/{id}/pallets/record/` `{number, code}`.
- **Processing:** the workspace header has **Pallet** (the pallet being processed) and **Missing** blocks; both open
  the Pallets dialog (scan a label → Start, Finish, Reopen, Rows = filter the queue to that pallet's lines).
  `POST …/pallets/start|finish|reopen/` `{pallet_id | code}`.
- **Every check-in carries a pallet** (`ItemCheckIn.pallet`, `Item.pallet`): the one sent, else the user's open
  pallet, else the truck's open pallet, else the manifest line's pallet. Units added to a check-in and salvaged part
  SKUs copy it.
- **Ledger** `GET …/pallets/` (`pallet_ledger`): per pallet and per truck, manifest units and $ (quantity x unit
  retail) vs received. Received per manifest line = share of its processing-row units checked in (not intake,
  processing or lost), capped at 100%, so break-apart and set rows compare like with like; extras are `over_units`,
  never netted against another line. A pallet's missing counts its manifest lines wherever the units turned up
  (`from_other_pallets_units` shows the strays). Broken = scrapped, disputed broken or salvage condition.
- **Running missing %** is over finished pallets only (by $, else units). With no pallet ids on the manifest it is
  unknown until the truck is done; never estimated.
- Data quality: helps PO-05 (pallet start/done stamps) and SHR-02 / DSP-01 (missing measured per truck). Fill-ins:
  a line with no unit retail counts in units only (`lines_without_retail`); units checked in before E1 have no
  pallet (`units_without_pallet`). Set/part product links count items, not manifest units.

### Truck finalize (E2, 2026-10-21)

`/inventory/orders/:id/truck` (Order window **Finish truck**, the Pallets dialog). `services/truck_finalize.py`; `GET /inventory/orders/{id}/truck-finalize/[?lines=all]`.

- Per manifest line and in total, units and $ at the manifest price: **manifest**, **unfulfilled** (hand-entered
  `ManifestAdjustment`: line, units, before/after arrival, refund if known, note), **expected** (manifest less
  unfulfilled), **received**, **missing** (expected not received), **broken**, **over**; **added** = items with no
  manifest line (their own retail). Lines with a problem show by default; **All lines** shows every line.
- **What we can expect back** = the dispute value (`services/dispute_value.py`, D36): price paid x (disputed % - 5%),
  on the kept lines of the truck's newest B-Stock dispute, or on everything missing and damaged when there is none.
  MSRP is the seller's own (D40). Settings → Inventory → Truck disputes: `truck_refund_deductible` (0.05),
  `truck_dispute_damaged_pct` (0.85), `truck_dispute_retail_cut_pct` (0.30, D41).
- **Mark finalized** (`POST …/truck-finalize/finalize/`) stamps `truck_finalized_at/by`, sets
  `closeout_status='finalized'` and freezes the totals and refund in `truck_finalize_snapshot`; adjustments are locked
  until a manager reopens it (`…/reopen/`). Warnings (units still pending, pallets not done, no sale price) never
  block. Adjustments: `POST …/truck-finalize/adjustments/` `{row_number | manifest_row_id, units, timing,
  refund_amount?, note?}`, `DELETE …/adjustments/{id}/`.
- **B-Stock dispute (E2b)** on the same page: see below.

### B-Stock disputes (E2b, 2026-10-21)

B-Stock wants the buyer to mark every issue on its on-screen manifest (item, condition, units, MSRP per unit, total
MSRP, UPC) and attach 1-4 photos per pallet, a truck photo and the BOL; it often sends a new manifest to fill in
again (owner walkthrough: `.ai/reference/bstock-disputes/`). Dash builds that once and links it.

- **Start dispute** on the truck page creates a `BStockDispute` with an unguessable token. Its page
  `/dispute/<token>/` needs no sign-in (`views_public_dispute.py`, template `inventory/bstock_dispute.html`,
  `noindex`, `no-store`), in this order: the order line, Summary (price paid, manifest retail, disputed units, retail
  and %, the value with its sum, **Download packet**), **Manifest**, **Photos** (BOL, truck, each pallet, then each damaged
  line's own). The manifest is the one table: every line of the seller's file with Disputed, Disputed %, Disputed value
  and Dispute type in front, by the map `row_disputes.REASONS` (D43: "Did not receive", "Damaged"), search, filters
  (disputed, dispute type, pallet, category) and sort; only the rows in sight are drawn. `bstock_disputes.manifest_view`.
  Downloads: the packet (streamed zip: Excel, BOL.jpg, Truck.jpg, `Pallet photos/`, `Damaged item photos/`, full size), the Excel alone (Summary, Manifest), and `items.csv`.
  Nothing there says how the dispute was put together (D38, tested).
- **The editor** (`/inventory/orders/:id/dispute/:disputeId`, from the Truck page; `BStockDisputePage.tsx`; Dash Update
  #238): the same summary, table and photos, plus **Remove from dispute** / **Put back** and **What happened** (our own words; opens the Processing dispute window)
  per line on a draft, **B-Stock
  view** (their very page full screen, with an X) and the filing part (link, note, status, refund). A removed line turns
  grey and stays in its place. Kept in `BStockDispute.removed_lines` (line + issue); Processing is not touched; filing
  freezes the dispute. The value is `dispute_value` (D36). A row dispute made in Processing shows on a draft by itself.
- Staff copy the link and a suggested note into B-Stock's "Additional information". **Status** draft → filed →
  refunded / partly refunded / denied / closed unresolved; filing freezes the lines and totals in `snapshot`; back to
  draft makes them live again (a new manifest from B-Stock). B-Stock's dispute ID and the refund received are kept.
- Every open and download is logged (`BStockDisputeEvent`: kind, a 16-character hash of IP + browser, the browser
  name); our own previews carry `?from=dash` and do not count. The panel says how often B-Stock opened it and what.
- APIs: `GET/POST /inventory/orders/{id}/bstock-disputes/`, `PATCH …/bstock-disputes/{dispute_id}/`,
  `POST …/bstock-disputes/{dispute_id}/lines/` `{manifest_row_id, issue: all | missing | listed | broken | disputed,
  removed}`; `GET …/bstock-disputes/{dispute_id}/` = the whole page (table and photos).

### Processing header numbers and the Truck Plan (Dash Update #81, 2026-11-10)

The top of Processing shows one set of numbers, worked out in `services/truck_plan.py` and served by
`GET /inventory/orders/{id}/truck-summary/` (decisions: `extended/processing-enhancements-decisions.md` D4-D9).

- **Paid** = `total_cost` (price + fees + shipping). **Target** = the Target Price total: 2 x Paid, unless a superuser
  set another total on the order (`PurchaseOrder.target_price_total`, with `target_price_set_by` / `_set_at`;
  `POST …/truck-plan/target/`, empty = back to 2 x Paid).
- **On track** = tag prices of the items checked in so far (not scrapped or lost) + an estimate for the units on
  lines the queue still shows open. A line's own price (`shelf_price`, else final, else proposed) is used first;
  with none, retail x a rate: the truck's own price-to-retail rate once 10 items are priced, before that the plan's
  pricing start. Combined lines count as one group. Units with no way to estimate are counted, never guessed.
  Shown as "$X over" / "$X under" the target.
- **Disputes so far** = what a processor marked: not received at manifest retail, broken at 85% of it, damaged at each
  item's % of value lost (at most 85%). A finished pallet (or truck) counts everything not received on it. **Worth** =
  the dispute value (`dispute_value`, D36): price paid x (disputed % - 5%), never below $0. The header counts everything
  marked on the truck, whatever lines its B-Stock dispute keeps.
- **Dispute due** = the plan's own date, else 4 business days after delivery.
- **Truck Plan** (`TruckPlan`, one per order): pricing start (% of retail), what to watch for, who is on it, dispute
  due, known issues. `GET/PUT …/truck-plan/` (any staff). No row = "No truck plan yet" on the header with a button;
  it never blocks processing. One window (`components/objects/TruckPlanCard.tsx`, object type `truck-plan`, id =
  the order's), opened from the load description on the header and from the Order window. The order number on the
  header opens the Order window; the arrow beside it switches orders.

### Close the truck (Dash Update #88, 2026-11-10)

One guided step over what already existed (the Truck page, `BStockDispute`, `finalize_truck`); not a second dispute
system. `services/truck_close.py`, window `components/objects/CloseTruckCard.tsx` (object type `close-truck`, id =
the order's), opened from the Processing header, the Order window, the Truck page and the Orders list count-down.

- **The claim** is the header's rule (D36) from the same function: `truck_plan.dispute_numbers(order,
  as_closed=True)`, where everything not checked in counts as not received, without the lines taken off the truck's
  dispute (#238). On a finished or finalized truck with none taken off the header shows the same number.
- **The list to copy** = `bstock_disputes.kept_lines` (line, units, retail, Disputed % and value, reason, total), live
  until filed, then the lines frozen at filing. The public dispute page link shows once a claim record exists.
- **Filed / money back** are kept on the truck's newest `BStockDispute`: `filed_at`, `amount_asked` (new; empty =
  the claim), `refund_received`, `refund_received_on` (new). $0 back = denied, less than asked = partly refunded.
  A person files on B-Stock; Dash sends nothing. APIs: `GET …/truck-close/`, `POST
  …/truck-close/{filed|not-filed|money-back|finalize}/`. Migration `inventory/0128_truck_claim`.
- **Close** = `finalize_truck` (stamps the order, freezes totals, changes no item). Nothing to claim = one button.
- **Count-down**: `unfiled_claims()` = trucks delivered in the last 30 days, not finalized, claim so far above $0
  and not filed. On the header ("Dispute due in 2 days, $412 not filed"), the Orders list (a strip of chips,
  `GET /inventory/orders/unfiled-claims/`) and the Owner page's Needs you ("Truck claims not filed").
- **Combined lines fix** (`truck_pallets._pool_combined_lines`): a group of lines combined in Processing is checked
  in on its first line, so the other lines read empty and the truck looked far shorter than it was (a real Target
  truck: $52,748 missing instead of $19,144). The group's check-ins are now spread over its lines. This also
  corrects the Truck page, the pallet ledger and the public dispute page.

### Dispute a manifest row from the queue (Dash Update #100, 2026-11-11)

Bill: "Dispute is unit/manifest ROW based. NOT Product or Item ... It does not make sense to create a product and
check in just to dispute that it did not come." Each manifest row on the Processing queue has a **Dispute** button
(the action column; added rows keep Delete there). Its window: what is wrong (**Did not come** first, Arrived broken,
Wrong item came, Missing parts, Other problem), how many units (starts at all that is left), the % of value lost for
the two partial reasons, a note, and the row's disputes with **Undo**. No product, item or check-in is made.

- Record: `ManifestRowDispute` (`inventory/0130`): order, manifest row, the queue row it was entered on, reason,
  units (queue units, like item counts), `pct_lost`, note, who/when, `undone_at`/`undone_by` (kept, never deleted).
  Service `services/row_disputes.py`; API `GET/POST /inventory/orders/{id}/row-disputes/`,
  `POST …/row-disputes/{dispute_id}/undo/`.
- **The row:** `refresh_processing_rows_denorm` and the row detail add the active units to `qty_dispositioned`, so
  they leave what is left to process (check-in starts at what is left; extras stay allowed as before), and the row
  reads **Disputed**. Undo gives them back. A disputed row's leftover units still count in **Left to process**
  (`truck_plan._OPEN_ROW_STATUSES` now includes `disputed`; before, a row with one disputed item dropped all its left).
- **The truck numbers:** `manifest_line_accounting` adds them to the same buckets as item disputes: did not come =
  `lost` (not received, the header's "so far"); broken and wrong item = received and broken; missing parts and other =
  received, disputed at `pct_lost`. So the header, Close the truck, the pallet ledger and the B-Stock list read them
  with no second system (Wrong item shows as "Damaged" on the B-Stock list until #102).
- **Photos (Dash Update #101, 2026-11-12).** Bill: "we need to take photos if it is anything other than missing."
  Every reason but **Did not come** needs at least one photo (up to 6, guessed), through the shared Add photo; the
  server refuses without one, and photos sent with "did not come" are not kept. `ManifestRowDisputePhoto`
  (`inventory/0131`): 2048px JPEG + thumbnail, keys `disputes/orders/{po}/rows/…`; the dispute is sent as a form
  (`photos` files) when it has photos. A refused dispute leaves no photo file behind. On the B-Stock dispute list each
  Damaged / Damaged (partial) line carries `photo_ids` (frozen with the list when filed); the public page shows
  "Photos of the damage, by line" (link `/dispute/{token}/line-photo/{id}/`, only photos on that list) and the zip
  adds them as `Line N - Damaged - photo 1`. Undone disputes' photos leave the list.
- **One record (Dash Update #102, 2026-11-12).** `ManifestRowDispute.item` (`inventory/0132`) = a dispute about one
  checked-in item: counts in the damaged / lost buckets only (not received, not the row's handled units; the row
  reads Disputed via `row_disputes.disputed_rows`). Prior check-ins "Mark as disputed" opens `RowDisputeDialog` with
  the check-in's on-shelf items (no "did not come"). `manifest_line_accounting` skips the own marks of any item a row
  dispute names (`items_with_row_disputes`, undone ones too); item marks still count for unnamed items. Condition
  Salvage no longer counts as Damaged (a selling condition, not a dispute; Mainline 11-12, guessed for Bill). Row
  detail items carry `row_disputed`, so Prior check-ins' dispute icon is red at rest. `manage.py fold_item_disputes [--order X] [--apply]`
  folds item marks (lost = did not come, scrapped / broken = broken, missing pieces = missing parts at %, other
  types = other at %) and resolves open processing `Dispute` rows with a note; dry run by default; a truck whose
  per-line numbers would move is STOPPED and left alone. Old `Dispute` rows still feed vendor metrics and "retail
  processed" (resolved, not cancelled, keeps retail processed the same).

### Review surfaces (pre- vs post-finalize)

| Phase | HTTP | Rows |
|-------|------|------|
| Pre-finalize | `GET/PATCH …/preprocessing-review/` | **`PreprocessingRow`** staging (`standard_*` / `ai_*`; **`final_*`** written inside **`finalize-preprocessing`**) |
| Post-finalize | `GET/PATCH …/manual-review/` | Canonical **`ManifestRow`** (linked **`Item`** fields sync on save) |

### Intake rebuild wave (branch / Initiative Session 15)

Semver-tagged in **`CHANGELOG [2.24.0]`** with same-day patch **`[2.24.1]`** for Processing/Receiving decoupling. Historical plan + sessions: **[`order_processing_pipeline_rebuild`](../initiatives/_archived/order_processing_pipeline_rebuild.md)** (archived 2026-05-30). Schema highlights:

| Migration | User-visible theme |
|-----------|---------------------|
| **`0045_purchase_order_manifest_meta`** | PO manifest snapshot columns (`manifest_filename`, `manifest_row_count`, …) plus supporting indexes |
| **`0046_intake_wave1_po_preprocessing_receiving`** | PO preprocessing/receiving/track fields; renames pallets (`order_pallet_count` → **`pallet_count`**) |
| **`0047_drop_preprocessing_order`** | **`PreprocessingRow`** uniqueness + drops **`PreprocessingOrder`** |
| **`0048_receiving_track_timestamps`** | **`PurchaseOrder`** receiving started/done timestamps |
| **`0049_dispute_model_and_rollups`** | **`Dispute`** model + dispute rollups on PO |
| **`0050_processing_track_and_legacy_flag`** | **`processing_started_at` / `processing_done_at`**, **`uses_legacy_processing`** |

Deterministic rollout repair: **`python manage.py repair_intake_pipeline_pos`** (`apps/inventory/services/intake_po_repair.py`).

Orders dashboard queryset filter widening (stale **`vendor_name_cache`**): **`Q(vendor_name_cache__in=… \| vendor__name__in=…)`** in **`PurchaseOrderViewSet.get_queryset`** (`apps/inventory/views.py`). Unmanifested intake **`Item`** rows ( **`manifest_row` null**, status **`intake`**) are legitimate overage—the repair verifier must not flag them (`intake_po_repair.verify_intake_po`).

---

## Vendor Model

- **Types**: `liquidation`, `retail`, `direct`, `other`
- **Soft delete**: `perform_destroy` sets `is_active=False` instead of deleting
- **Fields**: `name`, `code` (unique), `vendor_type`, contact info, `address`, `notes`, `is_active` (legacy vendor shrinkage analytics fields removed **v2.14.0**)
- **API**: `/inventory/vendors/` — CRUD, staff-only; filter by `vendor_type`, `is_active`; search by `name`, `code`, `contact_name`
- **New-order vendor guess**: `GET /inventory/orders/vendor-guess/?order_number=` (`services/order_vendor_guess.py`). The prefix is the
  part before the first `-` (or the leading letters, `AMZ11175` → `AMZ`); first the vendor most earlier orders with that prefix
  belong to, then an active vendor whose code is the prefix.
- **Merging vendors**: Request kind `inventory.merge_vendor` (`services/vendor_merge.py`) moves every row with a vendor key
  (found from `Vendor`'s relations), merges vendor product refs that clash, refreshes order caches, then deletes the old
  vendor after a re-count. `TGT` → `TRGET` is its default (intake_updates Phase 3).

### Vendor metrics (intake_updates Phase 6)

`services/vendor_metrics.py`, `GET /inventory/vendors/metrics/?period=90d|12m|all[&fresh=1]` (the list; cached six hours,
`warm_vendor_metrics` refreshes it) and `GET /inventory/vendors/<id>/metrics/?period=` (one vendor). Period is by ordered
date; 12 months is the default. The per-order numbers are the Orders page's own (`financials_for_orders`), so a vendor's
numbers are the sum of its orders there. Every percent is weighted (sum over sum); manifest percents use only orders that
have a manifest. Missing data is `null` (`-`), never 0. Old-era orders are counted and flagged (`orders_old_data`).

| Metric | Definition |
|---|---|
| Orders | Count, with the last ordered date |
| Spent | Sum of Total cost |
| Landed % of retail | Total cost ÷ manifest total retail |
| Priced % of retail | Priced (starting) ÷ processor-approved retail (`Item.retail`) of the items checked in |
| Manifest accuracy | Approved retail of everything checked in ÷ manifest total |
| Received from manifest | Retail processed from the manifest (not disputed) ÷ manifest total |
| Disputes | Opened (not cancelled), still open, and disputed manifest retail ÷ manifest total |
| Recovery expected / actual | Priced (starting) ÷ Total cost; Sold ÷ Total cost |
| % sold | Sold ÷ Priced (starting) |
| Kept of starting price | Net sold ÷ starting price of the items that sold |
| Days to sell | Median days check-in → sale, sold items only |
| Per item | Average cost and starting price per item checked in; average sold price per item sold |
| Profit so far | Sold − Total cost |

---

## PurchaseOrder Statuses

| Status       | Description                          |
|-------------|--------------------------------------|
| `ordered`   | Order placed (default)               |
| `paid`      | Payment made (via `mark-paid`)       |
| `shipped`   | Shipment in transit (via `mark-shipped`) |
| `delivered` | Received (via `deliver`)             |
| `processing`| Manifest processed, items being prepped |
| `complete`  | All items processed                  |
| `cancelled` | Order cancelled                      |

**Flow**: ordered → paid → shipped → delivered → processing → complete

### Status Actions

| Action | Endpoint | Sets | Clears |
|--------|----------|------|--------|
| Mark Paid | `POST .../mark-paid/` | status=paid, paid_date | — |
| Revert Paid | `POST .../revert-paid/` | status=ordered | paid_date |
| Mark Shipped | `POST .../mark-shipped/` | status=shipped, shipped_date, expected_delivery | — |
| Revert Shipped | `POST .../revert-shipped/` | status=paid (or ordered) | shipped_date, expected_delivery |
| Deliver | `POST .../deliver/` | status=delivered, delivered_date | — |
| Revert Delivered | `POST .../revert-delivered/` | status=paid (or ordered) | delivered_date |

### Cost Breakdown

`total_cost` is auto-computed in `save()` from: `purchase_cost + shipping_cost + fees`.

**Item acquisition cost (v2.14.0):** Each **`Item.cost`** is allocated when units are created from a manifest and when **`PurchaseOrder.est_shrink`**, listing **`retail_value`**, or **`total_cost`** change — formula **`(item.retail_value / (PO.retail_value × (1 − est_shrink))) × PO.total_cost`**. **`PO.retail_value`** must stay the **B-Stock listing** total (do not replace with sum of line retails). Default **`est_shrink`** = **0.15**; Django admin can edit **`est_shrink`** per PO. One-shot backfill: **`python manage.py recompute_all_item_costs`**. The legacy nightly commands **`compute_vendor_metrics`**, **`compute_po_cost_analysis`**, **`compute_item_cost`**, **`recompute_cost_pipeline`** were **removed**.

**Orders dashboard profitability (`/inventory/orders`):** Summary strip + per-row metrics from **`apps/inventory/services/purchase_order_financials.py`**. **Cost** = PO `total_cost`; **Retail** = PO `retail_value`; **Priced** = sum of `Item.price` for items that ever reached shelf (`listed_at`, status on_shelf/sold, or `ItemHistory` → on_shelf); **Sold** = net completed-cart merchandise after line/cart discounts (delivery/tax excluded; `Item.sold_for` fallback when no completed cart line); **Profit** = Sold − Cost. APIs: **`GET /orders/summary/`** (filters + optional `ids=`) and **`GET /orders/page-metrics/?ids=`** (batched row metrics). List stays lean (no Item joins on the paginated queryset).

### Additional Fields

- **`order_number`** — Auto-generated `PO-XXXXX` or user-provided; editable after creation.
- **`description`** — Title-like summary of the order (e.g. "6 Pallets of Small Appliances, 130 Units...").
- **`condition`** — Choices: `new`, `like_new`, `good`, `fair`, `salvage`, `mixed`.
- **`retail_value`** — B-Stock **listing** estimated retail (do not overwrite with sum of line retails; drives **`Item.cost`** denominator with **`est_shrink`**).
- **`est_shrink`** — Expected shrink fraction (**0–1**, default **0.15**); changing it recomputes **`Item.cost`** for all items on the PO (**v2.14.0**).
- **`manifest_preview`** — JSONField persisting CSV headers + first **10** sample rows (+ delimiter / row_count metadata) for display on reload.

---

## CSV Manifest Upload (S3)

**Staff UI:** Inventory **Order detail** (`/inventory/orders/:id`) — **Raw Manifest** drop zone and **Upload manifest** / **Replace manifest** (CSV). Unlocks **Preprocessing** when `manifest_file` is present. Clicking the filename opens **`PurchaseOrderManifestDialog`** (shared **`CsvViewerDialog`**) via lean endpoints below — do not ship the full CSV in normal order-detail payloads.

**Upload flow**:
1. File uploaded via `POST /inventory/orders/{id}/upload-manifest/`
2. CSV parsed in-memory: headers extracted, rows collected
3. File saved to S3 at `manifests/orders/{order_id}/{filename}`
4. `S3File` record created; linked to PO via `manifest` FK
5. Preview data (headers + first **10** rows) persisted in `manifest_preview` JSON field
6. Returns full order detail (including `manifest_file` with download URL and `manifest_preview`)

**Re-upload**: Replaces old S3 file and S3File record. Preview is overwritten.

**Lean viewer APIs (authenticated):**
- `GET /api/inventory/orders/{id}/manifest-preview/` — filename, size, delimiter, headers, stored ≤10 rows, total row count
- `GET /api/inventory/orders/{id}/manifest-download/` — streams original storage object (`Content-Disposition: attachment`); 404 if DB/storage missing

**S3File model** includes a `url` property that generates a presigned download URL via `default_storage.url()`.

### Receiving photo variants + override runbook

| Piece | Detail |
|-------|--------|
| High-res | Existing / new uploads: max edge **2048px** JPEG on `ReceivingAttachment.s3_file` |
| Thumbnail | Max edge **480px** JPEG on `thumbnail_file`; companion storage key `{stem}_thumb.jpg` |
| Serializer fallback | UI uses `thumbnail_file.url ?? s3_file.url` until backfill finishes |
| Complete body | Optional `photo_overrides: [{ kind, pallet_number?, side?, reason }]` — one reason per currently missing slot |
| Backfill | Deploy schema/code first → Heroku one-off: `python manage.py backfill_receiving_photo_thumbnails --dry-run` then without dry-run; re-run until missing=0 (idempotent) |

---

## AI formulas on upload (replaced CSV templates, intake_updates Phase 5)

Manifest templates (`CSVTemplate`, the header-signature match, `save_template`) are gone: they did not work (owner,
2026-10-02). Migration 0107 (v2.131.0) removed them from Django; 0108 (v2.132.0) dropped the old columns and table.

- **Job:** `services/formula_job.py`. Every way a manifest reaches an order calls `formula_job.start` after the save
  commits: upload on the order (`upload-manifest`), and `upload_manifest_from_bytes` (Buying's won → PO and the intake
  test reset). The upload does not wait; one AI call runs in a thread in the web process.
- **Result on the order:** `PurchaseOrder.ai_formulas` = status (`running` / `done` / `failed`), `mappings` (target,
  formula, reasoning, confidence), `model`, `finished_at`, `attempts`, `restarts`. A new upload starts it again (and
  clears `standardization_formulas`, which belonged to the old file).
- **Retries and restarts:** 3 attempts with waits. The thread writes a heartbeat; a `preprocessing-status` poll that
  finds a running job with no heartbeat for 240 s starts it again (`restarts`), like the AI cleanup job.
- **Model:** Settings → AI, purpose **Preprocessing suggest** (`PREPROCESSING_SUGGEST`). Nothing is hard-coded.
- **Prompt:** the headers and the first 10 sample rows, the standard fields and buckets, the formula syntax and field
  hints (title, quantity, unit retail, UPC, category). No vendor templates.
- **Standardize** (`process-manifest`) uses, in order: the formulas the page sends, the AI's formulas when done, the
  built-in column-name guesses (`default_column_mappings`). It is never blocked.
- **Step 1:** shows where the formulas came from (the AI with its model and time, still choosing, failed with the
  built-in guesses filled in, or the formulas used at Standardize), the AI's reason beside each formula, and the sample
  results. One formula can be fixed by hand. `POST suggest-formulas/` starts the job again (the page offers it only when
  the AI failed or never ran).

---

## ManifestRow

Canonical manifest line items for a PO **after** preprocessing (and whenever staging is not in use). When **`finalize-preprocessing`** runs, rows are **replaced** from staged **`final_*`** fields.

- **`purchase_order`** — FK
- **`row_number`** — 1-based row index
- **`quantity`** — Number of items (default 1)
- **`description`**, **`title`**, **`brand`**, **`model`**, **`category`**, **`condition`**
- **`unit_retail`**, **`proposed_price`**, **`final_price`**, **`pricing_stage`**, **`pricing_notes`** — pricing workspace
- **`identifiers`**, **`taxonomy`**, **`tracking`** — JSON buckets (UPC/SKU live under **`identifiers`**)
- **`notes`**, **`batch_flag`**
- **`search_tags`**, **`specifications`**
- **`matched_product`** — FK to Product after matching
- **`match_status`** — `pending`, `matched`, `new`
- **`match_candidates`** — JSONField storing fuzzy match results with scores
- **`ai_match_decision`**, **`ai_reasoning`** — Product-matching AI assist (separate from preprocessing **`ai_*`** on **`PreprocessingRow`**)

**Legacy:** older docs referred to **`ai_suggested_title`** / **`ai_suggested_brand`** / **`ai_suggested_model`** on **`ManifestRow`**; current schema uses **`title`** / **`brand`** / **`model`** as canonical listing fields.

**Process-manifest** behavior:
- can accept explicit normalized `rows` OR parse the full uploaded manifest file
- supports two mapping paths: (1) **expression formulas** (`formula` key, e.g. `TITLE([Brand]) + " " + [Model]`) via `formula_engine.py`, (2) **legacy source+transforms** (`source` + `transforms` array: `trim`, `title_case`, `upper`, `lower`, `remove_special_chars`, `replace`)
- `normalize_row()` checks for `formula` first, falls back to `source` + `transforms`
- deletes existing PO manifest rows before writing the new normalized set

**Preview-standardize** behavior:
- validates mappings/functions and returns normalized preview without writing `ManifestRow` rows
- powers the UI preview before users click **Standardize Manifest**
- accepts `search_term` to filter full normalized output server-side before slicing preview rows

**Pre-arrival pricing endpoint**:
- `POST /inventory/orders/{id}/update-manifest-pricing/` updates `proposed_price`, `final_price`, `pricing_stage`, and `pricing_notes` in bulk

**Match-products** (legacy) — previously evaluated rows using UPC/vendor/text scoring and wrote **`ManifestRow.matched_product`** + match metadata. **P6:** use **Final Decisions** (`PreprocessingRow.final_matched_product`) and processing **Assign shared product** instead; **`POST match-products`** returns **410 Gone** (no manifest match writes). Read-only manifest match values may still display on legacy orders until columns are dropped.

---

## AI Row Cleanup — web batches (primary) + offline CSV (fallback)

Shipped 2026-06-10 per the Fable verdict in [`preprocessing_ai_cleanup_review`](../initiatives/_archived/preprocessing_ai_cleanup_review.md). Service: **`apps/inventory/services/ai_cleanup.py`** (shared staging merge used by both paths). Cleaned marker per row: **`PreprocessingRow.ai_reasoning != ''`**.

### Primary — Step 2 **Run AI Cleanup** (web batch pool)

| Step | Endpoint / code | Notes |
|------|-----------------|-------|
| Status / resume | **`GET …/ai-cleanup-status/`** | `{ total_rows, cleaned_rows, remaining_rows, generation, use_staging, uncleaned_row_ids[] }` — client partitions `uncleaned_row_ids` into batches; resume = re-fetch and process what's left |
| Batch | **`POST …/ai-cleanup-batch/`** `{ row_ids: [≤25] }` | One Anthropic call (25s client timeout) over those staging rows only; merges **`PreprocessingRow.ai_*`** + snapshots `final_*`; **no** ManifestRow writes, **no** Product/Item creation; `ai_cleanup_generation` guard discards stale saves (`cancelled: true`) |
| Complete | **`POST …/ai-cleanup-complete/`** | Fast, idempotent, no AI: `generate_match_candidates_for_order` + `ai_cleaned_at` + `preprocess_status=cleaned` |
| Cancel / undo | **`POST …/cancel-ai-cleanup/`** / `undo/` API (no UI since #191) | Clears `ai_*`, bumps generation → running pools stop, in-flight batches discard |

**UI:** `WebAiCleanupPanel.tsx` (Step 2 primary) — browser worker pool (`utils/aiCleanupPool.ts`): **batch 10, concurrency default 4, cap 8**, per-batch retry ×2 with backoff, pause (client-side; in-flight batches finish + save) / resume, progress (batches, rows/s, ETA). Requires gthread gunicorn (`Procfile --threads 8`) so 4–8 concurrent AI waits don't starve the 2-worker dyno.

### Fallback — offline CSV (Grok), chunked apply

| Step | Endpoint / tool | Notes |
|------|-----------------|-------|
| Export | **`GET …/download-cleanup-csv/`** | Pre-AI lean CSV; **`row_id`** = **`ManifestRow.id`** on new-flow orders |
| Local AI | **`workspace/ai-cleanup-grok/helpers/clean-grok.mjs`** | Frozen (bugfix only); parallel pool 16×20; outputs 12/13-col `.cleaned.csv` |
| Validate + apply | **`POST …/apply-cleanup-csv/`** with **`partial: true`** | UI chunks **50 rows/POST**; per-chunk validation + atomic apply; one bad row fails its chunk, not the PO; full (non-partial) apply still enforces exact row coverage |
| Complete | **`POST …/ai-cleanup-complete/`** | Called by UI after the last chunk (candidates + flags deferred from chunks) |

**UI:** `RowProcessingPanel.tsx` under the Step 2 **Advanced — Offline CSV cleanup** disclosure; toolbar **Run Cleanup** chunks via `useUploadCleanupCsvRows({ partial })`. Re-applying after a failed chunk is safe (idempotent merge).

### Legacy — `ai-cleanup-rows` (deprecated)

**`POST …/ai-cleanup-rows/`** returns **410 Gone** on staging-active orders (it created Products/Items pre-check-in via `ensure_manifest_products_and_items` and wrote `ManifestRow` listing fields — both forbidden by the product-identity design). Still functional only for legacy non-staging orders; full removal after soak. Frontend `aiCleanupRows`/`useAICleanupRows` deleted 2026-06-10.

---

## Tag truth (retail_tags_and_social Phase 1, 2026-10-21)

**Retail check at check-in** (`services/tag_retail.py`, in `_check_in_processing_row`, so row and check-in-together both). A retail is flagged when it is over `tags.retail_check_price_multiple` (6) times the tag price, over `tags.retail_check_median_multiple` (2) times the product's usual retail (median of its items, once it has `tags.retail_check_min_items` (3)), or when the manifest has no retail and nobody typed one (an estimate; an added row's retail counts as typed unless the caller sends `retail_source: estimate`, as Add item does for an AI or copied retail). A flag returns **409** `code: retail_check` with the reasons; the Item Processor asks (It is right / Fix it / No retail on tag) and resends with `retail_check: confirm | fix | none` (fix sends the new `retail`). `Item.retail_check` keeps the result ('' never checked, passed, confirmed, fixed, no_retail, missing) and `Item.retail_source` the source (manifest, typed, estimate); the check-in's `defaults_snapshot.retail_check` keeps the reasons. The retail is never dropped: cost allocation still uses it.

**Retail on the tag** (owner call F1): `tags.retail_on_tag` = `checked` (default: only passed, confirmed or fixed), `always`, or `never`. The server computes `tag_retail` on `ItemSerializer`, workspace items, `printed_items_preview` and PR Fix-it labels (`retail_text`); the label prints "Retail $x" above the logo (print server `retail_text`, older print servers ignore it). A reprint with a new price prints no retail until the server says so. Tags already printed are untouched.

**Bad tags** (`stocktake.BadTag`, `services/bad_tags.py`, `/api/stocktake/bad-tags/`). Reasons: retail overstated, wrong item, price too high, price too low, tag missing or unreadable. Each copies the trace (checked in by, when, PO, manifest row, pallet, what the tag said) and opens an `Issue` with **no count**, so it is on PR Fix-it with every inventory (`Issue.count` / `run` are nullable; kind `retail_high` is new). PR Fix-it shows the trace and photo; a retail-overstated row takes a retail or "No retail on the tag" (`fix: edit` with `retail` / `no_retail`; a typed retail is `fixed`). One open bad tag per item and reason. **Tag errors** page `/inventory/tag-errors` (staff see tags they checked in or found; managers all, with processor and truck filters); Retail QA's Tag errors badge reads `bad-tags/summary/?week=`.

## Item Model

Core inventory entity flowing through the system.

### SKU Auto-Generation

- Format: `ITM` + 7-digit zero-padded number (e.g. `ITM0001234`)
- `Item.generate_sku()` — increments from last SKU or count
- Assigned on create (manual create or bulk from manifest)

### Status Lifecycle

| Status       | Description                    |
|-------------|--------------------------------|
| `intake`    | Received, not yet processed     |
| `processing`| Being prepped                  |
| `on_shelf`  | Ready for sale (via `ready` action) |
| `sold`      | Sold                           |
| `returned`  | Returned                       |
| `scrapped`  | Scrapped                       |
| `lost`      | Marked missing                 |

### Items back in Processing (Returns and Floor issues; #83, #84, 2026-11-10)

A customer return and a floor issue are the same thing to a processor: one item that came back and needs one decision. They share one list, `ProcessingReentry` (`services/reentry.py`, API `/api/inventory/reentries/`), shown as two pages in the Processing workspace: **Returns** (`source='return'`, `/inventory/returns`) and **Floor issues** (`source='floor'`).

- **Getting on the list.** `reentry.report(item, source, reason=, user=, source_ref=)`. Every Thrift+ return calls `reentry.report_return(record)` from `thriftplus/services/returns.py` `do_return`, after the refund is settled (a failure there never stops a return). Reading the Returns list runs `sync_returns()`: open `ReturnRecord` rows with no row get one, and rows settled another way (already back in stock, sold again at the register, marked handled on the Thrift+ page) close as "Handled another way". An item waits on the list once.
- **The four actions**, each recorded with who and when; the row then leaves the list: `price_again` (new price, the page prints the tag), `back_to_shelf`, `send_to_restoration` (the usual Restoration request and queue), `scrap` (with a reason). Closing a return's row also sets its `ReturnRecord.status` to done.
- **A returned item stays `sold` until someone decides** (the register does not change the item on a return; the item status `returned` is still unused). When an action puts it back in stock, its old sale moves to a new item number with `duplicate_tag.move_sale_to_new_item`, the same rule the register uses when a sold tag is scanned: the tag in hand is live again, the sale and receipt are untouched, and no item is both on the shelf and on a finished sale (QA check `shelf_but_sold`). A consignment item, or one with an online listing or hold, is refused with "A manager has to decide this one."
- **Front end:** `pages/inventory/reentry/` (`ReentryList` takes the source as a prop, `ReentryActionPanel`, `printReentryTag`, `ProcessingReturnsPage`).

### Item Sources

| Source       | Description                    |
|-------------|--------------------------------|
| `purchased` | From vendor PO (default)       |
| `consignment` | Consignee item               |
| `misc`      | Store-owned / house inventory (was `house`); PR Fix-it quick adds (with no order they count as Misfit in Find item's filter) |
| `misfit`    | No purchase order: Find item > Add item (2026-10-22). Any check-in on a `MISFIT-*` order makes one (`services/misfit.py`); kept on the year's `MISFIT-<year>` order. See [`inventory-search.md`](inventory-search.md) |

### Fields

- **`product`** — Optional FK to Product (catalog)
- **`purchase_order`** — Optional FK (for purchased items)
- **`manifest_row`** — Optional FK (source row from CSV)
- **`batch_group`** — Optional FK for batch-tier processing
- **`processing_tier`** — `individual` or `batch`
- **`title`**, **`brand`**, **`category`**, **`price`**, **`cost`**
- **`condition`**, **`location`**, **`listed_at`**, **`sold_at`**, **`sold_for`**, **`notes`**
- **`checked_in_at`**, **`checked_in_by`** — explicit arrival check-in audit fields
- **`label_printed_at`** — set after a successful local label print (`null` = never printed); exposed as read-only **`label_printed`** bool in API

**Check-in actions**:
- `POST /inventory/items/{id}/check-in/` — single-item check-in + field finalize
- `POST /inventory/items/{id}/mark-broken/` — mark item as scrapped
- `POST /inventory/items/{id}/uncheck-in/` — revert item to intake
- `POST /inventory/items/mark-labels-printed/` — bulk-set `label_printed_at` after successful local print (`item_ids[]`); idempotent; skips already-printed items
- `POST /inventory/orders/{id}/check-in-items/` — bulk check-in for order-scoped queues
- `POST /inventory/orders/{id}/mark-items-broken/` — bulk mark items scrapped
- `POST /inventory/orders/{id}/uncheck-in-items/` — bulk revert items to intake
- `POST /inventory/batch-groups/{id}/check-in/` — batch check-in; optional `check_in_count` and `scrap_count` for partial check-in

---

## ProcessingBatch

Tracks each **create-items run** from manifest rows (run-level audit).

- **`purchase_order`** — FK
- **`status`**: `pending`, `in_progress`, `complete`
- **`total_rows`**, **`processed_count`**, **`items_created`**
- **`started_at`**, **`completed_at`**, **`created_by`**

Created when `create-items` runs; one batch per run. Items are created by iterating manifest rows and creating `quantity` items per row (title from `description`, cost from `retail_value`, `source='purchased'`, `status='intake'`).

---

## BatchGroup (M3)

Batch-level processing helper for rows marked as batch tier.

- **Purpose**: apply shared processing decisions once to many already-created Items.
- **Not inventory**: quantity truth still lives in `Item` rows, not `BatchGroup`.
- **Typical fields**: `batch_number`, `product`, `purchase_order`, `manifest_row`, `total_qty`, `status`, `unit_price`, `unit_cost`, `condition`, `location`, `processed_by`, `processed_at`
- **Actions**:
  - `POST /inventory/batch-groups/{id}/process/` — apply batch settings to all items and mark ready
  - `POST /inventory/batch-groups/{id}/check-in/` — check in pending batch items; optional `check_in_count` and `scrap_count` for partial (e.g. check in 2 good, mark 3 broken)
  - `POST /inventory/batch-groups/{id}/detach/` — remove one item for individual exception processing

**Processing drawer (batch mode)** shows pending and checked-in items as clickable lists; clicking opens the item form; checked-in items have an Unprocess button to revert to intake.

---

## VendorProductRef (M3)

Cross-reference mapping of vendor identifiers to internal `Product`.

- **Fields**: `vendor`, `product`, `vendor_item_number`, `vendor_description`, `last_seen_date`, optional cost/usage counters
- **Use**: improves automatic matching accuracy across repeated manifests from the same vendor

---

## Public Item Lookup

- **Endpoint**: `GET /api/inventory/items/lookup/<sku>/`
- **Auth**: None (`AllowAny`)
- **Behavior**: Returns item via `ItemPublicSerializer`; creates `ItemScanHistory` with `source='public_lookup'` and `ip_address`
- **Frontend**: `itemLookup(sku)` in `inventory.api.ts` uses `apiPublic` (no auth)

---

## Product Catalog

**Model**: `Product` — Reusable product definitions with matching metadata.

- **Fields**: `product_number`, `title`, `brand`, `model`, `category`, `category_ref`, `description`, `specifications`, `default_price`, `upc`
- **Relation**: Items can optionally link to a Product via `product` FK
- **API**: `/inventory/products/` — CRUD, staff-only; search by `product_number`, `title`, `brand`, `model`, `category`, `upc`

---

## Frontend Integration

### Order List Page (`OrderListPage.tsx`)

**The numbers (owner's definitions, 2026-10-02; `apps/inventory/services/purchase_order_financials.py`, initiative
`intake_updates` Phase 1).** Each row and the summary cards above the table (the filtered or selected orders):

| Column | Main line | Second line |
|---|---|---|
| **Cost** | Total cost: price + fees + shipping | Recovery expected: Priced (starting) / Total cost |
| **Retail** | Total from the manifest: sum of quantity x unit retail on its rows. A `!` when it is more than 2% off the listing retail (`retail_value`, kept only to compare), or there is no manifest | Retail processed: the manifest retail of items checked in from manifest rows, disputed ones left out, and its % of the manifest |
| **Priced** | Priced (starting): the price at check-in of every item checked in, extras included | The approved retail (`Item.retail`) of every checked-in item / the manifest total (near 100% is normal) |
| **Sold** | Net sold (register carts after discounts, plus old `sold_for`) | % sold (Sold / Priced starting) and unsold left (today's price of items on the shelf, in processing or returned; lost and scrapped not counted) |

- **Starting price:** the old value of the first `price_change` history line more than 60 seconds after check-in (the
  check-in writes its own price line), else today's price. Every price write keeps history: item edit, check-in,
  Quick reprice, PR Fix-it, bulk price change. Register price overrides change the cart line, not the item.
- **Missing data** is `-` with a reason, never `$0`: no manifest, no listing retail, a manifest without retail, or
  items with no price history (starting = today's price there; data-quality ITM-14).
- **Speed:** two grouped statements per page (manifest totals; items with their first price change), never an item x
  manifest fan-out (v2.115.1). On the dev copy: the largest order (15,013 items) 0.3 s, a page of 50 orders 0.8 s; the
  all-orders summary is about 5 s, almost all of it the register-cart pass for Sold (it was two such passes before).

- DataGrid with columns: Order #, Vendor, Status, Description, Condition, Items, Ordered, Expected, Delivered, Cost, Retail
- Filters: status, vendor, date range
- "New Order" dialog with same section layout as edit: Order # + Date → Details → Costs → Notes

### Order window (`components/objects/OrderCard.tsx`, Dash Update #191, 2026-11-20)

- The only order view (`OrderDetailPage.tsx` and the intake timeline drawer were removed). Header with the step
  buttons (Start Preprocessing, Receiving, Start Processing, Finish truck, Close the truck, Truck Plan); cards
  Lifecycle (five dates, "Current", later steps, **All dates** for every recorded date/time), Costs (margin), Units,
  Manifest (file → `PurchaseOrderManifestDialog` preview/download; rows, categories, est. value), notes/claims.
- Read and edit look the same: the owner (superuser, not viewing as) clicks a value to change it and it auto-saves
  (`orderDetail/useOrderAutosave.ts`, PATCH after 0.5 s; dates set the status while ordered → delivered); everyone
  else reads. Staff change orders through their pages (Receiving and so on).
- No UI undo or delete any more (Bill: cleanups go through Claude Code). The API stays: `undo-preview/`, `undo/`,
  `delete-preview/`, `purge-delete/`, `remove-manifest/`.

### Processing Page (`ProcessingPage.tsx`) — v1.9.0 — **legacy**

Moved to **`/inventory/processing-legacy`**. The primary staff flow is **Item Processor workspace** (see below).

### Item Processor workspace (`ProcessingWorkspacePage.tsx`) — current

- **Routes**: **`/inventory/processing`** (`ProcessingEntryRedirect`), **`/inventory/processing/:id`** (`ProcessingWorkspacePage`), legacy **`/inventory/processing-legacy`** (`ProcessingPage`).
- **Workspace list**: **`GET …/processing-workspace/`** — slim **`ProcessingRow`** slice (**`limit`/`offset`**, **`segment`**, **`search`**, etc.): queue fields + counts; **`row_count_filtered`** / **`row_count_total_po`**. **`search`** uses lowercased **`search_string`** (**`search_string__contains`**) with **`row_number`** shortcuts for pure digits / **`rowNNN`** (**v2.23.0**); list rows include **`searchString`**. **Shelf price:** list + merged detail **`price`** come from **`ProcessingRow.shelf_price`** (**`final_price`** fallback when **`shelf_price`** is null); **`PATCH …/processing-row-patch/`** keeps **`final_price`** in lockstep with **`shelf_price`**; denorm only seeds **`shelf_price`** from **`final_price`/`proposed_price`** when **`shelf_price`** is null (never clobbers a deliberate patch on item-less rows — **v2.70.0** retail/price lock); **`refresh_processing_rows_denorm`** does **not** mirror **`Item.price`** onto **`shelf_price`** for linked manifest lines; check-in / bulk / patch mutations align **`Item.price`** from the bookmark (**[`CHANGELOG [2.70.0]`](../../CHANGELOG.md)**). Hydrate one row (**items**, **`product`**) via **`GET …/processing-row-detail/`** (`processing_row_id`). **`v2.22.1`:** **`PurchaseOrderViewSet`** routes **`processing_row_detail`** through the **slim** PO queryset (no heavy annotate + **`manifest_rows`** prefetch on **`get_object()`** before building one row); **`GET …/orders/{id}/`** **retrieve** no longer **`prefetch_related('manifest_rows')`** (counts still annotated).
- **Pricing audit (read-only, UI)**: expanding **Manifest pricing audit** calls **`GET /api/inventory/orders/{id}/manual-review/`** — same paginated **`ManifestRow`** economics surface as legacy manual review (**`unit_retail`**, allocated base, 2× ideal, set price); edits remain on preprocessing/Final Review or via **`POST …/manual-review/`** when exposed elsewhere.
- **Check-in**: Primary path is **`POST …/processing-row-check-in/`** from row detail **Quick check-in** or **Detailed check-in** — creates/matches **`Product`** and N **`Item`** rows from manifest/row defaults (no prebuilt intake units required). Each check-in creates an **`ItemCheckIn`** event; items link via **`Item.check_in`** FK only (see **`.ai/extended/backend.md`** — ItemCheckIn). **v2.31.0:** migration **`0066_processingrow_product_links`** persists product links for processing rows/check-ins; prior check-ins can remap among products attached to the row and open the Product editor from product cells. Repeat check-ins on the same row reuse the latest check-in product when mode is unset/`keep` **only when the row has ≤1 product**; mixed rows require explicit product in Detailed check-in. **`POST …/item-check-ins/{id}/remap-product/`** remaps all Items in a check-in. **`POST /api/inventory/products/{id}/check-in/`** (product-first catalog path) creates an Added **`ProcessingRow`** + **`ItemCheckIn`** with **`origin=product_ad_hoc`**, in one transaction (since 2026-10-22: a stopped check-in leaves no pending row), and answers the retail check with **409** like Processing (the "+" dialog asks It is right / Fix it / No retail on tag). **`POST /api/inventory/items/{id}/processing-print-and-check-in/`** remains for legacy prebuilt **`intake`/`processing`** units only. Prior check-ins allow inline condition/dispatch/price edits but do **not** expose Status; manual `status="sold"` is rejected. Raising ``quantity`` on ``POST …/item-check-ins/{id}/update/`` adds units that are always ``on_shelf`` (they do not inherit sold/lost/scrapped from the last sibling). **Undo check-in** (2026-10-28): the undo icon on a Prior check-in (every Processing user, not only managers; it replaced the manager-only delete icon) and the **Undo check-in** button in the Restoration queue's history drawer open one dialog. `GET …/item-check-ins/{id}/undo/` says what will happen and what blocks it; `POST` with `{action: 'move', dispatch}` moves every item (removes the Restoration job; Restoration is not a target) or `{action: 'delete'}` deletes the check-in (row pending goes back up). Blocked while any item is sold, lost/scrapped or in a register cart, or Restoration has started it (left the queue, or logged work). Each undo is a `CheckInUndo` row (who, when, SKUs, from/to, job ids). Service: `services/check_in_undo.py`.
- **Print multiple / dispute / assign shared product / bulk disposition** (**v2.22.0 row-first**): order-scoped **`POST`** actions prefer **`processing_row_id` / `processing_row_ids`**; server maps to **`ManifestRow`**/**`Item`**; legacy **`manifest_row_*`** accepted when not conflicting; **`processing_data_required`** (+ HTTP 400 **`code`**) for unlinked bookmarks. UI: **`ProcessingBulkActionBar`** + **`AssignSharedProductDialog`** / **Check in together** / **`BulkDispositionModal`** + dispute / print-multiple (**`SwapModal`** not shipped — **v2.21.0**). Destructive **`processing-merge-rows`** removed (P6).
- **Collapse groups (P7, 2026-06-10)**: **`POST …/processing-collapse-rows/`** sets `ProcessingRow.collapse_master` on follower rows (migration 0059; presentation + distribution only — manifest untouched; `product_mode` keep/existing/new, the latter two delegating to assign-shared-product). The master (lowest row number) carries a **`collapsedGroup`** rollup in workspace payloads; members are hidden in the queue unless the **Show collapsed rows** toggle is on; check-ins on the master **fill members in row order** (one **`ItemCheckIn`** per member touched; **`item_check_in_ids`** in the response; overage lands on the last row); followers reject direct check-in. **`POST …/processing-uncollapse-rows/`** dissolves by master id. Bulk bar: **Collapse rows** / **Uncollapse**. **Group coherence (2026-06-11):** the master's denorm'd **`queue_status` reflects GROUP totals** (fill-in-order fills the master first; own-items status would drop a half-checked group from `hide_checked_in`/segment filters — scoped denorm pulls the master in when only members were touched); master **row detail** returns `collapsedGroup` + all member items/check-ins + group status; every client qty surface (queue cell/sort, detail tiles, check-in caps/pills) combines via **`effectiveRowQty`**; opening a member redirects to its master; Check-in-together / assign-shared exclude collapse-involved rows.
- **Check-in & add-item UX (P8, 2026-06-10)**: detailed check-in dialog is buttons-first (segmented product action / condition / dispatch — no dropdowns) and warns **"affects X items across Y orders"** via **`GET /api/inventory/products/{id}/usage/`** when editing the linked product; quick check-in on a no-product row asks new-vs-existing explicitly (`QuickCheckInProductPrompt`); row detail shows **Row defaults at the top**. **One add-item model:** the workspace add dialog hosts the Items-page `ItemForm` (submitOverride → `processing-add-item`); **`POST /api/inventory/items/`** is quantity-aware (1–500) and routes workspace-enabled POs through `processing_add_item` so manual adds land as Added queue rows (`created_count`/`created_items` in the response). **No 500 check-in cap (owner ruling, 2026-06-11):** quantities accepted up to **`MAX_CHECK_IN_QUANTITY` (10,000)** everywhere (explicit 400 above it, never a silent clamp); the UI confirms >100-unit runs via `LargeCheckInConfirmDialog` — printing requires typing **`PRINT <qty>`**.
- **Singles & sets — row transforms (P9, 2026-06-12)**: **`POST …/processing-break-apart-row/`** (`units` × `factor`: 10 cases of 500 plates → 5,000 plates) and **`POST …/processing-make-set-row/`** (`num_sets` × `set_size`: candle boxes for churches, one tag per box) rewrite the row in place when they cover the full un-checked-in quantity, else create a **sub row** (`ProcessingRow.split_parent`/`split_seq`, migration **0060**; queue shows `12.1` numbers and `↳ … (from #12)` titles; same frozen `manifest_row`). `product_mode` keep/existing/new (new = Level-3 exception, P7 precedent); prices/retail scale by the factor unless given. `ProcessingRow.units_per_item` → **`Item.unit_count`** at check-in (unit reports sum it). **Attribution is family-aware** (`split_family_attribution`: items claim to the row whose batch created them, unclaimed → root) across denorm, row detail, mixed-product guard, and shelf-price push (`push_shelf_price_to_bookmark` pins by `processing_row_id`/`item_id`). **`POST …/processing-restart-row/`** = coarse undo (two-step `confirm`): deletes family Items/batches/sub rows, restores the root from its first-transform `original_snapshot`, deletes transform-created Products only when unreferenced; blocked on sold/cart-referenced items or collapsed family rows. Split families and collapse groups are mutually exclusive. UI: row detail **Break apart… / Make set…** (managers, original rows) + family alerts with **Restart row…** (`ProcessingTransformDialogs.tsx`). Tests: `test_processing_transforms.py`.
- **Client**: React Query key **`['processing-workspace', orderId]`** (`useProcessingWorkspace.ts`), filters via **`processingWorkspaceFilters.ts`** (**V-07 / V-08 / V-12**). Product search (`useProductSearch`) is debounced 250ms with keep-previous results.
- **Quick wins (Dash Update #223, Bill 2026-11-24; his words and the shared contract: `processing-night-1124.md`)**:
  - *Search the whole order.* `GET …/processing-workspace/` also answers **`row_count_search_all`** (lines matching the words with no status or product filter). The filter row says "N more outside the filter · Show them"; an empty filtered list says how many match and offers "Show all N". Enter in the search (queue or row page) looks at every line: a scan opens its row wherever it is; words go back to the queue with the results, and when every match is outside the filter the filter steps aside. While a row is open, typing shows "N lines match. Enter shows them." The queue search waits 200 ms (was 450) and a newer search cancels the older request.
  - *Check-in defaults.* The row's retail and price start the FIRST check-in of a product on the row; every later check-in of that product on that row starts from the last check-in's price, retail, condition and where it goes (`processing_ops.last_check_in_defaults`; client `processingCheckInDefaults.ts`). A check-in, a check-in edit and an item price edit no longer write their price onto the row (`push_shelf_price_to_bookmark` stays only for the legacy print-and-check-in, print multiple and bulk disposition).
  - *Retail differs.* In the check-in window, a retail that differs from the row's (a plain product only, never a set or part; packs from #224) shows one red line with "Update the row to $X" (patches the row's `unit_retail` only).
  - *Three product areas* (`ProcessingProductFinder.tsx`): Attached products; **Search** (120 ms pause, stale requests cancelled, results float over the page with photo, title, brand and codes; arrows and Enter); **Likely**, one folded line with the best guess, "Is this · 97%" or "Like this · 71%" (`product_find.likely`: same code 97%, else `word_confidence`, close in meaning stays "Like" unless the words agree; "Is" from 85%), "Open all likely" over the page, and an X = "not this product" saved on the row (`ProcessingRow.not_product_ids`, migration 0135, `POST /api/inventory/processing-rows/<id>/not-product/` with `undo`). Likely never changes Search or the attached products. Photos (`product_find.photo_urls`): the product's own thumbnail (the Add item photo; Bill turned it on 2026-11-25 for this staff screen, switch `SEARCH_SHOWS_PRODUCT_THUMB`), else a photo-sheet photo.
  - *Vendor + Google.* The row header's "Search <Vendor> + Google" opens the vendor's own site search and Google in new tabs for the row's search tags (Truck Prep's `search_tags`) or brand + model + title (`processingVendorSearch.ts`: Walmart, Target, Amazon, Wayfair, Costco, Home Depot, Lowe's, Best Buy, Kohl's, Macy's; other vendors get Google only). "Search every row I open" is a switch saved per signed-in person in that browser. A pop-up blocker lets one tab through per click: the page says to allow pop-ups for Dash.
- **Pack sizes and a product from a pasted page (Dash Update #224, Bill 2026-11-24; takes in the parked #207 "Sell as")**:
  - *The pack standard* (the shared contract): `Product.unit_count`, `unit_name`, `pack_units`, `base_product` (migration 0136), written "3 boxes × 100" (units first; one unit = "100 ct"); total pieces = count × units. Stored as numbers; a title is only read for the first guess (`services/product_packs.parse_pack`). The product editor has the three boxes; attached products show the label.
  - *New pack size* (check-in window): starts from the product's own count (its numbers, else read from its title); correcting it ("it was really 10") asks Yes / No to fix the product's own details; say the new pack; "Another base" picks any product as the base and the title is free to type (Bill's "Make more"). `POST /api/inventory/products/<id>/new-pack/` makes the product linked to the first base (a pack of a pack links to the single), price and retail scaled `base × new pieces / base pieces` ("100 for $1, so 3 boxes of 200 is $6"); the new product is attached to the row and its check-in opens with those values, free to edit. Nothing else changes (no row, no other check-in, no other product unless Yes). A pack never shows the red "retail differs from the row" line.
  - *Paste the product page* (New product on a row): the processor pastes all the text of a vendor's product page; `POST /api/inventory/products/from-page/` (`services/product_from_page.py`, built on Add item's prompt and categories) drafts title, brand, model, category, retail, the pack, identifiers, specs and tags for review; nothing is saved until Save. The page wins; the manifest row fills what the page leaves out (`source` says which). Settings > AI action `PRODUCT_FROM_PAGE` (core 0023, Fast tier = Spark Contributor; 11-24 the Standard tier's model refused tool calls); the line under the box shows model, seconds and cost. A product filled this way is attached and its check-in opens with the page's retail (price at the row's price-to-retail share).
- **The processors' fixes to the row screen (Bill 2026-11-25; his words, what the code and 200 real rows showed, and the plan: `processing-night-1124.md`, last section)**, in two releases:
  - *Release A, the row screen (Dash Update #229).* `ProcessingActiveCard.tsx`, top to bottom (the green row header was removed 11-25, see "One header less" below): Row details (its heading line is a kept 32 px); the product **Search** across the full width with **New product** at its right end; then **Attached products** (left) and **Likely products** (right) side by side in `ProductPane`s (`ProcessingProductPane.tsx`: a 30 px heading line, the list scrolls inside); then **Check-ins**, its heading and four lines (`CHECK_INS_TABLE_PX`), more scroll inside. The two panes share all the height that is left (never less than `PRODUCT_PANES_MIN_PX`; a 1366 x 768 laptop shows three lines with no scrolling, a shorter screen scrolls the row screen) and are never sized by what is in them, so nothing moves when a list fills or empties; on a phone width they stack at 212 px each.
    - *Likely is always open* (no "Open all likely"): every line is on screen, coloured **green "Yes"**, **yellow "Maybe"** or **grey "Probably not"** with the percent, and the count of each sits in the heading ("3 yes · 5 maybe · 0 probably not"). The server sets `band` on each likely product (`product_find.match_band`): **yes** = the same code, or 85%+ on the words AND the same sizes and counts (`sizes_agree`: every number and size word, AA / AAA / XL / queen..., in one title is on the other side, in its title or model) AND the product's brand named on the row (`brand_agrees`: the brand's first word, "Dove" for "Dove Men+Care"; a product with no real brand passes); a match that fails either is capped at 84% and reads **maybe**; **maybe** from 60%; **no** below. Measured on 200 real rows of order 428: before, 18 of 38 matches at 85%+ were another size or count ("Pampers Swaddlers Size 5" against "Size 4" at 99%); after, 22 green lines, each the same code or the same words, sizes and brand. The green line's Use button is filled.
    - *Counts.* Attached heading: "2 products · 5 checked in"; each attached line: "3 checked in · last $4.99" (the last check-in of that product on this row; row units for a set or part) or "none yet" (`processingAttachedStats.ts`); Check-ins heading: "3 check-ins · 8 items".
    - *No note moves the page.* "Same product as row 65" is a badge on that product's attached line ("Also row 65"; a click opens Check in together when the peers are loaded); "Sub row #12.1", "Split into #12.1 (2)", "Terminal dispute" and the **Restart row…** button are chips in the Row details heading line. The stack of blue Alerts is gone.
    - *Photos.* Search and Likely show the product's own thumbnail (Bill turned it on 11-25), else a photo-sheet photo.
  - *Release B, keys, the product window and undo (Dash Update #230).*
    - *Row fields that never change size* (`ManifestField` in `ProcessingActiveCard.tsx`; rules in `processingRowEdits.ts`). The fields line is a grid (`ROW_FIELDS_GRID_COLUMNS`): each column has a least width that holds its text with the X and the tick inside, and takes its share of the room left (Title and Notes most), so the line fills a wide screen and no field changes size when it is typed in. A screen too narrow for the least widths (1366 px) slides the line sideways with no scroll bar under it; Tab brings each field into view.
    - *Tab highlights, Enter saves.* Tab (Shift+Tab back) walks Title, Brand, Model, Category, Retail, Price, then lands on **Apply changes**; a changed field stays **highlighted** (amber) and is not saved. Clicking away does the same. **Enter** saves every highlighted field of the row in ONE request and moves to the next field; the tick saves and stays; the X puts that one field back; Esc only stops the typing. **Apply changes** and **Cancel all** sit at the end of the line, always there (greyed until something is highlighted), and stay in view at the right edge on a narrow screen. With the retail-price lock on, a typed retail highlights the price it sets. The percent button still saves its price at once (only the price). Identifiers, Tags and Notes are windows opened by a click (several values each); they stretch with the line and are not in the Tab walk.
    - *Nothing typed is lost.* Opening a check-in saves the highlighted changes first (it starts from the row's price and retail); leaving the row saves them too (as Tab alone used to), and Ctrl+Z puts them back. A save that fails leaves the fields highlighted.
    - *Product window* (`ProductManageDrawer.tsx`), top to bottom: **Product details** (with **Clear**, on a new product: every box empty), then one **AI** block: an **AI request** box (the person's own words, Enter = Suggest) with **Suggest**, **Duplicate**, Original and AI values; then, for a new product on a row, **Product page (optional)** with **Clear**, **Fill** and **Clear then fill**. `POST /api/inventory/products/suggest/` takes `instruction` (sent to the AI as `staff_request`, which outranks the draft) and `duplicate` (the draft is a copy; the request says how the copy differs; `views.suggest_product_request_rules`). **Duplicate** copies the product as a new one and, with words in the AI box, has the AI change the copy by them; with an empty box it is the plain copy. **Fill** puts the page's values over what is there (the manifest row fills what the page leaves out); **Clear then fill** empties the details first and leaves the row out, so only the page speaks; Enter in the page box is Clear then fill (Shift+Enter is a new line). The window scrolls when a screen is too short for all three blocks.
    - *Undo and redo* (`processingUndo.tsx`; the list belongs to the order on this screen). **Ctrl+Z** undoes the last action and **Ctrl+Y** (or Ctrl+Shift+Z) does it again; two buttons with the keys on them sit on the search row (see "One header less"). Recorded: row field saves (one step per save), Identifiers / Tags / Notes, attaching and removing a product, the set / part ratio, "not this product", and a check-in's price, condition, where it goes and product. A **check-in** itself opens the Undo check-in window for the newest check-in of that row (its tags were printed; move or delete is the person's choice) and has no redo. Not recorded: making a product, pack sizes, disputes, Restoration, the queue's bulk tools. While the cursor is in a box that holds typed text (a row field being typed in), Ctrl+Z is the browser's own (it undoes the typing); in a window the page's undo stays out of the way; the page's scan box, where the cursor rests, is always the page's, even with the last search still in it.
  - *One header less (Bill 2026-11-25, after Release B: "move buttons to search row in manifest details like Queue, undo, redo, refresh; move x/n checked in, complete, disputed, x check-ins down to the Row details header. This removes a header and saves room").* The green row header is gone. **Queue**, **Refresh**, **Undo** and **Redo** sit at the right end of the page's scan / search row (`ProcessingPageButtons.tsx`, the scan bar's `trailing`); Undo and Redo are there on the queue too, in the same place. The row's progress ("2 / 9 checked in", the bar, "7 left" / "Complete" / "2 over", each at a kept width) and its counts (rows as one, over, disputed, products, check-ins) are in the Row details heading line, before the row's note chips (`RowProgress`, `RowCountChip`). The two product lists get the freed height (about 37 px: a 1366 x 768 laptop shows four lines each, was three).

**Legacy grid (`ProcessingPage` at `/inventory/processing-legacy`):** "Command Center + Side Drawer" design. Key features:
- **MUI Autocomplete** order selector (search, status chips per option) replaces basic dropdown
- **Progress ring** (CircularProgress, 52px) with % overlaid; stats chips for pending/on-shelf/batch counts
- **SKU scanner input** always visible; F2 focuses it; Enter finds item by SKU and opens Drawer
- **Three-tab DataGrid** (Batches / Items / Checked In) with badge counts; compact density
- **Right-side Drawer** (`ProcessingDrawer.tsx`, removed 2026-10-21 with the old Processing page) — form + collapsible source context, Copy from Last, Save/Check-In/Reprint, keyboard hints
- **Bulk check-in**: checkbox selection on Items tab → dialog with shared overrides → `check-in-items` endpoint
- **Batch labels**: staggered `Promise.allSettled` with 200ms stagger; progress alert
- **Reprint**: per-row printer icon on Checked In tab + Reprint button in drawer after check-in
- **Detach confirmation**: popover before detach (was instant)
- **Keyboard shortcuts**: F2 (scanner), Ctrl+Enter (check-in), Escape (close), Ctrl+P (reprint), N (next)
- **Auto-advance**: opens next pending item after check-in; toggle in stats bar
- **Sticky defaults**: condition + location persisted to `localStorage` (`processing_sticky_defaults`)
- **Session stats bar** (`ProcessingStatsBar.tsx`): elapsed, items/hr, ETA, session count

### Hooks (`useInventory.ts`)

- `usePurchaseOrder`, `useDeliverOrder`, `useUploadManifest`, `useManifestRows`, `usePreviewStandardize`, `useProcessManifest`, `useUpdateManifestPricing`, `useCreateItems`, `useMarkOrderComplete`, `useAICleanupStatus`, `useCancelAICleanup` (web batch pool calls `aiCleanupBatch`/`aiCleanupComplete` API fns directly)
- `useBatchGroups(params, enabled)`, `useUpdateBatchGroup`, `useCheckInBatchGroup`, `useDetachBatchItem`
- `useMarkOrderPaid`, `useRevertOrderPaid`, `useMarkOrderShipped`, `useRevertOrderShipped`, `useRevertOrderDelivered`
- `useItems(params, enabled)`, `useUpdateItem`, `useCheckInItem`, `useMarkItemReady`, `useCheckInOrderItems`
- `useProducts`, `useVendors`, etc.
- `useOrderDeletePreview`, `usePurgeDeleteOrder`

### API (`inventory.api.ts`)

- Orders: `getOrders`, `getOrder`, `createOrder`, `updateOrder`, `deleteOrder`, `getOrderDeletePreview`, `purgeDeleteOrder`
- Status: `markOrderPaid`, `revertOrderPaid`, `markOrderShipped`, `revertOrderShipped`, `deliverOrder`, `revertOrderDelivered`
- Manifest/processing: `uploadManifest`, `getManifestRows`, `previewStandardize`, `processManifest`, `updateManifestPricing`, `matchProducts`, `createItems`, `checkInOrderItems`, `markOrderComplete`, `getProcessingWorkspace`, `getProcessingRowDetail`, `processingPrintAndCheckIn`, `processingPrintMultiple`, `processingDispute`, `processingAssignSharedProduct`, `processingCheckInTogether`, `processingBulkDisposition`, `processingPatchItem`, `aiCleanupRows`, `getAICleanupStatus`, `cancelAICleanup`
- Batch groups: `getBatchGroups`, `updateBatchGroup`, `processBatchGroup`, `checkInBatchGroup`, `detachBatchItem`
- Items: `getItems`, `updateItem`, `checkInItem`, `markItemReady`
- Public: `itemLookup(sku)` — no auth

---

## ItemScanHistory

Tracks public lookups and POS scans.

- **`item`** — FK
- **`scanned_at`** — auto
- **`ip_address`** — from request
- **`source`**: `public_lookup` or `pos_terminal`

---

## Retag v2 (historical)

The **March 2026** DB2→DB3 retag cutover used temporary models (`TempLegacyItem`, `RetagLog`), staging import (`import_db2_staging`), API routes under `/api/inventory/retag/`, and the **`RetagPage`** UI. That scaffolding was **removed** after cutover (inventory migration removing those models; see git history around **v2.10.0 cleanup**).

That scaffolding was **removed** after cutover. Do not treat the sections below as live API surface unless you are reading old commits. Retag COGS gaps on floor stock: [`.ai/reference/bookkeeping_recon.md`](../reference/bookkeeping_recon.md).

### Pricing Model Foundation Commands

Also in `apps/inventory/management/commands/` — scaffolded but not yet run:

| Command | Purpose |
|---|---|
| `import_historical_sold` | Import ~145K sold items from DB1+DB2 into DB3 `inventory_item` (status=`sold`) for ML training |
| `import_historical_transactions` | Import ~68K transactions from DB1+DB2 into `pos_historicaltransaction` for multi-generation revenue reporting |
| `train_price_model` | Train gradient-boosted price estimator on sold items; saves to `workspace/models/price_model.joblib` |
| `backfill_categories` | Retroactively classify all items into the `Category` taxonomy |

Run these when the pricing/ML initiative schedules them (legacy retag cutover is complete).

## Price coach at check-in (Dash Updates #89, 2026-11-10)

One line under the price in `ProcessingCheckInDialog` (`components/inventory/PriceCoach.tsx`), beside the recovery estimate. The recovery estimate speaks in percent of retail and suggests a band; the coach speaks in dollars and days from our own items and suggests nothing.

- Server: `apps/inventory/services/price_coach.py`, `GET /api/inventory/price-coach/?product=<id>&price=<typed>`. Switch: AppSetting `inventory_price_coach` (on by default; the row is made on first use, so there is no migration).
- Evidence, first level with 5 or more items: the same product; that plus the nearest products by meaning (stored vectors, similarity 0.75 and up, a bare index query); the same category and brand. Under 5 everywhere: "Not enough like this yet."
- Items that count: sold (`sold_for` above 0) and on the shelf 14 days or more (`price` above 0), put out in the last 365 days. Scrapped, lost, returned and not yet put out are left out. Days run from `checked_in_at` (`listed_at` when it is empty) to `sold_at`, or to today for an unsold item.
- The line: how many sold, the middle half of what they sold for, the median days, and what is still on the shelf after 90 days. The note: of items tagged at the typed price or more that can be judged (sold, or unsold 60 days or more), at least 3 and more than half unsold.
- It must never slow or break check-in: evidence is cached 5 minutes per product, the screen drops the call after 4 seconds, tries once, and shows nothing on any error or on an answer in a shape it does not know.
- Measured on the local copy of production (order 384, 400 products): median 18 ms, 95th percentile about 380 ms, about 400 ms at worst once warm.
