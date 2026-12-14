"""Delete published posts (Instagram media + Facebook Page post/video) listed in a file, and
mark them 'deleted' in state/published.json. Only ever touches the post ids in the list.

python tools/delete_posts.py plans/delete_list.txt [--dry-run]
"""
import json
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from autopilot.platforms import facebook  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
V = os.environ.get("GRAPH_API_VERSION") or "v22.0"
G = f"https://graph.facebook.com/{V}"


ONLY = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")), "")


def main():
    dry = "--dry-run" in sys.argv
    ids = [l.strip() for l in Path(sys.argv[1]).read_text().splitlines() if l.strip() and not l.startswith("#")]
    state_f = ROOT / "state/published.json"
    state = json.loads(state_f.read_text())
    pages = {}
    ok = fail = 0
    for pid in ids:
        brand = pid.split("/")[0].upper()
        for plat in [x for x in ("instagram", "facebook") if not ONLY or x == ONLY]:
            k = f"{pid}::{plat}"
            e = state.get(k)
            if not e or e.get("status") != "published" or not e.get("remote_id"):
                print(f"skip  {k} ({(e or {}).get('status')})")
                continue
            if dry:
                print(f"would delete {k} {e['remote_id']} {e.get('url')}")
                continue
            if plat == "instagram":
                tok = os.environ[f"{brand}_IG_TOKEN"]
            else:
                page = os.environ[f"{brand}_FB_PAGE_ID"]
                if page not in pages:
                    pages[page] = facebook.page_token(page)
                tok = pages[page]
            r = requests.delete(f"{G}/{e['remote_id']}", params={"access_token": tok}, timeout=60)
            if plat == "instagram" and not r.ok:  # fall back to the Page token, then the system user token
                page = os.environ[f"{brand}_FB_PAGE_ID"]
                if page not in pages:
                    pages[page] = facebook.page_token(page)
                for alt in (pages[page], os.environ.get("META_SYSTEM_TOKEN", "")):
                    if not alt:
                        continue
                    r2 = requests.delete(f"{G}/{e['remote_id']}", params={"access_token": alt}, timeout=60)
                    print(f"      retry with other key: HTTP {r2.status_code} {r2.text[:160]}")
                    if r2.ok:
                        r = r2
                        break
            try:
                body = r.json()
            except Exception:
                body = {"raw": r.text[:200]}
            if r.ok and (body.get("success") is True or body == {} or body.get("success") is None and "error" not in body):
                e["status"] = "deleted"
                ok += 1
                print(f"OK    {k} deleted")
            else:
                fail += 1
                print(f"FAIL  {k} HTTP {r.status_code} {str(body.get('error', body))[:200]}")
    if not dry:
        state_f.write_text(json.dumps(state, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"deleted {ok}, failed {fail}")


if __name__ == "__main__":
    main()
