"""CI checks real bundled data and project-subpath flows; external tiles are stubbed."""
from functools import partial
from datetime import datetime, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import json, shutil, tempfile, threading
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def main():
    slug=json.loads((ROOT/'tool.json').read_text())['id']
    shots=ROOT/'browser-checks'; shots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        shutil.copytree(ROOT/'dist',Path(temp)/slug)
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=temp))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE") or os.environ.get("CHROMIUM_PATH")); page=browser.new_page(viewport={'width':1440,'height':1050})
                errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
                svg='<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><rect width="256" height="256" fill="#dce4d5"/></svg>'
                page.route('https://tile.openstreetmap.org/**',lambda r:r.fulfill(content_type='image/svg+xml',body=svg))
                wms=[]
                def imagery(route):
                    q=parse_qs(urlsplit(route.request.url).query)
                    assert q.get('layers')==['halifax'] and q.get('time') in [['1947-07-01T12:00:00Z'],['1977-07-01T12:00:00Z']]
                    wms.append(q); route.fulfill(content_type='image/svg+xml',body=svg)
                page.route('https://datacube.services.geo.ca/ows/aerial*',imagery)
                base=f'http://127.0.0.1:{server.server_port}/{slug}/'
                page.goto(base)
                if slug=='halifaxtimelens':
                    expect(page.locator('#status')).to_contain_text('Comparison ready')
                    assert {q['time'][0][:4] for q in wms}=={'1947','1977'}
                    page.locator('#reveal').fill('70')
                    assert '70%' in page.locator('#right-map').get_attribute('style')
                    page.locator('#right-year').select_option('streets')
                    expect(page.locator('#right-label')).to_have_text('Modern street map')
                    page.locator('[data-place="dartmouth"]').click()
                    expect(page.locator('#place-title')).to_have_text('Downtown Dartmouth')
                    page.locator('#share').click(); url=page.locator('#share-url').input_value()
                    assert 'right=streets' in url and 'split=70' in url
                    page.goto(url); expect(page.locator('#right-year')).to_have_value('streets')
                    expect(page.locator('#reveal')).to_have_value('70')
                    page.locator('#swap').click(); expect(page.locator('#left-year')).to_have_value('streets')
                elif slug=='hiddenwater':
                    page.locator('.result').first.wait_for()
                    page.locator('#in-view').uncheck(); page.locator('#query').fill('Yorkson')
                    page.locator('#filters button[type="submit"]').click()
                    page.locator('.result').first.wait_for(); assert 'Yorkson' in page.locator('.result').first.inner_text()
                    page.locator('.result').first.click(); page.locator('#detail h2').wait_for()
                    assert page.locator('#detail h2').evaluate('e => e === document.activeElement')
                    page.get_by_role('button',name='Share this segment').click()
                    url=page.locator('#share-url').input_value(); assert '#record=' in url
                    with page.expect_download() as info:page.locator('#geojson').click()
                    data=json.loads(Path(info.value.path()).read_text()); assert data['features'] and data['sources']
                    page.goto(url); page.locator('#detail h2').wait_for()
                    page.locator('#query').fill('nonexistentwaterwayzzzz'); page.locator('#filters button[type="submit"]').click()
                    expect(page.locator('#status')).to_contain_text('No matching'); assert page.locator('#csv').is_disabled()
                    page.locator('[data-place="city"]').click(); page.locator('.result').first.wait_for()
                else:
                    page.locator('.result').first.wait_for(); expect(page.locator('#count')).to_have_text(f"{len(json.loads((ROOT/'web/data/applications.json').read_text())['records']):,}")
                    stage=page.locator('#stage-counts button[value="In progress"]')
                    stage.click()
                    expect(page.locator('#status-filter')).to_have_value('In progress')
                    expect(stage).to_have_attribute('aria-pressed','true')
                    expect(page.locator('#count')).to_have_text(stage.locator('strong').inner_text())
                    stage.click()
                    expect(page.locator('#status-filter')).to_have_value('')
                    page.click('#city-preset')
                    expect(page.locator('#map-jump')).to_be_disabled()
                    page.click('#willoughby')
                    expect(page.locator('#stage-counts button').first.locator('strong')).to_have_text(page.inner_text('#count'))
                    page.click('#map-jump')
                    expect(page.locator('#map-tools')).to_be_focused()
                    page.click('#back-list')
                    expect(page.locator('#result-heading')).to_be_focused()
                    page.click('#back-search')
                    expect(page.locator('#query')).to_be_focused()
                    page.click('#clear')
                    stamp = json.loads((ROOT/'web/data/applications.json').read_text())['retrieved_at']
                    stale = page.evaluate("d => Date.now() - Date.parse(d) > 172800000", stamp)
                    assert page.locator('#snapshot-delay').is_visible() == stale
                    if stale:
                        expect(page.locator('#snapshot-delay')).to_contain_text(page.locator('#snapshot-short').inner_text())
                    page.locator('#changed').check(); assert int(page.locator('#count').inner_text().replace(',','')) <= len(json.loads((ROOT/'web/data/applications.json').read_text())['records'])
                    page.locator('#city-preset').click(); page.locator('.result').first.wait_for()
                    assert page.locator('#result-heading').evaluate('e => e === document.activeElement')
                    assert '0 Township' in page.locator('#map-caption').inner_text()
                    page.locator('.result').first.click(); page.locator('#detail h2').wait_for()
                    assert page.locator('#detail h2').evaluate('e => e === document.activeElement')
                    page.get_by_role('button',name='☆ Save application',exact=True).click()
                    page.locator('#saved').check(); expect(page.locator('.result')).to_have_count(1)
                    page.get_by_role('button',name='Share',exact=True).click(); url=page.locator('#share-url').input_value()
                    page.goto(url); page.get_by_role('button',name='★ Remove from saved',exact=True).wait_for()
                    with page.expect_download() as info:page.locator('#csv').click()
                    assert 'snapshot_retrieved' in Path(info.value.path()).read_text()
                    page.locator('#query').fill('nonexistentprojectzzzz'); page.locator('#filters button[type="submit"]').click()
                    expect(page.locator('#status')).to_contain_text('No matching')
                    page.locator('#willoughby').click()
                    page.locator('#results .project summary').first.click()
                    page.locator('.result').first.wait_for()
                    snapshot=json.loads((ROOT/'web/data/permits.json').read_text())
                    expect(page.locator('#permit-source')).to_contain_text(f'{snapshot["listed_folders"]:,} listed folders')
                    example=next(r for r in snapshot['records'] if len(r['addresses'])>1)
                    page.locator('#permit-search').fill(example['id'])
                    record=page.locator('.permit-record').filter(has=page.get_by_text(example['id'],exact=True))
                    record.locator('summary').click()
                    expect(record).to_contain_text('Listed addresses')
                    expect(record).to_contain_text('Last seen')
                    with page.expect_download() as info:page.locator('#permit-download').click()
                    assert example['id'] in Path(info.value.path()).read_text()
                    page.goto(record.get_by_role('link',name='Link to this folder').get_attribute('href'))
                    expect(page.locator('#permit-search')).to_have_value(example['id'])
                    expect(page.locator('.permit-record[open]')).to_contain_text(example['id'])
                    page.locator('#permit-search').fill('no-matching-permit-folder')
                    expect(page.locator('#permit-count')).to_contain_text('No folders')
                    expect(page.locator('#permit-download')).to_be_disabled()
                    page.locator('#permit-search').fill('')
                page.screenshot(path=str(shots/'desktop.png'),full_page=True)
                page.set_viewport_size({'width':390,'height':844})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'Mobile page overflows horizontally'
                page.screenshot(path=str(shots/'mobile.png'),full_page=True)
                if slug=='langleychanges':
                    page.goto(base+'#find-application=Willoughby')
                    expect(page.locator('#query')).to_have_value('Willoughby')
                    expect(page.locator('.result').first).to_be_visible()
                    page.goto(base+'#find-permit='+example['id'].lower())
                    expect(page.locator('.permit-record[open]')).to_contain_text(example['id'])
                    assert not urlsplit(page.url).query
                if slug=='langleychanges':
                    applications=json.loads((ROOT/'web/data/applications.json').read_text())
                    files=[r for r in applications['records'] if r['project']=='08-23-0220']
                    assert len(files)>=2
                    # Replay a map disappearance, even if the real folder later returns.
                    archive=json.loads(json.dumps(applications))
                    sample=next(r for r in archive['records'] if r['id']=='township:DP101013')
                    sample.update(status='ACTIVE',missing_since='2026-12-16',last_changed='2026-12-16',
                                  history=[dict(date='2026-12-16',changes=dict(listed=dict(before=True,after=False)))])
                    archive['retrieved_at']='2026-12-29T16:47:27Z'
                    page.route('**/data/applications.json',lambda route:route.fulfill(json=archive))
                    page.reload()
                    for width in (1280,390,320):
                        page.set_viewport_size({'width':width,'height':844})
                        page.goto(base+'#find-application=08-14-0211')
                        project=page.locator('#results .project .file').filter(has_text='DP101013')
                        expect(project).to_contain_text('No longer listed · Last posted status ACTIVE')
                        page.select_option('#status-filter','No longer listed')
                        expect(project).to_be_visible()
                        expect(page.locator('#map-caption')).to_contain_text('Dashed outlines')
                        page.goto(base+'#application=township%3ADP101013')
                        note=page.locator('#detail .listing-note')
                        expect(note).to_contain_text('Last posted status ACTIVE')
                        expect(note).to_contain_text('12 months')
                        expect(note).to_contain_text('cancellation')
                        expect(note).to_contain_text('08-14-0211 / DP101013')
                        href=urlsplit(note.locator('a').get_attribute('href'))
                        assert href.scheme=='mailto' and href.path=='cdinfo@tol.ca'
                        assert '08-14-0211 / DP101013' in parse_qs(href.query)['subject'][0]
                        expect(page.locator('#detail .history-item')).to_contain_text('First absent')
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                        page.screenshot(path=str(shots/f'last-posted-{width}.png'))
                        page.select_option('#status-filter','In progress')
                        expect(project).to_have_count(0)
                    page.unroute('**/data/applications.json')
                    page.goto(base)
                    page.reload()
                    for width in (1200,360):
                        page.set_viewport_size({'width':width,'height':900})
                        page.goto(base+'#find-application=08-23-0220')
                        expect(page.locator('#group')).to_be_checked()
                        expect(page.locator('#results .project')).to_have_count(1)
                        expect(page.locator('#results .project .file a')).to_have_count(len(files))
                        assert all(page.locator('#results .project .file a').nth(i).get_attribute('href').startswith('https:') for i in range(len(files)))
                        page.locator('#results .project').screenshot(path=str(shots/f'project-{width}.png'))
                        page.locator('#willoughby').click()
                        area=[r for r in applications['records'] if r['community']=='Willoughby']
                        projects=len({r['project'] for r in area if r['project']})
                        expect(page.locator('#count')).to_have_text(str(len(area)))
                        expect(page.locator('#project-count')).to_contain_text(f'{projects} projects')
                        page.locator('#watch-search').click()
                        expect(page.locator('.watch')).to_contain_text('Waiting for a newer snapshot')
                        page.reload()
                        expect(page.locator('.watch')).to_contain_text('Willoughby')
                        changed=json.loads(json.dumps(applications))
                        changed['retrieved_at']=(datetime.fromisoformat(applications['retrieved_at'])+timedelta(days=1)).isoformat()
                        for record in changed['records']:
                            if record['id'] in [r['id'] for r in files[:2]]:
                                record['status']='Changed in test'
                        page.route('**/data/applications.json',lambda route:route.fulfill(json=changed))
                        page.reload()
                        expect(page.locator('.watch')).to_contain_text('1 update across 2 changed files')
                        page.locator('.watch summary').click()
                        expect(page.locator('.watch .file a')).to_have_count(len(files))
                        expect(page.locator('.watch .affected')).to_have_count(2)
                        for file in files[:2]:
                            expect(page.locator('.watch .affected').filter(has_text=file['application'])).to_contain_text('Changed in test')
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                        page.locator('.watch').screenshot(path=str(shots/f'watch-{width}.png'))
                        page.locator('.watch .affected button').first.click()
                        expect(page.locator('#detail')).to_contain_text('Changed in test')
                        page.get_by_role('button',name='Open results').click()
                        expect(page.locator('#community')).to_have_value('Willoughby')
                        page.get_by_role('button',name='Mark reviewed').click()
                        expect(page.locator('.watch')).to_contain_text('Waiting for a newer snapshot')
                        page.get_by_role('button',name='Delete search').click()
                        assert page.evaluate("localStorage.getItem('coolcode:langleychanges:searches')===null")
                        page.unroute('**/data/applications.json')
                        page.goto(base)
                if slug!='halifaxtimelens':
                    page.route('**/data/*.json',lambda r:r.fulfill(status=503,body='Unavailable'))
                    page.reload(); expect(page.locator('#status')).to_contain_text('could not load')
                if slug=='langleychanges': expect(page.locator('#permit-source')).to_contain_text('could not load')
                assert not errors, errors
                probe = browser.new_page(viewport={"width":390,"height":844})
                held = []
                probe.route("**/data/west-kelowna.json", lambda route: held.append(route))
                probe.goto(base)
                probe.get_by_role("link",name="West Kelowna permits",exact=True).click()
                assert probe.locator('link[rel="canonical"]').get_attribute("href").endswith("/west-kelowna/")
                west_stamp = json.loads((ROOT/'dist/data/west-kelowna-status.json').read_text())['checked_at']
                assert probe.locator('#source-date').get_attribute('datetime') == west_stamp
                west_stale = probe.evaluate('stamp => Date.now() - Date.parse(stamp) > 48*3600000', west_stamp)
                assert probe.locator('#permit-delay').is_visible() == west_stale
                files = json.loads((ROOT/'dist/data/west-kelowna.json').read_text())['files']
                example = 'PRBD20190423' if 'PRBD20190423' in files else sorted(files)[-1]
                probe.locator('#permit').fill(example)
                assert held, 'Expected an outstanding source request'
                held[0].fulfill(path=ROOT/'dist/data/west-kelowna.json', content_type='application/json')
                probe.wait_for_function("id => document.querySelector('#results article h3')?.textContent === id", arg=example)
                assert example in probe.url
                record = probe.locator('#results article').first
                assert (files[example][0][3] or 'Unreported') in record.inner_text()
                record.locator('summary').click()
                assert 'UTC' in record.locator('details').inner_text()
                probe.locator('#permit').fill('unmatched-test')
                assert 'No matching files' in probe.locator('#count').inner_text()
                assert probe.evaluate("document.documentElement.scrollWidth <= innerWidth")
                probe.screenshot(path=str(ROOT / "browser-checks" / "west-kelowna-mobile.png"))
                probe.close()
                browser.close()
            print('Browser flows, source links, exports, saved/deep-link state, failure handling and mobile layout passed')
        finally:server.shutdown()
if __name__=='__main__': main()
