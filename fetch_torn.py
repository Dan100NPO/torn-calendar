#!/usr/bin/env python3
"""Fetches Torn calendar + faction Ranked Wars into torn_data.json.
Needs TORN_API_KEY in the environment (a GitHub Actions secret). Read-only GET requests to api.torn.com only."""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

KEY = os.environ.get("TORN_API_KEY") or sys.exit("TORN_API_KEY is not set")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "torn_data.json")

def g(path):
    url = "https://api.torn.com" + path + ("&" if "?" in path else "?") + "key=" + KEY
    req = urllib.request.Request(url, headers={"User-Agent": "torn-calendar (GitHub Actions)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.load(r)
    if "error" in j:
        sys.exit(f"{path}: Torn API error {j['error']}")
    return j

pick = lambda e: {k: e.get(k) for k in ("title", "description", "start", "end")}
def fw(w):
    return {"id": w.get("id", w.get("war_id")), "war_id": w.get("war_id"), "start": w.get("start"), "end": w.get("end"),
            "target": w.get("target"), "winner": w.get("winner"),
            "factions": [{"id": f.get("id"), "name": f.get("name"), "score": f.get("score")} for f in w.get("factions") or []]}

paths = ["/v2/torn/calendar", "/v2/faction/wars", "/v2/faction/rankedwars?limit=5", "/v2/faction/basic"]
with ThreadPoolExecutor(4) as ex:
    cal, wars, rw, basic = ex.map(g, paths)

data = {
    "faction": {"id": basic["basic"]["id"], "name": basic["basic"]["name"]},
    "calendar": {k: [pick(e) for e in cal["calendar"][k]] for k in ("events", "competitions")},
    "rankedwars": [fw(w) for w in rw["rankedwars"]],
    "current_ranked": fw(wars["wars"]["ranked"]) if wars["wars"].get("ranked") else None,
}
with open(OUT, "w") as f:
    json.dump(data, f, indent=1, ensure_ascii=False)
print(f"Fetched {len(data['calendar']['events'])} events, {len(data['rankedwars'])} recent wars, "
      f"current war: {'yes' if data['current_ranked'] else 'none'}")
