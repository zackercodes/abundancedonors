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

## Corrections

We want the data to be as accurate as possible. Use the form at the bottom of the [Analysis tab](https://abundancedonors.org/#analysis), or open an issue.

People named in the research files appear only where a public record or a second source supports it.
