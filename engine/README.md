# Fiscal engine API on Vercel

The repository's FastAPI app (`api.py`) with only the scoring engine's
dependencies, deployed as one Vercel Python function (tools plan FPC-4,
decision F1(b)).

Vercel project settings:

- Root Directory: `engine`; "Include files outside the Root Directory" on (the default).
- Framework preset: FastAPI. `pyproject.toml` lists the dependencies and the build step.
- Ignored build step: `engine/vercel.json` runs `scripts/vercel_ignored_build.sh engine`, so a push builds the engine only when `engine/`, `api.py`, `fiscal_model/` or `classroom/` changed, and only on `main`. The site (`web/vercel.json`) does the same for `web/` and `site_data/`.
- The build step (`engine/build.py`) copies those in, with the exported proposals in `site_data/presets/`, which Ask's search reads beside its own notes.
- Environment variables:
  - `FISCAL_API_KEYS`: `site:<secret>`, the key the Next.js site sends.
  - `ANTHROPIC_API_KEY`: only if Ask runs here.
  - `FRED_API_KEY`: optional; the bundled seed is used without it.
  - `ASSISTANT_USAGE_DB=/tmp/assistant_usage.db`: the bundle is read-only.

Known limits:

- The first request after idle waits a few seconds, while the engine loads its data
  and works out the comparisons that belong to the answer. After that, a preset
  scores in about 0.2 seconds.
- The request rate limit is kept in memory, so each running instance keeps its
  own count. Ask's daily cost cap is counted per instance too, in SQLite under
  `/tmp`, unless a shared Redis store is set (`UPSTASH_REDIS_REST_URL` and
  `UPSTASH_REDIS_REST_TOKEN`, or Vercel's `KV_REST_API_URL` and
  `KV_REST_API_TOKEN`). Without that store Ask refuses every paid call here,
  because a count per instance is not a ceiling at all under load
  (`ASSISTANT_ALLOW_LOCAL_LEDGER=1` overrides, for a deliberate test).

Check locally from the repository root:

    python engine/build.py && python -c "import sys; sys.path.insert(0, 'engine'); import index"
