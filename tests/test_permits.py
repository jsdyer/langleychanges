import json
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import permits


class PermitTests(unittest.TestCase):
    def setUp(self):
        self.rows = [('BP12', '1 A ST', '2020-01-10', 'Building', 'Addition'),
                     ('BP12', '3 A ST', '2020-01-10', 'Building', 'Addition')]
        self.folders = permits.group_folders(self.rows)

    def test_groups_multiple_addresses_and_rejects_changed_identity(self):
        self.assertEqual(self.folders['BP12']['addresses'], ['1 A ST', '3 A ST'])
        self.assertEqual(self.folders['BP12']['descriptions'], ['Addition'])
        with self.assertRaisesRegex(ValueError, 'Conflicting rows'):
            permits.group_folders(self.rows + [('BP12', '1 A ST', '2020-01-11', 'Building', 'Addition')])

    def test_last_seen_first_absent_and_return_keep_observations(self):
        def observe(folders, records, date):
            return permits.reconcile(folders, {'records': records}, date)
        first = observe(self.folders, [], '2026-01-01')
        second = observe(self.folders, first, '2026-01-02')
        absent = observe({}, second, '2026-01-04')
        still_absent = observe({}, absent, '2026-01-05')
        returned = observe(self.folders, still_absent, '2026-01-06')
        self.assertEqual(first[0]['periods'][0]['last_seen'], '2026-01-01')
        self.assertEqual(returned[0]['periods'], [
            {'first_seen':'2026-01-01','last_seen':'2026-01-02','first_absent':'2026-01-04'},
            {'first_seen':'2026-01-06','last_seen':'2026-01-06'}])
        self.assertEqual(still_absent, absent)

    @staticmethod
    def listing(page, *, legacy=False, size=2, content=None, links=None, override=None):
        fields = ({'__VIEWSTATE': 's', '__EVENTVALIDATION': 'v'} if legacy else {
            '__TOLPAGE': str(page - 1), '__TOLPREVPERMITTYPE': '',
            '__EVENTTARGET': '', '__EVENTARGUMENT': '', '__LASTFOCUS': ''})
        fields.update(override or {})
        if links is None:
            links = {1: [2, 'Last'], 2: [1, 3, 'Last'], 3: [1, 2]}[page]
        return ('<form id="form1">'
                + ''.join(f'<input type="hidden" name="{k}" value="{v}">'
                          for k, v in fields.items() if v is not None)
                + '<table id="gvPermitList"><tr>'
                + ''.join(f'<th>{c}</th>' for c in permits.HEADINGS) + '</tr>'
                + ''.join(f'<tr><td>BP{content or page}{i}</td><td>1 ST</td><td>Jan-10-2020</td>'
                          '<td>Building</td><td></td><td>Addition</td></tr>' for i in range(size))
                + f'<tr class="myPager"><td><span>{page}</span>'
                + ''.join(f"""<a href="javascript:__doPostBack('gvPermitList','Page${t}')">{t}</a>"""
                          for t in links)
                + '</td></tr></table></form>').encode()

    def crawl(self, pages, *, legacy=False):
        def serve(request, timeout):
            if request.data is None:
                return BytesIO(pages[1])
            fields = parse_qs(request.data.decode(), keep_blank_values=True)
            self.assertEqual(fields['__EVENTTARGET'], ['gvPermitList'])
            target = fields['__EVENTARGUMENT'][0]
            self.assertIn(target, ('Page$Last', 'Page$2'))
            if legacy:
                self.assertEqual(fields['__VIEWSTATE'], ['s'])
            else:
                self.assertEqual(fields['__TOLPREVPERMITTYPE'], [''])
                source = int(fields['__TOLPAGE'][0]) + 1
                self.assertIn(target.encode(), pages[source])
            return BytesIO(pages[3 if target == 'Page$Last' else 2])
        with patch.object(permits, 'build_opener') as mock_open:
            mock_open.return_value.open.side_effect = serve
            return permits.fetch_pages()

    def test_complete_legacy_and_township_paging(self):
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                pages = {i: self.listing(i, legacy=legacy) for i in (1, 2, 3)}
                rows, total = self.crawl(pages, legacy=legacy)
                self.assertEqual(total, 3)
                self.assertEqual([r[0] for r in rows], ['BP10', 'BP11', 'BP20', 'BP21', 'BP30', 'BP31'])

    def test_incomplete_mixed_or_filtered_state_is_rejected(self):
        for override in ({'__TOLPAGE': None}, {'__TOLPREVPERMITTYPE': None}, {'__EVENTTARGET': None},
                         {'__VIEWSTATE': 's'}, {'__TOLPAGE': '1'}, {'__TOLPREVPERMITTYPE': 'Residential'}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                permits.parse_page(self.listing(1, override=override))
        with self.assertRaisesRegex(ValueError, 'form state missing'):
            permits.parse_page(self.listing(1, legacy=True, override={'__EVENTVALIDATION': None}))
        duplicate = b'<input type="hidden" name="__TOLPAGE" value="0">'
        with self.assertRaisesRegex(ValueError, 'Duplicate Township form fields'):
            permits.parse_page(self.listing(1).replace(b'</form>', duplicate + b'</form>'))
        with self.assertRaisesRegex(ValueError, 'Invalid Township page number'):
            permits.parse_page(self.listing(1).replace(b'<span>1</span>', b''))

    def test_incomplete_repeated_or_unexpected_pages_are_rejected(self):
        for error, changes in [
            ('Short interior page', {2: self.listing(2, size=1)}),
            ('Duplicate page contents', {2: self.listing(2, content=1)}),
            ('Unexpected page returned', {2: self.listing(3)}),
            ('Unexpected Township page link', {2: self.listing(2, links=[1, 4])}),
            ('Incomplete permit page chain', {1: self.listing(1, links=['Last']), 3: self.listing(3, links=[1])}),
            ('Missing final-page control', {1: self.listing(1, links=[2])}),
            ('Malformed final page', {3: self.listing(1)}),
        ]:
            pages = {i: self.listing(i) for i in (1, 2, 3)}
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                self.crawl(pages | changes)

    def test_source_move_retains_history_and_rejects_an_unrelated_list_of_the_same_size(self):
        baseline = '2026-01-01T00:00:00+00:00'
        records = permits.reconcile(self.folders, {}, baseline)
        prior = {'source': 'https://apps.tol.ca/bpact.aspx', 'baseline_at': baseline,
                 'listed_folders': 1, 'source_rows': 2, 'records': records}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'permits.json'
            original = json.dumps(prior)
            output.write_text(original)
            unrelated = [('BP99', *r[1:]) for r in self.rows]
            with patch.object(permits, 'OUT', output), patch.object(permits, 'fetch_pages', return_value=(unrelated, 1)):
                with self.assertRaisesRegex(ValueError, 'identities disappeared'):
                    permits.main()
            self.assertEqual(output.read_text(), original)
            with patch.object(permits, 'OUT', output), patch.object(permits, 'fetch_pages', return_value=(self.rows, 1)):
                permits.main()
            updated = json.loads(output.read_text())
            self.assertEqual(updated['source'], permits.URL)
            self.assertEqual(updated['baseline_at'], baseline)
            self.assertEqual(updated['records'][0]['periods'], [
                {'first_seen': baseline, 'last_seen': updated['checked_at']}])


if __name__ == '__main__':
    unittest.main()
