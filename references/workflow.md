# Workflow

## End-To-End Recipe

1. Gather the user's keywords and desired outputs.
2. Export `BRIGHTDATA_TOKEN` in the shell session.
3. Run `scripts/search_ebay.py` with one or more `--keyword` flags.
4. Save the raw search response so the snapshot id can be audited later.
5. Extract the snapshot id from the script output or saved response.
6. Run `scripts/download_snapshot.py` for every requested export format.
7. If the user wants a report, run `scripts/build_price_report.py` against the downloaded file that is easiest to inspect, usually `.json`.
8. Return:
   - raw export file(s)
   - optional Markdown summary
   - HTML price report
   - a short explanation of any missing fields or parsing limitations

## Good Defaults

- Prefer `.json` plus `.csv` when the user asks for both machine-readable and spreadsheet-friendly output.
- Prefer the HTML report title to reflect the keyword group, for example `eBay Price Report - baby toys`.
- Keep each run in its own output directory so snapshots and reports do not get mixed together.
