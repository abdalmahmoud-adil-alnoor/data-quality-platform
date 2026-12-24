# Data Quality Platform

**Developed by Abdalmahmoud Adil Alnoor Suliman · عبدالمحمود عادل النور سليمان**
Data Analyst, Riyadh, Saudi Arabia. Portfolio: https://abdalmahmoud-adil.pages.dev

A rule based data quality platform that profiles messy retail data, runs
declarative checks across six quality dimensions, scores the result, applies
safe remediation with a full audit trail, and quarantines rows that break
referential integrity instead of deleting them silently.

![Dashboard preview](dashboard-preview.png)

## Honest data note

Every number in this project comes from seeded synthetic retail data with
quality defects injected on purpose and counted. No real customer, order, or
company data is used, and no result here describes a real business.

## Results on the synthetic dataset

| Measure | Value |
|---|---|
| Rows checked | 11,156 across customers, products, and orders |
| Declarative checks run | 23 |
| Quality score before remediation | 98.18 out of 100, grade Good |
| Quality score after remediation | 99.63 out of 100, grade Excellent |
| Score gain | +1.45 points |
| Rows fixed or quarantined | 1,526 with an audit trail |
| Orders quarantined for broken references | 128 |
| Tests | 21 passing |

Dimension scores before remediation: Completeness 98.15, Uniqueness 98.81,
Validity 98.21, Consistency 95.93, Integrity 99.20, Timeliness 99.60.
After remediation every dimension reaches 98.83 or higher, and Uniqueness,
Consistency, Integrity, and Timeliness reach 100.

The largest defects found were 422 non standard city spellings, 267 order
totals that did not match quantity times price times discount, 150 ship dates
before their order date, and 117 extreme order total outliers.

## What it does

1. **Generate** seeded synthetic customers, products, and orders with counted
   defects: missing values, duplicates, invalid emails and Saudi phone
   numbers, impossible ages, negative prices and stock, inconsistent city
   and status spellings, broken foreign keys, future dates, arithmetic
   mismatches, and extreme outliers.
2. **Profile** every column: missing count and percent, unique values,
   numeric range and spread, and the most common category.
3. **Check** with declarative rules stored as plain dictionaries and JSON.
   Supported types: not null, unique, regex, range, allowed values,
   referential integrity, date order, arithmetic, not future, and IQR
   outliers. Each check reports failed rows, pass rate, example ids, severity,
   and fix advice in English and Arabic.
4. **Score** six dimensions with severity weighting: Completeness,
   Uniqueness, Validity, Consistency, Integrity, and Timeliness.
5. **Remediate** safely: trim text, canonical city and status mapping,
   deduplication, flagged median imputation for age, clipping impossible
   discounts, recomputing order totals, and quarantining broken references.
   Invalid emails and phones are reported for human follow up, never invented.
6. **Report** in a standalone HTML dashboard with embedded charts, check
   tables, the remediation audit trail, and column profiles. It works offline
   with no external requests.

## Quick start

```bash
pip install -r requirements.txt
python3 app.py run        # full pipeline, writes dashboard.html
python3 app.py check      # checks only, printed to the terminal
python3 -m unittest discover -s tests -v
```

Check your own file with the built in customer, product, or order rules:

```bash
python3 app.py check-csv your-customers.csv --dataset customers
```

## Project structure

```text
app.py                  Command line interface
src/generator.py        Seeded synthetic data with injected defects
src/profiler.py         Column profiling
src/engine.py           Declarative rule engine and scoring
src/remediation.py      Safe fixes with audit trail and quarantine
src/charts.py           Result charts
src/dashboard.py        Standalone HTML dashboard
src/pipeline.py         End to end run and summary JSON
examples/rules.json     The 23 default rules as editable JSON
docs/data-dictionary.md Column meanings and scoring weights
tests/                  21 unit tests
assets/                 Dashboard preview and charts
data/                   Raw synthetic CSV files from the last run
outputs/                Cleaned CSV files, quarantine, and run summary
dashboard.html          Generated dashboard, open it in any browser
```

## Skills demonstrated

Python, pandas, NumPy, data quality engineering, data profiling, validation
rule design, referential integrity, data remediation, audit trails, test
driven development, Matplotlib, HTML and CSS dashboards, and bilingual
English and Arabic reporting.

## License

MIT License. Copyright (c) 2026 Abdalmahmoud Adil Alnoor Suliman.
