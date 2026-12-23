"""Check the public West Kelowna layer independently. History stays in the repository."""
from datetime import date, datetime, timezone
import gzip
import json
from pathlib import Path
import re

import west_kelowna as wk

DATA = Path(__file__).resolve().parents[1] / "web/data"


def validate(evidence):
    if not isinstance(evidence, dict) or set(evidence) != {"files", "feature_count", "unidentified_rows"}:
        raise ValueError("Unexpected West Kelowna evidence")
    files = evidence["files"]
    count, missing = evidence["feature_count"], evidence["unidentified_rows"]
    if (not isinstance(files, dict) or not files or type(count) is not int or type(missing) is not int
            or not 0 <= missing < count or missing * 100 > count):
        raise ValueError("Invalid permit totals or too many unidentified features")
    rows = missing
    for key, variants in files.items():
        if (not isinstance(key, str) or not re.fullmatch(r"PR[A-Z0-9]{2,6}[0-9]{8}", key)
                or not isinstance(variants, list) or not variants):
            raise ValueError("Review the permit identifier or empty feature list")
        seen = set()
        for row in variants:
            if (not isinstance(row, list) or len(row) != 7
                    or type(row[6]) is not int or row[6] < 1):
                raise ValueError("Invalid permit variant")
            for label in row[:3]:
                if (not isinstance(label, str) or not label.strip() or len(label) > 150
                        or not label.isprintable() or "<" in label or ">" in label):
                    raise ValueError("Invalid permit category")
            for index, value in enumerate(row[3:6]):
                if value is None and index:
                    continue
                if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
                    raise ValueError("Expected an ISO permit date")
            key_fields = tuple(row[:-1])
            if key_fields in seen:
                raise ValueError("Repeated permit variant")
            seen.add(key_fields)
            rows += row[6]
    if rows != count:
        raise ValueError("Permit feature total does not reconcile")


def collect():
    # The native reader enumerates and verifies every OBJECTID before grouping.
    # No geometry, applicant details, timestamps or previously saved history.
    files, count, missing = wk.collect()
    evidence = {"files": files, "feature_count": count, "unidentified_rows": missing}
    validate(evidence)
    return evidence


def apply(evidence, checked_at):
    validate(evidence)
    checked = datetime.strptime(checked_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    archive = DATA / "west-kelowna.json.gz"
    clock = DATA / "west-kelowna-status.json"
    prior = json.loads(gzip.decompress(archive.read_bytes()))
    old = json.loads(clock.read_text())
    wk.validate_snapshot(prior, old)
    if checked <= datetime.fromisoformat(old["checked_at"]):
        raise ValueError("West Kelowna check must be newer than the published check")

    files = evidence["files"]
    # A similarly sized but unrelated set of file numbers would otherwise
    # record thousands of spurious disappearances and additions in the history.
    if (5 * len(files.keys() & prior["files"].keys()) < 4 * old["permit_count"]
            or 5 * evidence["feature_count"] < 4 * old["feature_count"]):
        raise ValueError("West Kelowna permit coverage fell by more than 20%")
    stamp = checked.isoformat(timespec="seconds")
    status = {"checked_at": stamp, "source": wk.LAYER, "feature_count": evidence["feature_count"],
              "permit_count": len(files), "unidentified_rows": evidence["unidentified_rows"]}
    result = {"files": files, "history": wk.history(files, prior["history"], stamp)}
    wk.validate_snapshot(result, status)
    encoded = gzip.compress(json.dumps(result, separators=(",", ":")).encode(), mtime=0)
    archive.write_bytes(encoded)
    clock.write_text(json.dumps(status, indent=2) + "\n")
    wk.report(status)
    print(f"Verified {len(files)} West Kelowna permit files in {status['feature_count']} features.")
