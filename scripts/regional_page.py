"""Build the West Kelowna permit pilot from the reviewed source snapshot."""
from datetime import datetime, timedelta
import gzip
from html import escape
import json
from urllib.parse import urlencode

from west_kelowna import LAYER, validate_snapshot


def file_url(file_id):
    quoted = file_id.replace("'", "''")
    return LAYER + "/query?" + urlencode({"where":f"WKFileNo='{quoted}'", "outFields":"WKFileNo,Status,Type,WorkClass,dateEntered,dateFinalled,dateExpiration", "returnGeometry":"false", "f":"pjson"})


def publish_page(stage):
    directory = stage / "data"
    archive = directory / "west-kelowna.json.gz"
    raw = gzip.decompress(archive.read_bytes())
    (directory/"west-kelowna.json").write_bytes(raw)
    archive.unlink()
    data = json.loads(raw)
    files = data["files"]
    status = json.loads((directory/"west-kelowna-status.json").read_text())
    validate_snapshot(data, status)
    # Use only verified source clocks, including when rebuilding offline. The
    # permit page also checks elapsed time in the browser after publication.
    township = json.loads((directory/"permits.json").read_text())["checked_at"]
    gap = datetime.fromisoformat(township) - datetime.fromisoformat(status["checked_at"])
    delayed = gap > timedelta(hours=48)
    notice = ""
    if delayed:
        notice = (f'<p role="status"><strong>West Kelowna updates are delayed.</strong> '
                  f'The <a href="./west-kelowna/">permit lookup</a> was last checked '
                  f'{escape(status["checked_at"][:10])} UTC. Langley records are checked separately.</p>')
    home = stage / "index.html"
    home.write_text(home.read_text().replace("<!--west-kelowna-delay-->", notice))
    key = "PRBD20190423" if "PRBD20190423" in files else sorted(files)[-1]
    rows = []
    for state, kind, work, entered, final, expiry, count in files[key]:
        cells = [state, kind, entered, final, expiry, str(count)]
        rows.append("<tr>" + "".join(f'<td>{escape(value or "Unreported")}</td>' for value in cells) + "</tr>")
    body = f'''<p class="meta">City of West Kelowna, British Columbia · Checked <time id="source-date" datetime="{escape(status["checked_at"])}">{escape(status["checked_at"][:10])} UTC</time></p>
<p id="permit-delay" role="status"{"" if delayed else " hidden"}><strong>Permit updates are delayed.</strong> Newer decisions may be missing. Check the city record linked under each permit for updates.</p>
<h2>Find a permit file</h2><p>The city’s current and recently closed layer returned {status["feature_count"]:,} source rows and {status["permit_count"]:,} distinct identified files. {status["unidentified_rows"]:,} source rows lacked a file number. A permit can appear on multiple parcel rows.</p>
<form class="controls" id="filters"><label>Permit file number<input type="search" id="permit" maxlength="80" placeholder="e.g. PRBD20190423"></label><label>Published status<select id="status"><option value="">All statuses</option></select></label></form>
<p id="count" role="status"></p><div id="results"></div><div class="controls" id="pages" hidden><button type="button" id="previous">Previous 20 files</button><button type="button" id="next">Next 20 files</button></div>
<h2>Source example · {escape(key)}</h2><div class="scroll" tabindex="0" aria-label="Source example"><table><thead><tr><th>Status</th><th>Type</th><th>Date entered</th><th>Date finalled</th><th>Expiration date</th><th>Source rows</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p><a href="?permit={escape(key,quote=True)}">Open this permit in the lookup</a> · <a href="{escape(file_url(key),quote=True)}">Inspect this file in the city layer</a></p>
<h2>What the dates mean</h2><p>Date entered, date finalled and expiration date are reported as separate fields. This layer provides no issue-date field. “Permit(s) Issued” is a published status. A future or past expiration date alone does not establish the file’s status. An empty final date means the city supplied no date in that field.</p>
<p>Observation timestamps show when this tool checked the municipal data. The first capture is a baseline. A status change is dated to its first observation here. A file leaving this layer is recorded as no longer listed; its final disposition may be unknown.</p><p>This pilot covers the City of West Kelowna. The City of Kelowna maintains a separate register. Searches run on this downloaded snapshot in your browser.</p><p><a href="{LAYER}">City of West Kelowna layer and field definitions</a> · <a href="../data/west-kelowna-status.json">Snapshot details</a></p>'''
    page = stage / "west-kelowna/index.html"
    page.write_text(page.read_text().replace("DETAIL_CONTENT", body))
    base = "https://coolcode.ca/langleychanges/"
    (stage / "sitemap.xml").write_text(f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{base}</loc></url><url><loc>{base}west-kelowna/</loc></url></urlset>\n')
