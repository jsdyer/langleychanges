# Langley Changes

Search Langley development applications and track when Township building permits appear and disappear from the public active list.

**[Open the live browser tool](https://coolcode.ca/langleychanges/)** · [CoolCode catalogue](https://coolcode.ca/)

No installation or account is needed to use the tool. This repository contains its independent source, tests and GitHub Pages publishing workflow.

<!-- coolcode:guide -->
Choose Willoughby and Watch this search. When you return, expand a project to see which files changed, then mark the check reviewed. Search 08-14-0211 to compare two Township files. No longer listed means the map omitted a file at our last check. ACTIVE can be the last posted status.
Search a street to see which permit folders were listed there, then open a folder to compare its issue date with the first and last times CoolCode saw it.
Search West Kelowna by permit number or published status. Keep the city’s entry, final and expiration dates separate from the dates this tool observed its status. An issue date is unavailable from this layer.
<!-- /coolcode:guide -->

## What you can do

- Search addresses, application numbers and descriptions across Township and City records.
- Filter by community and published status group; open original plans and documents.
- Inspect Township application outlines; City records remain in the list without guessed locations.
- Save application IDs in your browser, share a record, or export filtered results as CSV.
- See differences observed between daily snapshots, including records no longer listed.
- Search Township permit folders by street, folder number, permit type or description. Inspect a shared folder link or export the filtered results as CSV.

The first development application snapshot contains **644 listed applications**: 615 Township and 29 City records. One development project can have several applications; these are not building or housing-unit counts.

## Follow a project or watch a search

Open [08-23-0220](https://coolcode.ca/langleychanges/#find-application=08-23-0220) or choose Willoughby. The December 11, 2026 capture has 302 matching Willoughby applications across 147 project codes. Six of those files share 08-23-0220. Use **Group by municipal project** with any application search. Expand a group for each matching file’s published status and source link. Project numbers are scoped to the municipality. Uncoded applications remain separate even at the same address. Groups are paginated together, while the count, map and CSV still cover individual applications.

1. Set any street, keyword, municipality, community or status group, then choose **Watch this search**. Clear the two checkboxes for changes and saved applications first. An empty result can also be watched.
2. Return in the same browser after a public refresh. Each saved comparison shows the timestamps of both checks in UTC. Expand one update per project to see the affected files first. Choose a file number for its timeline or **Official file** to visit the original source.
3. Use **Open results** to restore the filters. **Mark reviewed** replaces the saved comparison with the latest check. **Delete search** removes that watch without affecting saved application IDs.

The report distinguishes newly matching records, first appearances in the archive, additions to known projects, changed statuses and changes to document titles or links where supplied. It does not inspect file contents. A removed listing is distinct from a record that no longer matches a filter. Neither proves a permit was issued or a project finished. Retained historical files are still searchable. A project code or ID correction can change group membership. These comparisons run when you open the tool. For email notifications, see [Township development activity subscriptions](https://www.tol.ca/building-development/development-activity).

## Development application sources and change history

- [Township development activity](https://www.tol.ca/building-development/development-activity), including its [public ArcGIS application layer](https://services5.arcgis.com/frpHL0Fv8koQRVWY/arcgis/rest/services/DevelopmentActivity_WebApp2018_vw/FeatureServer/0) and source document links.
- [City development application portal](https://www.langleycity.ca/business-development/development/development-application-portal). This features selected applications; monthly reports linked there provide the full active list. The app does not claim complete City coverage.

Tracking began **2026-11-18**. The first snapshot is a baseline: older applications are not falsely marked new. Subsequent snapshots record changed fields, first appearances, disappearance and reappearance. Source milestones are shown separately from changes observed by this tool. A disappearance is not evidence of completion or cancellation. Original status text is preserved beside broad filter groups.

### When an ACTIVE file leaves the map

Use **No longer listed** to see retained files separately. Look for dashed outlines on the map. The CSV keeps the original `published_status` alongside `no_longer_listed_since`, the first check without the file. If it reappears, that date clears and its history records the return.

- [08-14-0210](https://coolcode.ca/langleychanges/#find-application=08-14-0210) had DP101012 and RO100203 on [December 7](https://raw.githubusercontent.com/jsdyer/langleychanges/ce685a10143c000eefec1312cf9e7a5aa5593a8a/web/data/applications.json). Our [December 8, 2026 check](https://raw.githubusercontent.com/jsdyer/langleychanges/4e331ecaf8faf7bd8e4a660928798a308ccb257d/web/data/applications.json) first recorded them missing.
- [08-14-0211](https://coolcode.ca/langleychanges/#find-application=08-14-0211) had DP101013 and RZ100532 on [December 11](https://raw.githubusercontent.com/jsdyer/langleychanges/dfb5c060681fdbe0cab8076bd5cb0981276b2e76/web/data/applications.json). The next successful check on [December 16, 2026](https://raw.githubusercontent.com/jsdyer/langleychanges/cf1ba132951b76c2cc37718f7ffa8bffc94fdadd/web/data/applications.json) first recorded them missing. The Township’s folder pages showed council issuance for [DP101013](https://e-connect.tol.ca/OurCity/Prospero/Details.aspx?folderNumber=DP101013) and final reading for [RZ100532](https://e-connect.tol.ca/OurCity/Prospero/Details.aspx?folderNumber=RZ100532) on December 15, 2025.

All four last showed ACTIVE in the map layer. Find the folder number in each snapshot and compare `status` with `missing_since`. The map may omit applications after certain milestones are more than 12 months old or after cancellation. The observations cannot establish which explanation applies or when a listing disappeared. Saved official links may also stop working. For confirmation, email [Township Community Development](mailto:cdinfo@tol.ca) with the project and folder numbers.

Township snapshots use the folder number. For City applications, watchlists retain the portal’s page panel ID. When a heading contains recognizable file numbers, we compare them with the last known numbers for that panel. If none match, the refresh stops for review before attaching an unrelated application to its history. Headings without recognizable numbers still rely on the panel ID.

The City portal sometimes returns an HTML page with no application content. The collector retries that request once after five seconds. The same limit applies to a timeout, connection failure or temporary server error. Rate limits and server retry instructions defer the check to a later run. A second empty response leaves the last verified snapshot in place.

A source layout change, duplicate ID, incomplete ArcGIS pagination or loss of over 20% of a municipality’s active records also stops the refresh. History is retained in `web/data/applications.json` and Git history. We keep public project information and exclude applicant contacts.

An unchanged refresh leaves the last change date alone. For applications first seen after the initial baseline, this is the first observed date until a later event occurs. Three such records in the December 11 capture had inherited the refresh date. The corrected dates come from their saved first observations.

Contains information from the linked municipal sources, subject to their terms. OpenStreetMap contributors supply the basemap; Leaflet's licence is included in `web/vendor/LICENSE`.

## Township building permit history

The [Township active building permit list](https://apps.tol.ca/BPActEmbed.aspx) covers permits issued since January 1, 2011. The [Township’s description](https://www.tol.ca/building-development/building-permit-activity-information) says it updates daily and removes permits 30 days after approval of the final inspection.

The collector reads every page of the unfiltered list. Each folder number identifies one permit, even when the Township publishes separate rows for several civic addresses. A folder retains its listed addresses, project descriptions, type and official issue date. Counts of source rows and unique currently listed folders appear beside the retrieval time. Development application counts are displayed separately.

The first collection on November 19, 2026 (UTC) found 2,091 distinct folders across 3,237 rows on 162 pages. Of these, 393 folders covered multiple addresses. This collection establishes the baseline. A folder present at baseline may have been listed much earlier. “Last seen” is the latest successful check that contained the folder. “First check showing absence” is the earliest later check that omitted it. If a folder returns, its earlier observation period remains visible. The exact removal and final inspection approval dates are unknown. A useful additional Township feed would pair the permit folder number with the final inspection approval date.

The collector validates page numbers, page sizes, source headings, required fields and folder identity, then rechecks both ends of the list. If row or folder counts fall by more than 20%, or more than 20% of previously listed folder IDs disappear, the collector preserves the previous snapshot for review. The last successful history remains available in `web/data/permits.json`. The archive starts with folders observable at baseline and cannot reconstruct older delistings.

## Development

```sh
python3 -m pip install -r scripts/requirements.txt
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
```

The build writes `dist/` and works at the project subpath `/langleychanges/`. Do not commit `dist/` or add a `CNAME`; the account’s main Pages site supplies the coolcode.ca domain. Node is used for tests, not a frontend dependency bundle.

`web/` contains the application; `scripts/` contains the offline builder and data refresh; `tests/` contains model/source/build checks and Chromium user-flow tests. Browser checks cover project paths, controls, sharing, exports or layer selection, error handling, and mobile overflow. GitHub Actions installs their test-only dependencies from `tests/browser-requirements.txt`.

## Publishing and maintenance

`.github/workflows/pages.yml` checks pull requests and main commits. Only a successful main build deploys. Repository Settings → Pages must use **GitHub Actions**. The browser-checks artifact contains desktop/mobile screenshots. A failed build leaves the previous deployment in place.

`.github/dependabot.yml` enables **GitHub Dependabot**, which proposes updates to workflow actions and configured dependencies as pull requests. A proposal does not update main until merged. Review the diff and checks for the current PR commit before merging. Netlify is not used by this project.

`tool.json` describes this tool in the CoolCode catalogue. Its reviewed record belongs in `jsdyer/jsdyer.github.io/data/tools.json`; run that repository’s `scripts/sync_readme.py` to keep the hub README and polished homepage aligned. Changing this repository alone does not change the homepage listing.

## Data refreshes

`.github/workflows/refresh.yml` runs daily (08:47 UTC) and can be started manually from Actions → Data snapshot · Refresh and publish. GitHub schedules can be delayed and may be paused for inactive public repositories; the visible retrieval date is the source of truth.

The tool shows a delay notice when the last complete application check is more than 48 hours old. A short City response stops the refresh and reports counts and the presence of expected labels without logging the page contents.

The workflow fetches and validates complete source responses, runs unit/browser checks, then commits the snapshot with GitHub’s Actions token and deploys the same tested build. Failed refreshes do not replace the last successful deployment. A normal non-force push protects concurrent edits; a rejected push stops deployment. This is the only workflow with `contents: write`; ordinary checks use read-only repository access.

Manual refresh:

```sh
python3 scripts/refresh.py
python3 scripts/permits.py
python3 scripts/west_kelowna.py --require-current
```

Review source/count changes before committing. Keep existing history when refreshing Langley Changes; do not delete a baseline just to reset differences.

## Links from the Langley permit guide

Open a search with `#find-application=Willoughby` or `#find-permit=204+ST`.
Encode the fragment using URLSearchParams. The page filters its saved records
on arrival. The fragment stays out of HTTP requests but is visible in browser
history and copied links. Existing individual record links still work.

## Privacy

Explicitly saved application IDs are stored in `coolcode:langleychanges:watchlist`. Watching a search separately stores the chosen filters, capture time, archive IDs and project keys, and matching file details such as titles, document links and statuses under `coolcode:langleychanges:searches`. Delete a search from the watched list or clear site data to forget these comparisons. Anyone using the same browser profile can see them. Browser storage limits may prevent saving. Other tools on coolcode.ca share the same browser origin, so storage keys are namespaced. Searches run against a bundled public snapshot in your browser. OpenStreetMap receives tile requests for the viewed map area. CoolCode counts page opens by tool ID. The count excludes searches and watchlist entries. Sharing places the selected record or comparison view in the URL; it does not upload private files. External source links open the original provider.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [refresh.yml](.github/workflows/refresh.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/langleychanges/actions) with the published timestamps in the [target list](https://github.com/jsdyer/jsdyer.github.io/blob/main/services/refresh-watchdog/targets.json).
<!-- /schedule-reliability -->

## Search metadata

The build emits a descriptive page title, canonical URL, social preview metadata and
static `WebApplication` JSON-LD for the free browser tool. The visible application
name stays unchanged. Edit the search title in `web/index.html`; application details
come from `tool.json`. No ratings or reviews are invented.

[Guide: check Langley permits and application dates](https://coolcode.ca/field-notes/checking-langley-permits/).

### West Kelowna permit status pilot

The West Kelowna collector retries a transient timeout, connection failure or temporary server error once for the affected request. It respects rate limits and server wait instructions by deferring to the next run. If the source stays unavailable, its last complete archive and original check time are preserved so validated Langley updates can still publish. The Actions summary distinguishes a fresh check from a retained archive. The permit page warns after 48 hours. The landing page also warns when the Township permit check is more than 48 hours ahead of the West Kelowna check. Missing archives, inconsistent counts and incomplete responses still fail validation.

To retry this source alone, run `python3 scripts/west_kelowna.py --require-current`. It exits unsuccessfully if the city cannot be reached, without changing the archive or its check date. After success, inspect the counts and history, run the tests and build, then commit `web/data/west-kelowna.json.gz` and `web/data/west-kelowna-status.json` together. Push to main and verify the [published check time](https://coolcode.ca/langleychanges/data/west-kelowna-status.json).

[Open West Kelowna’s permit lookup](https://coolcode.ca/langleychanges/west-kelowna/). Search full or partial file numbers, filter by the municipality’s raw status, open an exact municipal row query and share the filtered URL. This separate City of West Kelowna source covers current and recently closed records; the layer does not expose an issue date. A final date and an expiration date each retain their own meaning.

The existing daily refresh workflow runs `python3 scripts/west_kelowna.py`. It enumerates all object IDs in the municipal BuildingPermits layer, queries batches without geometry or applicant information, and checks every returned ID. It groups identical evidence under a file number while preserving variant rows and their multiplicities. Unidentified source rows are counted separately. Status histories record observed transitions and disappearances, beginning at the first baseline. Missing historical files remain searchable. Rows never establish a construction completion just by disappearing. The offline build emits a crawlable worked example, public JSON and the independent `data/west-kelowna-status.json` retrieval clock.

### Independent West Kelowna recovery

When enabled on the [CoolCode VPS](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog), the independent collector queries [the same municipal permit layer](https://gis.westkelownacity.ca/arcgis/rest/services/Public/BuildingPermits/FeatureServer/0). It verifies every requested object ID before sending grouped public permit fields and row totals through the watchdog App. The [verification workflow](.github/workflows/vps-recovery.yml) accepts only fresh dispatches on main. It checks file numbers, field types, dates, row totals and overlap with the previous edition. A drop of more than 20% in source rows or retained file numbers, or more than 1% unidentified rows, requires review.

The receiver builds history from the checked-in archive and updates only the two West Kelowna files. After the checks and build pass, the workflow requests the normal Pages deployment. Compare the [published timestamp and totals](https://coolcode.ca/langleychanges/data/west-kelowna-status.json) with the run summary. Langley’s own dates and the daily schedule are unchanged.
