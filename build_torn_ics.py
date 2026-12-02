#!/usr/bin/env python3
"""Builds torn.ics from torn_data.json (compact Torn API dump). Run: python3 build_torn_ics.py"""
import json, os, re, sys, time
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
MEL = ZoneInfo("Australia/Melbourne")

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "torn_data.json")
OUT = os.path.join(HERE, "torn.ics")
YEAR = 365 * 86400

def ics_dt(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y%m%dT%H%M%SZ")

def esc(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

def fold(line):
    b = line.encode("utf-8")
    if len(b) <= 75:
        return line
    out, cur = [], b""
    for ch in line:
        e = ch.encode("utf-8")
        if len(cur) + len(e) > (75 if not out else 74):
            out.append(cur.decode("utf-8")); cur = b""
        cur += e
    out.append(cur.decode("utf-8"))
    return "\r\n ".join(out)

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def vevent(uid, first_day, last_day, summary, desc, alarm_at=None, stamp=0):
    """All-day event covering first_day..last_day inclusive (date objects)."""
    if last_day < first_day:
        last_day = first_day
    lines = ["BEGIN:VEVENT", f"UID:{uid}@torn-calendar", f"DTSTAMP:{ics_dt(stamp)}",
             f"DTSTART;VALUE=DATE:{first_day.strftime('%Y%m%d')}",
             f"DTEND;VALUE=DATE:{(last_day + timedelta(days=1)).strftime('%Y%m%d')}",
             f"SUMMARY:{esc(summary)}", f"DESCRIPTION:{esc(desc)}", "TRANSP:TRANSPARENT"]
    if alarm_at:
        lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc(summary)}",
                  f"TRIGGER;VALUE=DATE-TIME:{ics_dt(alarm_at)}", "END:VALARM"]
    lines.append("END:VEVENT")
    return lines

def utc_day(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).date()

def mel(ts):
    return datetime.fromtimestamp(int(ts), MEL)

def main():
    with open(SRC) as f:
        d = json.load(f)  # fails loudly if the dump is truncated
    for key in ("calendar", "rankedwars", "faction"):
        if key not in d:
            sys.exit(f"torn_data.json missing '{key}' - not overwriting torn.ics")
    my_id = d["faction"]["id"]
    events = []

    for kind in ("events", "competitions"):
        for e in d["calendar"].get(kind, []):
            start, end = int(e["start"]), int(e["end"])
            while end < start:  # Torn rolls start to the next occurrence but not end
                end += YEAR
            label = "Competition" if kind == "competitions" else "Event"
            events.append(vevent(f"torn-{kind}-{slug(e['title'])}-{datetime.fromtimestamp(start, timezone.utc).year}",
                                 utc_day(start), utc_day(end - 1), f"Torn: {e['title']}", stamp=start, desc=
                                 f"{label}: {e.get('description','')}\nStarts {mel(start).strftime('%a %d %b, %I:%M%p').replace(' 0',' ')} Melbourne time."))

    hist_path = os.path.join(HERE, "rw_history.json")
    try:
        with open(hist_path) as f:
            hist = {int(k): v for k, v in json.load(f).items()}
    except (FileNotFoundError, ValueError):
        hist = {}
    for w in d["rankedwars"]:
        hist[int(w["id"])] = w
    with open(hist_path, "w") as f:
        json.dump({str(k): v for k, v in sorted(hist.items(), reverse=True)}, f, indent=1)
    wars = dict(hist)
    if d.get("current_ranked"):
        cw = d["current_ranked"]
        wars[cw.get("war_id") or cw.get("id")] = {**cw, "id": cw.get("war_id") or cw.get("id")}
    now = time.time()
    for wid, w in wars.items():
        facs = w.get("factions", [])
        opp = next((f for f in facs if f.get("id") != my_id), {})
        mine = next((f for f in facs if f.get("id") == my_id), {})
        start = int(w["start"])
        st = mel(start)
        when = st.strftime('%I:%M%p').lstrip('0').lower()
        ended = w.get("end")
        if ended:
            last = mel(int(ended)).date()
            res = "Won" if w.get("winner") == my_id else "Lost"
            desc = f"{res} {mine.get('score','?')} - {opp.get('score','?')} vs {opp.get('name','opponent')}. Started {st.strftime('%a %d %b')} {when} Melbourne time."
            alarm = None
        else:
            last = st.date()
            desc = f"Ranked War vs {opp.get('name','opponent')} starts {st.strftime('%a %d %b')} at {when} Melbourne time. Target: {w.get('target','?')}."
            alarm = start - 1800 if start > now else None
        events.append(vevent(f"torn-rw-{wid}", st.date(), st.date(),
                             f"⚔️ RW vs {opp.get('name','opponent')} ({when})", desc, alarm, stamp=start))

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Torn Calendar//EN", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:Torn", "X-WR-CALDESC:Torn official events + Happy Vegemites Ranked Wars",
             "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]
    for ev in events:
        lines += ev
    lines.append("END:VCALENDAR")
    tmp = OUT + ".tmp"
    with open(tmp, "w", newline="") as f:
        f.write("\r\n".join(fold(l) for l in lines) + "\r\n")
    os.replace(tmp, OUT)
    print(f"Wrote {len(events)} events to torn.ics")

main()
