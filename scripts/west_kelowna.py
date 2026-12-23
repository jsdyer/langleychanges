"""Retrieve every feature of West Kelowna's current and recently closed permit layer."""
from collections import defaultdict
from datetime import date, datetime, timezone
import gzip
import json
import os
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
LAYER = "https://gis.westkelownacity.ca/arcgis/rest/services/Public/BuildingPermits/FeatureServer/0"
FIELDS = ("WKFileNo", "Status", "Type", "WorkClass", "dateEntered", "dateFinalled", "dateExpiration")


def request(**params):
    url = LAYER + "/query?" + urlencode({"f":"json", **params})
    query = Request(url, headers={"User-Agent": "CoolCode public-data explorer; https://coolcode.ca/"})
    # Retry this one read, keeping the same IDs, within the old 90s timeout allowance.
    for attempt in range(2):
        try:
            with urlopen(query, timeout=44) as response:
                body = json.load(response)
            break
        except (TimeoutError, ConnectionError, URLError) as exc:
            if attempt:
                raise
            if isinstance(exc, HTTPError):
                if exc.code not in (408, 500, 502, 503, 504) or exc.headers.get("Retry-After"):
                    raise
            elif not isinstance(getattr(exc, "reason", exc), (TimeoutError, ConnectionError)):
                raise
            time.sleep(2)
    if "error" in body or body.get("exceededTransferLimit"):
        raise ValueError("Incomplete West Kelowna response")
    return body


def summarize(records):
    files = defaultdict(dict)
    for entry in records:
        file_id, status, kind, work, *dates = [entry[k] for k in FIELDS]
        if not file_id:
            continue  # Anonymous features are counted separately, never merged into a file.
        dates = [date.fromisoformat(d.replace("/", "-")).isoformat() if d else None for d in dates]
        variant = (status, kind, work, *dates)
        files[file_id][variant] = files[file_id].get(variant, 0) + 1
    return {fid: [[*attributes, count] for attributes, count in variants.items()] for fid, variants in sorted(files.items())}


def collect(get=request):
    ids = get(where="1=1", returnIdsOnly="true")["objectIds"]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Missing or duplicate feature IDs")
    rows = []
    for pos in range(0,len(ids),150):
        chunk = ids[pos:pos+150]
        features = get(objectIds=",".join(map(str,chunk)), outFields="OBJECTID," + ",".join(FIELDS), returnGeometry="false")["features"]
        batch = [f["attributes"] for f in features]
        if sorted(r["OBJECTID"] for r in batch) != sorted(chunk):
            raise ValueError("Incomplete permit feature batch")
        rows.extend(sorted(batch, key=lambda r:r["OBJECTID"]))
    return summarize(rows), len(rows), sum(not row["WKFileNo"] for row in rows)


def history(current, previous, checked):
    timeline = {key: list(events) for key, events in previous.items()}
    for key in sorted(set(current) | set(previous)):
        statuses = sorted({row[0] or "Status unavailable" for row in current[key]}) if key in current else []
        entries = timeline.setdefault(key, [])
        if not entries or statuses != entries[-1][1]:
            entries.append([checked, statuses])
    return timeline


def validate_snapshot(data, status):
    files, events = data["files"], data["history"]
    rows = sum(row[-1] for variants in files.values() for row in variants)
    if (not files or not files.keys() <= events.keys() or status["source"] != LAYER
            or len(files) != status["permit_count"]
            or rows + status["unidentified_rows"] != status["feature_count"]
            or datetime.fromisoformat(status["checked_at"]).tzinfo is None):
        raise ValueError("West Kelowna archive and source details do not agree")


def report(status, reason=None):
    """Keep a retained snapshot distinct from a successful municipal recheck."""
    destination = os.environ.get("GITHUB_STEP_SUMMARY")
    if not destination:
        return
    outcome = (f"Earlier archive retained ({reason}). The city could not be reached."
               if reason else "Complete source check passed.")
    with Path(destination).open("a",encoding="utf-8") as summary:
        summary.write(f"### West Kelowna permits\n\n{outcome}\n\n"
                      f"Last complete check {status['checked_at']} · {status['permit_count']:,} permit files "
                      f"from {status['feature_count']:,} rows.\n\n")


def refresh(directory, get=request, *, require_current=False):
    archive = directory / "west-kelowna.json.gz"
    clock = directory / "west-kelowna-status.json"
    try:
        files, rows, unidentified = collect(get)
    except (TimeoutError, ConnectionError, URLError) as exc:
        # Only recover from transport failures. Schema errors and incomplete
        # batches still stop publication, as does a missing or damaged backup.
        if isinstance(exc, HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504):
            raise
        if require_current or not archive.is_file() or not clock.is_file():
            raise
        status = json.loads(clock.read_text())
        validate_snapshot(json.loads(gzip.decompress(archive.read_bytes())), status)
        cause = getattr(exc, "reason", exc)
        reason = type(cause if isinstance(cause, Exception) else exc).__name__
        if isinstance(exc, HTTPError):
            reason = f"HTTP {exc.code}"
        report(status, reason)
        print(f"::warning::West Kelowna unavailable ({reason}). Keeping the complete {status['checked_at']} snapshot.")
        return
    status = {"checked_at":datetime.now(timezone.utc).isoformat(timespec="seconds"), "source":LAYER, "feature_count":rows, "permit_count":len(files), "unidentified_rows":unidentified}
    previous = json.loads(gzip.decompress(archive.read_bytes()))["history"] if archive.exists() else {}
    timeline = history(files, previous, status["checked_at"])
    results = {"files":files, "history":timeline}
    validate_snapshot(results, status)
    archive.write_bytes(gzip.compress(json.dumps(results,separators=(",",":")).encode(),mtime=0))
    clock.write_text(json.dumps(status, indent=2)+"\n")
    report(status)
    print(status)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-current", action="store_true",
                        help="Fail on transport errors instead of accepting a retained archive")
    refresh(ROOT / "web/data", require_current=parser.parse_args().require_current)
