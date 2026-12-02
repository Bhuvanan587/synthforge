# Contributing to SynthForge

Thanks for taking a look. This project is intentionally small: a Streamlit
front end, a generator module, and a validator module.

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Before opening a pull request

Run the built-in validation for every country and category:

```bash
python - <<'PY'
from generators import generate_dataset, list_categories, list_countries
from validators import validate_frame

for country in list_countries():
    for category in list_categories():
        for rows in (1, 50, 5000):
            frame = generate_dataset(
                category.key, rows, seed=42, country=country.code
            )
            result = validate_frame(
                frame, category, rows, country.code
            )
            assert result.ok, (country.code, category.key, rows, result.errors)

print("All countries and categories passed validation.")
PY
```

Please keep the existing style:

- Use fixed lookup tables and weighted NumPy draws rather than ad-hoc random
  values.
- Draw all randomness from the provided `numpy.random.Generator`.
- Anchor dates to `AS_OF` so seeded output does not drift over time.
- Keep country-specific values in the country profile instead of branching
  inside a generator.
- Update `validators.py` whenever you add or change a field.
- Keep the synthetic marker column on every generated row.
- Update `docs/DATA_DICTIONARY.md` and the tables in `README.md`.

## Adding a category

1. Add the lookup tables and a generator to `generators.py`.
2. Add a `Category` entry with its key, label, description, columns, and ID
   column. Include `COUNTRY_COLUMN`, and include `CURRENCY_COLUMN` when the
   category has a money field.
3. Register the generator in `GENERATORS`.
4. Add a checker to `validators.py` and register it in the checker map.
5. Add the columns and validation rules to `docs/DATA_DICTIONARY.md`.
6. Add the category to the table in `README.md`.
7. Run the validation snippet above.

## Adding a country

1. Add a `Country` entry to `COUNTRIES` in `generators.py`.
2. Add its cities to `COUNTRY_CITY_PRICES` and `CITY_COORDINATES`.
3. Choose local scales for salaries, prices, fees, insurance, and shipping.
4. Add country-specific account types, payment methods, and bank channels with
   weights that sum to 1.
5. Add the country to the table in `README.md` and
   `docs/DATA_DICTIONARY.md`.
6. Run the validation snippet above.

## Reporting issues

Please include the country, category, row count, seed, and the validation error.
Do not include real personal data in an issue.
