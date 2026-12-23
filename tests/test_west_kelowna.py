from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
from urllib.error import URLError, HTTPError
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from west_kelowna import collect, history, summarize, refresh, request


def row(object_id, status="Pending", key="ONE"):
    return {"OBJECTID":object_id, "WKFileNo":key, "Status":status, "Type":"Building", "WorkClass":None,
            "dateEntered":"2026/01/10","dateFinalled":None,"dateExpiration":None}


class WestKelownaTests(unittest.TestCase):
    @patch("west_kelowna.time.sleep")
    @patch("west_kelowna.urlopen")
    def test_transient_failure_retries_the_exact_query_once(self, get, sleep):
        get.side_effect = [URLError(TimeoutError()), BytesIO(b'{"objectIds":[10,20]}')]
        self.assertEqual(request(returnIdsOnly="true")["objectIds"], [10,20])
        self.assertEqual(get.call_count, 2)
        self.assertEqual(get.call_args_list[0], get.call_args_list[1])
        sleep.assert_called_once_with(2)
        get.reset_mock()
        get.side_effect = HTTPError("https://example.org", 503, "Unavailable", {}, None)
        with self.assertRaises(HTTPError):
            request(objectIds="10,20")
        self.assertEqual(get.call_count, 2)

    @patch("west_kelowna.time.sleep")
    def test_no_retry_for_denials_wait_instructions_or_incomplete_results(self, sleep):
        for code, headers in [(403,{}),(429,{}),(503,{"Retry-After":"180"})]:
            error = HTTPError("https://example.org",code,"Unavailable",headers,None)
            with patch("west_kelowna.urlopen",side_effect=error) as get:
                with self.assertRaises(HTTPError):
                    request(objectIds="10,20")
                get.assert_called_once()
        with patch("west_kelowna.urlopen",return_value=BytesIO(b'{"exceededTransferLimit":true}')) as get:
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                request(objectIds="10,20")
            get.assert_called_once()
        sleep.assert_not_called()

    @patch.dict("os.environ",{"GITHUB_STEP_SUMMARY":""})
    def test_transport_failure_keeps_only_a_complete_dated_snapshot(self):
        def healthy(**query):
            if 'returnIdsOnly' in query: return {'objectIds':[1]}
            return {'features':[{'attributes':row(1)}]}
        def offline(**query):
            if 'returnIdsOnly' in query: return {'objectIds':[1, 2]}
            raise URLError(TimeoutError())
        def missing(**query):
            raise HTTPError('https://example.org', 404, 'Not Found', {}, None)
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            with self.assertRaises(URLError): refresh(directory, offline)
            refresh(directory, healthy)
            previous = {p.name:p.read_bytes() for p in directory.iterdir()}
            with self.assertRaises(URLError):
                refresh(directory, offline, require_current=True)
            summary = directory/"summary.md"
            with patch("builtins.print") as log, patch.dict("os.environ",{"GITHUB_STEP_SUMMARY":str(summary)}):
                refresh(directory, offline)
            self.assertIn("Earlier archive retained (TimeoutError)",summary.read_text())
            self.assertIn("Last complete check",summary.read_text())
            summary.unlink()
            self.assertIn("West Kelowna unavailable (TimeoutError)", log.call_args.args[0])
            self.assertEqual(previous, {p.name:p.read_bytes() for p in directory.iterdir()})
            with self.assertRaises(HTTPError): refresh(directory, missing)
            with self.assertRaisesRegex(ValueError,'duplicate'):
                refresh(directory, lambda **q: {'objectIds':[1,1]})
            clock = directory/'west-kelowna-status.json'
            clock.write_text(clock.read_text().replace('"permit_count": 1','"permit_count": 2'))
            with self.assertRaisesRegex(ValueError,'do not agree'): refresh(directory, offline)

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
