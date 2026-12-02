"""Retrieve every feature of West Kelowna's current and recently closed permit layer."""
from collections import defaultdict
from datetime import date, datetime, timezone
import gzip
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
LAYER = "https://gis.westkelownacity.ca/arcgis/rest/services/Public/BuildingPermits/FeatureServer/0"
FIELDS = ("WKFileNo", "Status", "Type", "WorkClass", "dateEntered", "dateFinalled", "dateExpiration")


def request(**params):
    with urlopen(LAYER + "/query?" + urlencode({"f":"json", **params}), timeout=90) as response:
        body = json.load(response)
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


if __name__ == "__main__":
    files, rows, unidentified = collect()
    directory = ROOT / "web/data"
    status = {"checked_at":datetime.now(timezone.utc).isoformat(timespec="seconds"), "source":LAYER, "feature_count":rows, "permit_count":len(files), "unidentified_rows":unidentified}
    archive = directory / "west-kelowna.json.gz"
    previous = json.loads(gzip.decompress(archive.read_bytes()))["history"] if archive.exists() else {}
    timeline = history(files, previous, status["checked_at"])
    results = {"files":files, "history":timeline}
    archive.write_bytes(gzip.compress(json.dumps(results,separators=(",",":")).encode(),mtime=0))
    (directory/"west-kelowna-status.json").write_text(json.dumps(status, indent=2)+"\n")
    print(status)
