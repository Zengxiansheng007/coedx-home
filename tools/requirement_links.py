"""Explicitly recheck one previously recorded public GitHub link without credentials."""
import argparse
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

if __package__:
    from . import requirement_index as ri
else:
    import requirement_index as ri


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check_link(repo, skill, url, *, opener=None):
    idx = ri.load_index(repo, skill)
    known = set()
    for item in idx["versions"]:
        if item["source"]["visibility"] == "public":
            known.add(item["source"]["url"])
        known.update(record["url"] for record in item["deliveries"])
        known.update(record["url"] for record in item.get("milestones", []))
    ri.require(url in known and ri.safe_public_link(url), "expected a recorded public GitHub link")
    request = Request(url, method="HEAD", headers={"User-Agent":"requirement-index-link-check/1"})
    opener = opener or build_opener(ProxyHandler({}), NoRedirect()).open
    status = "unverified"
    http_status = None
    try:
        with opener(request, timeout=8) as response:
            http_status = response.status
            if 200 <= http_status < 300:
                status = "reachable"
    except HTTPError as error:
        http_status = error.code
        error.close()
    except (OSError, HTTPException, URLError):
        pass
    with ri._lock(ri._root(repo, skill) / "references" / (ri.STEM + ".json")):
        idx = ri.load_index(repo, skill)
        idx.setdefault("link_checks", {})[url] = {
            "status":status, "http_status":http_status, "checked_at":datetime.now(timezone.utc).isoformat(timespec="seconds")}
        ri.save_index(repo, skill, idx)
    return status


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--skill", choices=ri.SOURCE_DIRS, required=True)
    p.add_argument("--url", required=True)
    a = p.parse_args()
    try:
        result = check_link(a.repo, a.skill, a.url)
    except (ValueError, OSError, KeyError):
        print("Link check could not be recorded.", file=sys.stderr)
        return 1
    print(result)
    return 0 if result == "reachable" else 2


if __name__ == "__main__":
    raise SystemExit(main())
