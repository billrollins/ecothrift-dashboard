<!-- Last updated: 2026-12-08 (V2 phase 1: phone prints through a desk computer; first version: the 100-photo test, Dash Update #264) -->
# Light box

Bill's ask (2026-12-08): a light box check-in station. Step one is **the 100-photo test**: on real items from the
truck on the floor, measure how often a photo finds the right manifest line, how long an item takes, and what an item
costs. The design talk is `.ai/reference/reports/2026-12-08-light-box-station.md`.

App `apps/lightbox`, API `/api/lightbox/`, page **Processing > In progress > Light box** (`/processing/light-box`).
Every staff login. The order under test is `WLMRT-ORC-KLRT` (AppSetting `lightbox_order_number` names another;
`?order=<id>` on the page overrides both).

**Since V2 (phase 1), Print checks one unit in** at the line's price and prints its price tag (below). Nothing else
changes: no product edits, and the AI's `updates` are recorded only.

## The flow

One item under the camera at a time (a phone in hand since V2). The page runs the camera itself (no upload, no app).
Every step shows in the steps box (codes, read, compared, pick, answer, checked in, printing / printed).

1. **Hold to scan**: codes are read only while the button is held; letting go sends them (the frame from the first
   code is kept). **Or Take photo** asks the AI with a photo. (V1 started an item by itself on any code in view.)
2. A code that is on a line of this truck picks that line at once (no AI, about a second). The same photo is then
   asked **alone** in the background (codes hidden), so the photo-only rate is measured on barcode items too.
3. Else the AI loop: codes are looked up on file and outside, the AI **reads** the photos (title, brand, model, the
   product vector text, every code it can read, sealed box / open box / loose), Dash pulls the candidates, the AI
   **decides**: `match` (a number or 0), `need` (the one thing that would settle it), `updates`.
4. **Print $X** says yes and prints; **Not it** (or Choose line, any time) opens "Which one is it?": the AI's other
   candidates, a search of the truck's lines, and Not on the manifest. The answer can change until Print.
5. **Print** checks in one unit of the line (`processing_row_check_in`, quantity 1, the line's condition and price;
   a flagged retail asks first, as Processing does) and queues the tag for the printer the phone picked. **Next item**
   clears. **Start over** leaves the item out of the numbers until a unit is checked in.
   Safe by design: the item's row is locked while Print runs; the phone sends a key per tap and the same key again (a
   double tap, a retry after a lost connection) gets the same job; a tag still on its way is never queued twice; the
   desk takes each job once. Every unit made this way is linked from its `LightBoxItem.inventory_item` (list them with
   `Item.objects.filter(lightbox_items__isnull=False)`; who and when are `checked_in_by` / `checked_in_at`) and gets an
   item history note "Checked in by the light box (item N, ...)". Print for phones is off on every computer until
   someone turns it on there; a tag no desk takes in 2 minutes fails, the phone says so, and it never prints later.
   Load: every open Dash tab on a computer with it on asks every 2 seconds (fine for one or two desks; more desks or
   many tabs each add one small request every 2 seconds).
6. Holding again or another photo on an open item adds to it and asks again.

A code of the item just answered must leave the camera for 1.5 seconds before it starts a new item, so the item still
on the table is not asked twice, and a second unit of the same product still is.

## Where a code is looked for (`services/codes.py`)

In order: this truck's lines (UPC, item number and other identifiers, model number), every product on file (with
the barcodes of products merged into another), every past manifest line, then **an outside list**: UPCitemdb's free
plan. No key. 100 lookups a day and 6 a minute for our server's address. Only the barcode's digits are sent. An
answer is kept 30 days (a miss 7). Switch: AppSetting `lightbox_outside_upc_lookup` (on unless set false). Its
free-plan terms for business use are not confirmed.

Barcodes compare without leading zeros, and one that only lacks the other's check digit is the same code. A box's
QR to a web page is not a code. When two codes point at different lines, the first one scanned wins.

## Candidates (`services/candidates.py`)

This truck's open lines first, then products on file. A line embeds its preprocessing standard (`vector text |
category | subcategory`, the shape a standardized product embeds), with the same model as the product vectors
(`bge-small`); the line vectors are kept in the web process after first use (about 9 seconds once per process, which
the page's first call starts in the background). Lines sharing the most telling words are added, and stand in alone
when the embedding model cannot load. A line or product carrying a scanned or read code comes first, marked "same
code". At most 16.

## AI (Settings > AI)

| Purpose | Job | Model |
|------|------|------|
| `LIGHTBOX_MATCH` | read the photos, then pick the candidate | Haiku 5.5, thinking off |
| `LIGHTBOX_CHECK` | decide again when the first answer is unsure (low confidence, or a need) | Sonnet 5.5, medium |

Not the Fast tier's Spark Contributor: timed on this read on 2026-12-08 it took 13 to 22 seconds a call where Haiku
took 5 to 7. Measured that day on drawn test photos: about 5 seconds of AI wait and $0.001 an item; a second look
adds about 2 seconds and $0.012. The dedupe rule is in the decide prompt: prefer a candidate over 0.
`PROMPT_VERSION` (`lb-2` since V2: a box, package or part is an item) is saved on every try.

The AI answer comes back in a background thread and the page asks for the item until the pick is there: a request
never waits on the AI.

## What is stored

| Model | What |
|------|------|
| `LightBoxItem` | one item put under the camera: its photos, codes, the pick shown, the need, the verdict and the right answer, the outcome (`first_try`, `after_extra`, `wrong`), whether the right answer was among the candidates, whether the photo alone was right, seconds, cost |
| `PrintStation` | a desk computer with Print for phones on: key, name phones see, its label printer, ready, last seen (online = seen in the last 30 s) |
| `PrintJob` | one tag sent from a phone: station, light box item, item ids, the label data, queued / sent / printed / failed (taken and not printed in 90 s, or never taken in 2 min, fails) |
| `LightBoxTry` | one question about it (`code`, `ai`, or `blind` for the photo-alone question): codes given and read, the vector text, the read, the lookups, the candidates, the answer, the models and calls, tokens, cost, AI milliseconds |

Two lines are the same answer when they share a code, a product or a title and brand: a truck lists one product on
several lines.

## Photos (`services/photos.py`)

Private storage under `lightbox/<order>/`, signed links on this page only. Bill allowed light box photos for online
sales on 2026-12-08; nothing public is built yet, so they stay private.
Each photo: the frame at 2,048 px on the long side, a 480 px thumbnail, and for a **front** photo the **standard
square** (1,600 x 1,600, the item centred on white with an 8% margin, cut by finding the item against the
background; the centre square when it cannot). The AI reads a 1,536 px copy, the front photo first, 4 photos at
most. An item keeps 8 photos.

## Results (the page's Results tab, `services/results.py`)

Items, right first try, right after more, wrong, seconds per item (first photo or code to the answer; the median),
cost per item (without the photo-alone question, which only the test asks); the same split by code and by photo,
and the photo alone; item to item, the AI wait, how many asked
for more, went to a second look, were not on the manifest, were wrong with the right line on the list, were started
over; then the latest items.

## Bill's first test (prod, 2026-12-08, v2.358.0)

3 items, 3 right on the first pick. "It works well, but the UI doesn't leave a lot for human control or feedback."
What the rows show:

- Item 1 (a cast iron Dutch oven): Haiku answered "no item in the photo" on both photos (and on the photo-alone
  question); the barcode then found the line. 77 seconds, most of it the dead end. A read that says "no item" must
  never end the question: V2 goes on to the candidates.
- Items 2 and 3 by photo: both went to the second look (Sonnet), about 10 to 16 seconds wall and $0.013 each.
  22 and 35 seconds an item.

## V2: phone in hand, a price that prints (Bill, 2026-12-08, "run with this")

A processing associate (PA) holds a phone signed in to Dash. The priorities, in order:

1. **A price tag that matches the item prints at once.**
2. **The item is tied to the right line or product.** That can be corrected later: when the line is decided again
   (say it thought line 9, and later a better item is line 9 and this one is line 8), the item moves without a new
   tag. Disputes and truck-level attribution are done afterwards.

Only when a correction changes what the tag says (a different product title or price) does it need a new tag, and
that is a task for the PA: the new tag prints, and the phone says "put this tag on the item that went out at
DATE/TIME; it should be on the shelf here", answered **Done** or **Could not find**.

How it prints: the phone picks a printer by name. The printer stays on a desk computer's print server, and that
computer, with Dash open and **Print for phones** on (Settings > Printing, kept on that computer), prints what phones
send. Dash holds the job until the desk takes it. Bluetooth from the phone is out: a browser reaches Bluetooth only
on Android Chrome, never on an iPhone, and the store's label printers run through Windows drivers.

The controls: **Hold to scan** (the camera reads codes only while it is held) and **Take photo** (the AI guesses).
Every step shows on the page: the codes heard and where each was found, what the AI read, the pick with its line
and price, then **Print** (check in one unit at the line's price and send the tag) or **Not it** (choose the line).

**Phase 1 (built 2026-12-08 for Mainline to ship):** Print for phones, the hold-to-scan and take-photo controls, the
steps on screen, Print (one unit, the line's price; a flagged retail asks first), Not it, no dead end on "no item".

**Phase 2 (planned, not built):** the retag task (Done / Could not find); moving an item to another line from a
later decision, with no new tag when the title and price stay; a list of what moved for disputes.

## Not built (each waits for Bill's yes)

Add item from `updates`, tagging a photo as product photo or actual item, a keep-and-delete plan for the photos, a
turntable or more cameras, public use of the front photo (allowed by Bill 12-08, nothing built).
