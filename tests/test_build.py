import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build, metadata


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        shutil.copytree(ROOT / "web", self.root / "web")
        shutil.copyfile(ROOT / "tool.json", self.root / "tool.json")

    def edit(self, **changes):
        tool = json.loads((self.root / "tool.json").read_text())
        tool.update(changes)
        (self.root / "tool.json").write_text(json.dumps(tool))

    def test_build_is_scoped_to_web_and_escapes_metadata(self):
        (self.root / "private.txt").write_text("must not publish")
        self.edit(title='<img src=x onerror="bad()">')
        build(self.root)
        page = (self.root / "dist/index.html").read_text()
        self.assertIn('&lt;img', page)
        self.assertNotIn('<img', page)
        self.assertNotIn('{{', page)
        self.assertIn('href="./style.css?v=3"', page)
        self.assertFalse((self.root / "dist/private.txt").exists())
        self.assertTrue((self.root / "dist/.nojekyll").exists())

    def test_retained_regional_data_is_visible_before_scripts_load(self):
        directory = self.root/"web/data"
        for filename, stamp in [("permits.json", "2026-11-06T09:00:00+00:00"),
                                ("west-kelowna-status.json", "2026-11-04T08:59:59+00:00")]:
            path = directory/filename
            doc = json.loads(path.read_text())
            doc["checked_at"] = stamp
            path.write_text(json.dumps(doc))
        build(self.root)
        self.assertIn("West Kelowna updates are delayed.", (self.root/"dist/index.html").read_text())
        self.assertIn('id="permit-delay" role="status">', (self.root/"dist/west-kelowna/index.html").read_text())
        doc["checked_at"] = "2026-11-04T09:00:00+00:00"
        path.write_text(json.dumps(doc))
        build(self.root)
        self.assertNotIn("West Kelowna updates are delayed.", (self.root/"dist/index.html").read_text())
        self.assertIn('id="permit-delay" role="status" hidden>', (self.root/"dist/west-kelowna/index.html").read_text())

    def test_url_matches_tool_id(self):
        self.edit(url="/different/")
        with self.assertRaises(ValueError): metadata(self.root)

    def test_browser_access_is_explicit(self):
        self.edit(access="install")
        with self.assertRaisesRegex(ValueError, "immediately usable"):
            metadata(self.root)

    def test_failed_build_keeps_existing_output(self):
        build(self.root)
        existing = (self.root / "dist/index.html").read_bytes()
        self.edit(source="javascript:bad()")
        with self.assertRaises(ValueError): build(self.root)
        self.assertEqual((self.root / "dist/index.html").read_bytes(), existing)


if __name__ == "__main__": unittest.main()
