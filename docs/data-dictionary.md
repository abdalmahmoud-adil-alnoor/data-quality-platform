# Data dictionary

Developer: Abdalmahmoud Adil Alnoor Suliman (عبدالمحمود عادل النور سليمان)

All data is seeded synthetic retail data. Defects are injected on purpose so
every check can be verified against known problems.

## customers

| Column | Meaning |
|---|---|
| customer_id | Customer identifier, expected unique |
| full_name | Customer name |
| email | Contact email, expected valid format |
| phone | Saudi mobile in +9665 format |
| city | Canonical Saudi city name |
| age | Age in years, human range 13 to 100 |
| signup_date | Account creation date |
| loyalty_tier | Bronze, Silver, Gold, or Platinum |

## products

| Column | Meaning |
|---|---|
| product_id | Product identifier, expected unique |
| product_name | Display name |
| category | Product category |
| unit_price_sar | Unit price in Saudi riyals, positive |
| stock_qty | Units in stock, never negative |

## orders

| Column | Meaning |
|---|---|
| order_id | Order identifier, expected unique |
| customer_id | Must exist in customers |
| product_id | Must exist in products |
| order_date | Order timestamp date, not in the future |
| ship_date | Must not precede order_date |
| channel | Online, Store, Mobile App, or Marketplace |
| status | completed, shipped, pending, cancelled, or returned |
| quantity | Units ordered, at least one |
| unit_price_sar | Price at order time |
| discount_rate | Rate between 0 and 1 |
| total_sar | quantity times price times one minus discount |

## Scoring

Each check produces a pass rate. Dimension scores are severity weighted
averages of their checks. The overall score weights Completeness 22 percent,
Validity 24 percent, Uniqueness 16 percent, Consistency 16 percent,
Integrity 14 percent, and Timeliness 8 percent.
