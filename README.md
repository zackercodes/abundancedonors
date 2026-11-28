# Abundance Donors

Source for [abundancedonors.org](https://abundancedonors.org): who funds the groups for and against the federal permitting bill, built from public records.

Made by [Zack Rosen](https://www.linkedin.com/in/zacharyrosen/) and Claude.

## What is here

- `public/` is the site as served: `index.html` (Congress, Unions and Groups, Funders, Analysis) and `analysis/index.html`.
- `research/` holds the data the pages are built from, each file with its sources and caveats.
- `build-*.py` and `analysis_data.py` turn the research into the pages.
- `api/report.js` relays the "report an error" form.
- `test-*.js` are the page tests (jsdom).

## Rebuild the analysis

```
python3 build-analysis.py && python3 build-analysis-tab.py
```

## Contributing

Edits and pull requests are welcome from anyone: fork the repo, make the change, and open a pull request. Good pull requests:

- Fix a number, a name or a side, with a link to the public record that supports it.
- Add a funder, group or grant that is missing, with its source.
- Improve the charts, the layout or the build scripts.

Data lives in `research/`; the pages in `public/` are built from it, so change the data and rerun the build rather than editing the built page. If you are not sure, open an issue instead.

Please do not add people on the strength of a name match alone, and do not add home addresses.

## Corrections

We want the data to be as accurate as possible. Use the form at the bottom of the [Analysis tab](https://abundancedonors.org/#analysis), or open an issue.

People named in the research files appear only where a public record or a second source supports it.

## License

The code and the compiled data are released under the [MIT License](LICENSE). Logos and photographs of people and organizations belong to their owners and are not covered by it.

## Share pages

`build-share-pages.py` writes a small page and a 1200x630 picture for each state (`/tx`) and for each member with a position (`/tx/cruz`), so a link pasted into X, LinkedIn or Messages shows that state or member. A person who opens one is sent straight into the app. It reads positions from `public/index.html`, and `build-congress.py` runs it at the end; run it by hand after any other change to a member's position. `public/share.js` adds the share buttons on member cards and charts.
