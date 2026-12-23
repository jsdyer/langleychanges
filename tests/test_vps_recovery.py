from copy import deepcopy
from datetime import datetime, timedelta
import base64
import gzip
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import vps_receipt
import vps_recovery as adapter


class WestKelownaRecoveryTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        self.clock = self.data/"west-kelowna-status.json"
        self.archive = self.data/"west-kelowna.json.gz"
        for path in (self.archive,self.clock):
            shutil.copyfile(adapter.DATA/path.name,path)
        data = patch.object(adapter,"DATA",self.data)
        data.start()
        self.addCleanup(data.stop)
        self.old = json.loads(self.clock.read_text())
        self.now = datetime.fromisoformat(self.old["checked_at"]) + timedelta(hours=1)
        self.stamp = self.now.strftime("%Y-%m-%dT%H:%M:%SZ")
        self.prior = json.loads(gzip.decompress(self.archive.read_bytes()))
        self.evidence = {"feature_count":self.old["feature_count"],
                         "unidentified_rows":self.old["unidentified_rows"],"files":deepcopy(self.prior["files"])}
        self.key = next(iter(self.prior["files"]))

    @patch("west_kelowna.report")
    def test_evidence_round_trip_retains_history_without_inventing_events(self, report):
        source = (self.prior["files"],self.old["feature_count"],self.old["unidentified_rows"])
        with patch("west_kelowna.collect",return_value=source):
            evidence = adapter.collect()
        self.assertEqual(evidence,self.evidence)
        body = {"v":1,"repo":"jsdyer/langleychanges","checked_at":self.stamp,"evidence":evidence}
        receipt = base64.b64encode(gzip.compress(json.dumps(body,separators=(",",":")).encode())).decode()
        adapter.apply(*vps_receipt.decode(receipt,body["repo"],self.now))
        self.assertEqual(self.prior,json.loads(gzip.decompress(self.archive.read_bytes())))
        self.assertEqual(json.loads(self.clock.read_text()),{**self.old,"checked_at":self.now.isoformat()})
        with self.assertRaisesRegex(ValueError, "newer"):
            adapter.apply(evidence,self.stamp)
        report.assert_called_once()

    @patch("west_kelowna.report")
    def test_status_change_and_disappearance_use_the_verified_check_time(self, report):
        files = self.evidence["files"]
        vanished = next(key for key in files if key != self.key)
        self.evidence["feature_count"] -= sum(row[-1] for row in files.pop(vanished))
        files[self.key][0][0] = "Reviewed status"
        adapter.apply(self.evidence,self.stamp)
        timeline = json.loads(gzip.decompress(self.archive.read_bytes()))["history"]
        self.assertEqual(timeline[vanished][-1],[self.now.isoformat(),[]])
        self.assertEqual(timeline[self.key][:-1], self.prior["history"][self.key])
        self.assertIn("Reviewed status",timeline[self.key][-1][1])
        self.assertEqual(timeline[self.key][-1][0],self.now.isoformat())

    def test_invalid_or_unrelated_records_cannot_change_published_data(self):
        old = (self.archive.read_bytes(),self.clock.read_bytes())
        def reject(item):
            with self.assertRaises(ValueError):
                adapter.apply(item,self.stamp)
        reject({**self.evidence,"feature_count":True})
        reject({**self.evidence,"unidentified_rows":-1})
        reject({**self.evidence,"feature_count":self.old["feature_count"]+1})
        reject({**self.evidence,"history":self.prior["history"]})
        for n, value in [(0,{}),(1,""),(2,"<script>"),(3,"2026-02-30"),(4,True),(6,False),(6,-3)]:
            item = deepcopy(self.evidence)
            item["files"][self.key][0][n] = value
            reject(item)
        fake = {f"PRZZ{i:08}":rows for i, rows in enumerate(self.prior["files"].values())}
        reject({**self.evidence,"files":fake})
        reduced = dict(list(self.prior["files"].items())[:100])
        reject({"feature_count":sum(row[-1] for rows in reduced.values() for row in rows),
                "unidentified_rows":0,"files":reduced})
        self.assertEqual((self.archive.read_bytes(),self.clock.read_bytes()),old)

    def test_transport_failure_sends_no_saved_archive(self):
        with patch("west_kelowna.collect",side_effect=TimeoutError()):
            with self.assertRaises(TimeoutError):
                adapter.collect()
