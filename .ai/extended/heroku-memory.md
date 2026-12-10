<!-- Last updated: 2026-12-10 (#283 web memory: the embedding model) -->
# Heroku memory (web dyno)

The web dyno is Standard-2X (1 GB): the gunicorn master plus 2 workers x 8 threads (`Procfile`). Runtime metrics are on: every ~20 s the log carries `source=web.1 ... sample#memory_total= ... memory_rss= ... memory_swap=`, and `Error R14` when over the limit. Over the limit, rss stays near 950 MB and the rest goes to swap: no errors, only slow pages. Read it with `heroku logs -n 1500 -a ecothrift-dashboard` (about 15 minutes).

## What grew it (Dash row #283, 2026-12-10)

- **The product-embedding model (fastembed / ONNX, `product_vectors._model`)** loads inside each web worker on first use (a check-in that gives a product its standard, product suggest once loaded, the light box, match candidates, prep steps Match products): about 125 MB per worker, kept for the worker's life. In production a check-in was followed by +202 MB in one reading (12-10, 12:21 PM).
- **ONNX's own memory pool kept its largest batch forever.** On a PC, one 800-line embed at batch 256 took a process from 214 to 1,166 MB for good; with the pool off, 228 MB.
- Since #283: pool off (`enable_cpu_mem_arena=False`), batches of 32 (`EMBED_BATCH`), 4 ONNX threads (`ONNX_THREADS`), one copy per process (prep steps share it; a lock stops two cold threads loading two), still loaded on first use, not at boot.
- Ordinary pages are small: a full-truck processing workspace (1,620 lines, 492 KB) peaks at about 4 MB of Python objects; 24 of them on 8 threads left a process about 30 MB bigger (the allocator keeps freed memory per thread; `MALLOC_ARENA_MAX=2` trims that part).
- `--max-requests 2000` does recycle gthread workers (gunicorn 26 counts each HTTP/1 request), but at about 22 requests a minute per worker that is every 90 minutes or so.

## Whole-truck embeds and the 30-second router limit

An 800-line embed takes about 22 to 29 s on the 16-thread dev PC (old settings: 28 s); a dyno is slower. Inside a web request: prep steps **Match products** (`POST /api/prep-steps/orders/<id>/rule/`) and **Regenerate match candidates** (`generate_match_candidates_for_order` from the preprocessing view). In background threads: light box warm-up and tries, AI cleanup completion.
