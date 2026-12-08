# Inventory pipeline: one loop from need to sale (2026-12-08)

Bill asked (12-08): with automation going toward Check Auctions, Load Won orders, Pre-Processing, and Processing manifest match and Price set, what is a completely thought-through pipeline that gets the inventory we need, when we need it, for a good price? Where do people stay in the loop? Is it optimized to the right level? What are the steps to set it up?

Strategy notes by Mainline. Nothing here is built unless a Dash row says so.

## Numbers behind the answer (prod, read-only, 12-08)

- On the shelf by Dash: about 35,800 items. Register lines sold: about 1,530 a week (19,680 in 90 days). That is about 5 months of stock at today's pace. #248 found 64% of the floor already holds 50% or more ThriftBucks (old stock).
- Processing: 29,517 items made in 90 days, about 2,300 a week. All carry their order; 82% (24,255) link to a manifest line.
- Sales in 90 days: $189,909 on 19,680 lines, about $14,400 a week. 96% of lines (97% of dollars) link to an item.
- Orders entered in Dash since 10-01: 10 orders, $48,067 (weeks of 10-12 $21,663; 11-02 $11,633; 11-16 $14,771). That is about $4,800 a week against Bill's $20,000 a week. Either orders are missing from Dash (the two Costco wins of 12-08 are not in yet) or buying is well under target.
- Buy Check's backtest on 6 past trucks: the bid math reads 3 to 20 points under what the trucks really did.

## The pipeline: a loop of nine steps

0. **Need.** By Type: on shelf, age, sold per week, weeks of cover, target cover. Plus trucks waiting, processing pace, the weekly budget. Output: a want list with quantities and dates. This is what makes it "what we need, when we need it".
1. **Find.** Every live lot, cut by code (seller, category, size, freight, close time), then the manifest matched to our own sales. Output: a board sorted by close time with one max bid and profit dollars per lot. (Buy Check #263: board, collect, manifest check, backtest, bid log.)
2. **Bid.** Bill places one max per lot.
3. **Order.** Won orders become orders in Dash with cost, fees, freight and manifest. (Load B-Stock orders #269.) Freight is booked to a delivery date.
4. **Preprocess.** Before the truck arrives: manifest to standard data, lines matched to products, first Price by Type and Few/Deep. (#242, #257.)
5. **Receive.** Pallet count against the paperwork, damage photos, which pallets go first (by the want list).
6. **Check in.** Item under the camera: match to its line, condition, check-in, sticker. (Light box #264.)
7. **Floor and price path.** Never marked down: ThriftBucks build by Type, then THE BINS at about 90 days. (#248.)
8. **Close out and learn.** Per truck at 90 days: recovery (sold plus half of what is left), days to sell, missing and damaged, disputes, real freight. These rates go back to steps 0 and 1.

## Where people stay

- **Bill, money and steering:** approves the want list and the week's budget; places the bids; pays and books freight; sends disputes; reads one weekly page and moves the levers (starting Price by Type, ThriftBucks build rate, budget).
- **Staff, hands and eyes:** exceptions in preprocessing; the receiving count and damage photos; handling at the light box, Yes or No, and what a photo cannot see (does it work, is it complete, may we sell it).
- **Automatic:** searching and cutting lots, manifest math, order entry, line matching, first Price, stickers, the price path, close-out math.

## Is it optimized to the right level?

- **The stations: yes.** AI proposes, a person confirms, money decisions stay with Bill, each piece has a switch.
- **The flow: not yet.** Three gaps:
  1. No standing Need. The want list is worked out by hand each Buy Check. With about 5 months of stock and most of it old, the problem is the right mix, not more volume.
  2. The loop is not closed. Truck results do not flow back into the bid rates by themselves, so bids run on floors.
  3. Pace. Buying in Dash runs about a quarter of the target, so the front of the pipeline is the constraint. A faster station at the back (belt, turntable, camera array) adds no sales until the right stock is coming in.
- **Not worth automating:** the bid itself (money and his B-Stock account), and physical handling.

## Steps to set it up (a sequence; each ships alone)

1. Finish what is in flight: Load B-Stock orders (#269) so every won order is in Dash the same day; the light box test numbers (#264); Type and Few/Deep pricing on for the next truck (#257); the Final tab on the next truck (#242).
2. The Need board: cover by Type and a want list with quantities. Buy Check reads it.
3. Close-out: a truck closes itself at 90 days; real recovery by seller and category, and real freight (#265), feed the board.
4. One weekly page for Bill: bought against $20,000, cover by Type, trucks waiting, profit per closed truck.
5. Then speed up stations by the measured bottleneck: light box check-in and stickers, scanner trigger, Add Item. Belt or turntable last.
