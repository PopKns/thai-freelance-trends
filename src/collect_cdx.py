"""
Collect Fastwork gig-page capture history from the Wayback Machine (CDX API).

Why this exists: Fastwork's own gig data carries NO creation/published date
(verified — the page JSON only has snapshot/stats/user, no timestamp). So a
single live snapshot can't tell you how the market changed over time. The
Internet Archive can: it has ~96k captures of `/user/<name>/<slug>-<id>` gig
pages spanning 2019–2026. We pull each gig URL with the timestamp of its
*first* capture (a proxy for "this gig was visible by then" — NOT its exact
creation date; see README §Methodology & caveats).

Output: data/cdx_user.jsonl  (one [original, timestamp, statuscode] row per gig URL)

Run:  python src/collect_cdx.py --limit 5000   # quick sample
      python src/collect_cdx.py                 # full crawl (paginated via resumeKey)
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

DEFAULT_CFG = {
    "cdx_endpoint": "http://web.archive.org/cdx/search/cdx",
    "target_prefix": "fastwork.co/user",
    "user_agent": "thai-freelance-trends/0.1 (research portfolio; contact: pop.kns@gmail.com)",
    "rate_limit_seconds": 1.0,
    "page_size": 20000,
}


def load_cfg() -> dict:
    cfg = dict(DEFAULT_CFG)
    f = ROOT / "config.json"
    if f.exists():
        cfg.update(json.loads(f.read_text()))
    return cfg


def parse_page(rows: list) -> tuple[list, str | None]:
    """Split a CDX JSON response into (data_rows, resume_key).

    CDX with showResumeKey appends a blank row then a [resumeKey] row.
    """
    if not rows:
        return [], None
    data = rows[1:] if rows[0] and rows[0][0] == "original" else rows
    resume = None
    if len(data) >= 2 and data[-2] == []:
        resume = data[-1][0]
        data = data[:-2]
    return data, resume


def fetch_page(client: httpx.Client, cfg: dict, resume_key: str | None = None):
    params = {
        "url": cfg["target_prefix"],
        "matchType": "prefix",
        "output": "json",
        "fl": "original,timestamp,statuscode",
        "collapse": "urlkey",  # one row per unique gig URL = its earliest capture
        "limit": cfg["page_size"],
        "showResumeKey": "true",
    }
    if resume_key:
        params["resumeKey"] = resume_key
    r = client.get(cfg["cdx_endpoint"], params=params, timeout=120)
    r.raise_for_status()
    return parse_page(r.json())


def collect(limit: int | None = None) -> int:
    cfg = load_cfg()
    DATA.mkdir(parents=True, exist_ok=True)
    out = DATA / "cdx_user.jsonl"
    headers = {"User-Agent": cfg["user_agent"]}
    seen = 0
    with httpx.Client(headers=headers, follow_redirects=True) as client, out.open("w") as fh:
        resume = None
        while True:
            data, resume = fetch_page(client, cfg, resume)
            for row in data:
                fh.write(json.dumps(row) + "\n")
            seen += len(data)
            print(f"[info] fetched {seen} gig URLs", flush=True)
            if limit and seen >= limit:
                break
            if not resume:
                break
            time.sleep(cfg["rate_limit_seconds"])
    print(f"[done] wrote {seen} rows -> {out.relative_to(ROOT)}")
    return seen


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="stop after ~N URLs (sampling)")
    collect(ap.parse_args().limit)
