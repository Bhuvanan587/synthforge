# SynthForge

SynthForge is a small Streamlit app for generating realistic, fully synthetic
datasets. It is built for learning, demos, and testing: every record is
fictional, generated locally with NumPy, pandas, and Faker. The app makes no
network calls and never uses real personal data.

## Features

- **Eight dataset categories** — employees, students, e-commerce, banking,
  healthcare, real estate, logistics, and insurance.
- **Five country profiles** — India, the United States, China, the United
  Kingdom, and Germany.
- **Country-aware output** — names use the local Faker locale, cities and
  payment methods change by country, and money uses the local currency.
- **Correlated fields** — salaries follow role and experience, grades follow
  attendance, prices follow city and property size, shipping costs follow
  distance and weight, and so on.
- **Deterministic seeds** — the same country, category, row count, and seed
  always produce the same rows, including names.
- **Validated output** — every frame is checked for required columns, unique
  IDs, missing values, allowed country-specific values, ranges, and cross-field
  consistency before it is shown.
- **Compact data** — repeated text is stored as categorical data and integers
  are downcast, reducing memory use without changing values.
- **Four download formats** — save the generated table as CSV, JSON, Excel
  (`.xlsx`), or Parquet. CSV uses a UTF-8 BOM so Chinese and German names open
  correctly in Excel, and filenames record the category, country, row count,
  and seed.
- **Synthetic by design** — every row carries `data_origin = "synthetic"`.

## Countries

| Key | Country | Code | Currency | Faker locale | Example cities |
| --- | --- | --- | --- | --- | --- |
| `india` | India | `IN` | `INR` (₹) | `en_IN` | Mumbai, Delhi, Bengaluru |
| `usa` | United States | `US` | `USD` ($) | `en_US` | New York, Los Angeles, Chicago |
| `china` | China | `CN` | `CNY` (¥) | `zh_CN` | Beijing, Shanghai, Shenzhen |
| `uk` | United Kingdom | `GB` | `GBP` (£) | `en_GB` | London, Manchester, Glasgow |
| `germany` | Germany | `DE` | `EUR` (€) | `de_DE` | Berlin, Munich, Frankfurt |

The country profile controls names, cities, currency, salary and price scales,
payment methods, bank channels, school-year labels, and logistics distances.
Each generated row includes `country_code`; money-bearing categories also
include `currency`.

## Categories

| Category | What it contains | Key correlations |
| --- | --- | --- |
| **Employees** | Staff records with department, role, experience, pay, and joining date. | Job titles belong to departments; pay follows role and experience; joining dates match experience. |
| **Students** | School records with year, marks, grade, and attendance. | Marks rise with attendance; letter grades are derived from marks; school-year labels follow the country. |
| **E-commerce** | Orders with products, quantity, unit price, payment method, and status. | Prices come from a local catalog; payment methods follow the country; cash-on-delivery and invoice orders cancel more often. |
| **Banking** | Transactions with account type, channel, type, amount, status, and date. | Account type scales the amount; channel affects failure rates; account and channel names follow the country. |
| **Healthcare** | Appointments with specialty, visit type, fee, wait time, status, and date. | Specialty sets the fee; emergencies add a surcharge and have shorter waits; fees use local currency. |
| **Real Estate** | Property listings with city, type, bedrooms, area, price, furnishing, and status. | Local city price per square foot, property type, and area drive the listing price. |
| **Logistics** | Shipments with carrier, route, service level, weight, distance, cost, and status. | Distance uses city coordinates; cost follows carrier, weight, distance, service, and local currency. |
| **Insurance** | Policies with type, coverage, premium, risk score, status, and start date. | Coverage ranges and premiums are scaled to the local currency; higher risk scores raise the premium. |

See [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) for the full column
reference and validation rules.

## Quick start

Requirements: Python 3.12+.

```bash
git clone https://github.com/Bhuvanan587/synthforge.git
cd synthforge

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`.

## Usage

1. Choose a country in the sidebar.
2. Choose a dataset.
3. Set the number of records (1–5,000).
4. Leave **Use a fixed random seed** enabled for repeatable output, or disable
   it for fresh data on every run.
5. Click **Generate dataset**.
6. Use the **Download CSV**, **Download JSON**, **Download Excel**, or
   **Download Parquet** button below the preview to save the table. Downloads
   keep the preview visible, so you can export more than one format.

The generated table is validated and displayed in the main panel. Dataset
columns are listed in the **Columns** expander above the preview.

## How it works

```text
app.py             Streamlit interface
generators.py      country profiles, category metadata, lookup tables, generators
validators.py      schema and consistency checks
exporters.py       CSV, JSON, Excel, and Parquet serialization
check_exports.py   standalone round-trip check for every category and country
requirements.txt   pinned runtime dependencies
docs/              additional documentation
```

Generation is split into three stages:

1. **Generate** with NumPy random draws plus fixed lookup tables, country
   profiles, and locale-aware Faker names. All randomness comes from one
   seeded NumPy generator.
2. **Validate** the frame against the category contract, the selected country,
   and the rules in `validators.py`.
3. **Compact** the frame by categorizing repeated strings and narrowing integer
   columns. Values, row order, and column order are not changed.

Dates are anchored to a fixed `AS_OF` date (`2026-01-01`) so a seed stays stable
from day to day.

## Reproducibility

Pass an integer seed and a country to get identical output:

```python
from generators import generate_dataset

first = generate_dataset("banking", 100, seed=42, country="usa")
second = generate_dataset("banking", 100, seed=42, country="usa")

assert first.equals(second)
```

The default country is `india`, so existing calls such as
`generate_dataset("employees", 100, seed=42)` still work. Without a seed,
`generate_dataset` draws fresh entropy for every run.

## Validating all countries and categories

The project has no external test dependency; this snippet exercises every
generator and validator with the standard interpreter:

```python
from generators import generate_dataset, list_categories, list_countries
from validators import validate_frame

for country in list_countries():
    for category in list_categories():
        frame = generate_dataset(
            category.key, 500, seed=42, country=country.code
        )
        result = validate_frame(
            frame, category, 500, country.code
        )
        assert result.ok, (country.code, category.key, result.errors)

print("All countries and categories passed validation.")
```

## Data safety

- Every row includes `data_origin = "synthetic"`.
- Names, IDs, amounts, dates, cities, and countries are invented or used only
  as generic location context.
- Faker, NumPy, and pandas run locally; there are no API calls or external
  data sources.
- The data is suitable for demos and testing, but it is not a substitute for
  real data in production models.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
