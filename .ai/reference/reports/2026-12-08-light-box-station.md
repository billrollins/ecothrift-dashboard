# Light box check-in station: thinking notes (2026-12-08)

Dash Update #264 (idea). Strategy talk with Bill; nothing built.

## The idea (Bill)

An item goes in a light box, Enter snaps a photo, and AI does four jobs: match it to the manifest line, check visible condition (adjust the Price if needed), check it in, and save the photo (online sales, inventory, POS check, dedupe by product). The sticker prints. A second person can sticker first in, first out.

## 1. MVP: what to try first

- Step 0, no build: photograph about 100 items from one truck with a phone on a stand, run them against that truck's manifest, and count how many match. This gives the real match rate and the real cost per item.
- Step 1: one station on one truck. Webcam over a white box, a Dash page, Enter snaps. The screen shows the AI's pick and the person confirms with Enter. The sticker prints.
- Left out of the first version: condition pricing, belt, more than one item at a time, auto-accept.
- Measures: match rate, seconds per item against today's check-in.

## 2. Physical equipment

- Frame: the whole item on plain white, its best face up (the box front with brand and model). A printed ruler strip or grid on the floor of the box gives size.
- Light: an LED light tent or two LED panels so there is no glare. A cube of about 32 inches fits most general merchandise. Furniture and other big items stay manual, or get a floor spot with a camera on a pole later.
- To Dash: a USB webcam on the station PC; the Dash page reads it through the browser, so there is no driver or new program. A USB barcode scanner and a USB foot pedal both act as a keyboard. Stickers go through the print server we already have.
- Later: a USB scale under the box (weight helps matching and online shipping).

## 3. How far to take it

- Stages: table and Enter, then a foot pedal, then a roller or short belt through a light tunnel where a photo-eye sensor fires the camera, with the sticker printer and a photo screen at the end.
- The belt does not need AI to drive it; a sensor does.
- A belt saves hand motion. The big gain is removing the lookup and typing. Build the belt only when the MVP numbers show handling is the slow part.

## 4. Cameras and resolution

- Start with one camera, looking down at an angle onto the front of the item.
- What matters is readable print (brand, model, UPC). A 4K webcam is enough. AI models shrink photos to roughly 1,500 to 2,500 pixels on the long side, so more than 4K only helps the saved photo.
- Add a second (side) camera only if the misses turn out to be hidden labels, or when condition checking starts.

## 5. Save data for training and tuning

- From the first photo, save: the photo, the lines the AI chose from, its pick and how sure it was, what the person finally chose, seconds taken, and the model and prompt version.
- That set lets us measure accuracy by category, try cheaper models without touching the floor, and later match repeat products from our own photos before any AI call.
- Storage is small: about 2 MB a photo.

## 6. Fast human corrections

- Screen: the AI's pick large, the next 3 or 4 as numbered tiles. Enter accepts, a number picks another, typing searches the truck's lines, one key means "not on the manifest".
- Every correction is saved as the right answer (it feeds section 5).
- On a two-person line the sticker person is the checker: the screen shows the photo beside each sticker, and one key sends a wrong one to a side bin.
- Start with a person confirming every item. Turn on auto-accept for the sure ones only after the numbers support it.

## 7. APIs and rough cost

- Barcode read: free, and exact. Those items need no AI call.
- Matching: a cheap, fast vision model first; only the unsure ones go up to Sonnet 5.5 (the ladder we already use).
- Rough estimate, not measured: about 1 cent an item on a cheap model, 3 to 5 cents on Sonnet. A 1,000-item truck is roughly $10 to $50, less with barcode hits. The 100-photo test gives the real number.

## 8. More than one item at once

- Same item times N is the easy win: photograph one, enter the count, print N stickers. It fits the Few/Deep pricing.
- Mixed items in one photo is possible but harder: clutter lowers accuracy and it is easy to put the wrong sticker on. If we do it, use a mat with numbered squares so each sticker names its square.
- First version: one item per photo.

## What makes it work, and the risks

- Match only against that truck's open lines (a pick from a few hundred lines, not "what is this").
- Nobody waits on the AI: Enter, pull the item, next. The sticker prints a few seconds later.
- Risk: a sticker on the wrong item when the line slips. The photo beside each sticker covers it.
- Risk: unsure matches. No sticker; the item goes to a side bin and is picked by hand later.
- Condition: one photo sees only visible damage (crushed box, opened, missing parts). It can nudge the Price; it cannot tell whether the item works. Customer copy never says an item was tested because of it.

## Open

- May light box photos go public (online sales)? Staff photos may not (rule of 11-19).
- Does Bill want the 100-photo test on the next truck?

## 9. How Dash controls it (Bill 12-08: "I would never want to have to upload")

- No client app and no upload. A Dash page opens the camera in the browser, snaps on Enter and sends the photo itself. Dash already does this for item photos and barcode scans (`CameraDialog`, the field barcode scanner).
- The same page works with a USB webcam on a PC or the back camera of a phone.
- Printing: the print server answers only on the PC the printer is plugged into (`127.0.0.1:8888`), so a phone cannot print by itself. Without changing the print server: the phone snaps, Dash checks the item in, and the station page open on the printer PC prints each new sticker with its photo beside it. That is also the two-person line.
- Phone as camera: better camera than a webcam, no new hardware, a Bluetooth button or keyboard is the Enter key. To confirm in the 100-photo test: photo quality from the browser on the phone we use.

## 10. The scanner is the trigger; yes or no resets (Bill 12-08)

- The barcode scanner acts as a keyboard, so the Dash page sees every scan. Scanning the item's barcode snaps the photo and gives an exact match in one move.
- No barcode on the item: scan a printed SNAP code taped to the table. Same tool, same motion.
- The screen shows the match. Yes (agree) prints the sticker and resets for the next item. No (disagree) prints nothing, the item goes to the side bin, and the page resets.
- Yes and No can be two printed codes on the table, so the scanner is the only tool in hand.
- With a phone as the camera, a Bluetooth scanner pairs to the phone as its keyboard.

## 11. Matching and Add Item by product vectors (Bill 12-08)

Bill's rules:
- No barcode: click No barcode on the screen.
- No find on the first try: scan more barcodes, or take more photos from other angles.
- Several photos per item when needed.
- It must also Add Item, by a truly robust method.
- Use product vectors: the AI writes a product vector string, we pull the similar products, and the AI reviews them and decides (1) is any of them correct, (2) which fields to add or update, (3) what kinds of info similar products want.
- Answer shape: `Match` (a number, or 0) and `Updates` (field JSON). With 0 match, Updates carries every field of the new product.

What Dash already has:
- A vector on every product (`apps/inventory/services/product_vectors.py`: pgvector, text built from the product standard's vector text, brand, title, category).
- Likely products for a row: codes first, then brand and title, then nearest by meaning (`product_find.py`).
- Add item with an AI draft from a title and a photo, and the new-product writer (`add_item.py`: `ai_draft`, `clean_up`, `_new_product`).
- Dedupe (`dedupe.py`).

The loop:
1. Photo(s) and any scanned codes go to the AI. It reads the codes and writes the vector text in the product standard's format.
2. Dash pulls candidates: exact code hits, then the nearest vectors. On a truck, that truck's open lines are searched first, then all products.
3. The AI sees the photos beside the numbered candidates and answers.
4. Match above 0: check in against that product, apply Updates. Match 0: Updates is the whole new product (Add Item).

Mainline's additions:
- A third answer field, `Need`: when the AI is not sure, it names what would settle it ("back label", "model plate", "barcode"). The screen asks for exactly that photo or scan, and the same question runs again with the extra evidence.
- Merge when in doubt (Bill's dedupe rule): the prompt prefers matching an existing product over making a new one.
- Updates fill blanks and fix clear errors. Every AI change is logged with before and after, so it can be undone.
- Bill's point 3 decides the fields: similar products show which details matter for this kind of item (a TV wants screen size, shoes want size), so Updates and Need follow them.
- Later: vectors of our own saved photos, so a product we have seen before matches without an AI call.

## 12. Meta Ray-Ban glasses (Bill asked 12-08; parked)

- Checked on the web 12-08. Meta Ray-Ban Display (the pair with a screen) can load a web page as a "web app" (developer preview since May 2026; the owner adds a URL in the Meta AI phone app with developer mode on).
- It is a small screen with swipe and wrist-band input, so it needs its own small page; a normal Dash page will not fit.
- Web apps on the glasses get no camera. The glasses' camera is open only to a phone app built with Meta's toolkit (a client app, still in preview).
- So today: the glasses cannot snap for a Dash page. A possible later use is showing the match with Yes or No in the lens while a phone or webcam takes the photo.
