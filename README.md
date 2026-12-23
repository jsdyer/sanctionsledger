# Sanctions Ledger

Keep a dated record of Canada’s consolidated sanctions entries. Inspect listed identities, regulatory references and changes between captures.

Open https://coolcode.ca/sanctionsledger/

<!-- coolcode:guide -->
Open an entry to inspect its identity fields and linked regulation. The diary reports additions, absences and changed source entries between captures. An absence from the consolidated file is not by itself proof of legal delisting. In Compare world lists, compare Canada with the UK. Switch from all records to vessels, then pick a date or another publisher to see how many records cite both sources.
<!-- /coolcode:guide -->

Select a listing year in the chart to filter the Canadian records. Bars count dated entries across the selected snapshot. The table and breakdowns reflect all active filters. Clear filters keeps the chosen snapshot.

The opening comparison uses two saved captures of the same regime, schedule and item. It shows the values of one changed source field and the capture dates. When the latest capture has no suitable comparison, a dated source entry appears instead.

## Sources and interpretation

Global Affairs Canada’s consolidated list is a reference and has no force of law. The controlling regulations may change before the consolidated source is updated. Follow the linked regulation for legal interpretation.

Entries are matched by regime, schedule and item number. Country-Pays is a regime label, not always a geographic country. Identity-field changes within the same slot are labelled source changes rather than assumed legal corrections.

The first capture is a baseline, not thousands of new sanctions. Source listing date, source update date and our capture date have different meanings. Later absence from the file does not itself establish a legal delisting.

Global Affairs Canada’s public download with an XML extension can contain either XML records or a spreadsheet with XML mappings. The collector recognizes both formats, reads only the public table and maps its 11 columns to the same fields. No spreadsheet download or manual conversion is needed.

## Compare world lists

[Compare world lists](https://coolcode.ca/sanctionsledger/?view=world) compares the source lists behind OpenSanctions records. Search for a jurisdiction, rank the other lists by shared count or overlap percentage, switch record types, select a saved export or download the comparison as a CSV. The link to a comparison stores list codes, record type, chart metric and edition date. Free-text searches stay on the device.

The scheduled collector reads the [public catalogue](https://data.opensanctions.org/datasets/latest/index.json) and the [Consolidated Sanctions CSV](https://data.opensanctions.org/datasets/latest/sanctions/targets.simple.csv), following the [metadata](https://www.opensanctions.org/docs/metadata/) and [CSV](https://www.opensanctions.org/docs/bulk/csv/) documentation. The catalogue supplies a versioned file address and checksum. Run `python3 scripts/world.py` to refresh just this aggregate. It also runs automatically on the existing daily and manual collections. Initial weekly comparisons use the dated historical exports. After the latest 90 daily observations we retain earlier Mondays. Each release includes `data/world.json` with its UTC check time, version identifiers, source metadata, type totals, and sparse pair counts. An unavailable feed keeps its last valid snapshot and original check time.

For each unique consolidated row, we count each official source in its dataset field once and each unordered pair once. There is no fuzzy name matching. Counts reflect attributed records within the consolidated export. Some sources compile other lists. These comparisons cannot establish a legal designation or the effect of a regulation. The charts group records by schema, count records in either source once and divide the shared count by that total. A missing list is not treated as zero. Changes may arise from source revisions or OpenSanctions linking and classification changes. No international identifiers, names or individual listings are saved.

Data adapted by CoolCode from [OpenSanctions](https://www.opensanctions.org/datasets/sanctions/) under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for non-commercial exploration. This tool uses the free [bulk service](https://www.opensanctions.org/docs/commercial/exemption/). The separately metered hosted API and its key are unused.

## Collection and archive

Schedule: **Daily** (`11 10 * * *`, UTC). GitHub schedules are best effort. Scheduled and manual runs collect, validate, commit dated snapshots and deploy. A first code push also collects if no saved dataset exists. Other code pushes rebuild the saved dataset offline.

`data/current.json` contains the latest normalized source records and metadata. `archive/YYYY-MM/*.json.gz` retains distinct captured versions; `data/history.json` lists them. Identical data checks update the check time without manufacturing a change. An initial capture is labelled baseline. Archive data is tracked in Git and does not expire with Actions artifacts. The site has snapshot selection, filtering, source detail, CSV export and an RSS change feed.

The default build needs no network. Failed source validation does not replace the published dataset. Optional `HEALTHCHECKS_PING_URL` sends start/success/failure pings for collection runs; no accuracy email is implied.

```sh
python3 -m pip install -r requirements.txt
python3 scripts/collect.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
```

## Privacy

Search and filters are local to the browser; no upstream request is made by filtering. Public data collection runs in GitHub Actions. The shared CoolCode counter records aggregate page opens, without searches or filter values. The explorer and collector run without Cloudflare changes. To enable shared visit counts and private issue reports, add `sanctionsledger` to the existing `coolcode-visitor-api` Worker’s `toolList` and deploy it, if not already registered. See the [batch setup notes](https://github.com/jsdyer/jsdyer.github.io/blob/main/docs/tier1-tools.md).

## Software and attribution

Application code is MIT licensed; upstream data retains its original licence and attribution. Follow the source links for original records and terms.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [pages.yml](.github/workflows/pages.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/sanctionsledger/actions) with the published timestamps in the [target list](https://github.com/jsdyer/jsdyer.github.io/blob/main/services/refresh-watchdog/targets.json).
<!-- /schedule-reliability -->
