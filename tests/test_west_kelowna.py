from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from west_kelowna import collect, history, summarize


def row(object_id, status="Pending", key="ONE"):
    return {"OBJECTID":object_id, "WKFileNo":key, "Status":status, "Type":"Building", "WorkClass":None,
            "dateEntered":"2026/01/10","dateFinalled":None,"dateExpiration":None}


class WestKelownaTests(unittest.TestCase):
    def test_file_identity_and_missing_feature_id(self):
        grouped = summarize([row(1),row(2),row(3,"Finaled"),row(4,key=None)])
        self.assertEqual(list(grouped),["ONE"])
        self.assertEqual([r[-1] for r in grouped["ONE"]], [2,1])
        self.assertEqual(grouped["ONE"][0][3:6],["2026-01-10",None,None])

    def test_all_requested_features_required(self):
        def partial(**query):
            if "returnIdsOnly" in query: return {"objectIds":[10,20]}
            return {"features":[{"attributes":row(10)}]}
        with self.assertRaisesRegex(ValueError,"Incomplete"): collect(partial)

    def test_history_keeps_observations_for_missing_files_and_relist(self):
        one=summarize([row(1)])
        events=history(one,{},"d1")
        self.assertEqual(history(one,events,"d2"),events)
        absent=history({},events,"d3")
        self.assertEqual(absent["ONE"][-1],["d3",[]])
        self.assertEqual(history(one,absent,"d4")["ONE"],[["d1",["Pending"]],["d3",[]],["d4",["Pending"]]])
