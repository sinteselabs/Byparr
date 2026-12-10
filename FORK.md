# sinteselabs/Byparr

Fork of [ThePhaseless/Byparr](https://github.com/ThePhaseless/Byparr) (GPL-3.0) used by Síntese Labs.

## What differs from upstream

- `POST /v1` accepts an optional `actions` list, run on the page after the challenge is solved:
  `{"type": "click" | "wait_for", "text": "...", "selector": "...", "timeout": 10}` and `{"type": "capture"}`.
  The response's `solution.captures` holds the HTML of every `capture`, in order.
  A failed action answers 422; an action timeout answers 408.
- Without `actions`, requests behave as upstream (the response only gains an empty `captures`).
- Code: `src/actions.py`, plus small hooks in `src/models.py` and `src/endpoints.py`; tests in `tests/actions_test.py`.

## Staying in sync

`.github/workflows/sync-upstream.yml` merges upstream `main` daily. A clean merge with green offline
tests is pushed and `docker-publish` builds `ghcr.io/sinteselabs/byparr` (it runs the full test stage
first). A conflict or red test opens an issue instead.
