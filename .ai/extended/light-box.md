<!-- Last updated: 2026-12-08 (first version: the 100-photo test, Dash Update #264) -->
# Light box

Bill's ask (2026-12-08): a light box check-in station. Step one is **the 100-photo test**: on real items from the
truck on the floor, measure how often a photo finds the right manifest line, how long an item takes, and what an item
costs. The design talk is `.ai/reference/reports/2026-12-08-light-box-station.md`.

App `apps/lightbox`, API `/api/lightbox/`, page **Processing > In progress > Light box** (`/processing/light-box`).
Every staff login. The order under test is `WLMRT-ORC-KLRT` (AppSetting `lightbox_order_number` names another;
`?order=<id>` on the page overrides both).

**Step one checks nothing in.** No item is made, no sticker prints, no product changes. The AI's `updates` are
recorded only.

## The flow

One item under the camera at a time, on a white background. The page runs the camera itself (no upload, no app).

1. **A barcode in view** starts the item by itself: the frame is kept and the code is looked up. **Or Process** takes
   the front photo. Codes the camera read in the last moment go along with a photo.
2. A code that is on a line of this truck picks that line at once (no AI, about a second). The same photo is then
   asked **alone** in the background (codes hidden), so the photo-only rate is measured on barcode items too.
3. Else the AI loop: codes are looked up on file and outside, the AI **reads** the photos (title, brand, model, the
   product vector text, every code it can read, sealed box / open box / loose), Dash pulls the candidates, the AI
   **decides**: `match` (a number or 0), `need` (the one thing that would settle it), `updates`.
4. The person says **Yes** or **No**. No opens "Which one is it?": the AI's other candidates, a search of the
   truck's lines, and Not on the manifest. Then the page is ready for the next item.
5. **Add photo** (turn the item) and **Scan codes** (the camera gathers every code as the item turns; Done sends
   them) ask again with more. **Start over** leaves the item out of the numbers.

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
`PROMPT_VERSION` (`lb-1`) is saved on every try.

The AI answer comes back in a background thread and the page asks for the item until the pick is there: a request
never waits on the AI.

## What is stored

| Model | What |
|------|------|
| `LightBoxItem` | one item put under the camera: its photos, codes, the pick shown, the need, the verdict and the right answer, the outcome (`first_try`, `after_extra`, `wrong`), whether the right answer was among the candidates, whether the photo alone was right, seconds, cost |
| `LightBoxTry` | one question about it (`code`, `ai`, or `blind` for the photo-alone question): codes given and read, the vector text, the read, the lookups, the candidates, the answer, the models and calls, tokens, cost, AI milliseconds |

Two lines are the same answer when they share a code, a product or a title and brand: a truck lists one product on
several lines.

## Photos (`services/photos.py`)

Staff photos: private storage under `lightbox/<order>/`, signed links on this page only, never public, never reused.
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

## Not built (each waits for Bill's yes after the test)

Check-in from the pick, stickers from the printer PC, the scanner as the trigger, Add item from `updates`, tagging a
photo as product photo or actual item, a keep-and-delete plan for the photos, a turntable or more cameras, public
use of the front photo.
