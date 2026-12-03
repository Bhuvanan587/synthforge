"""Round-trip check for the SynthForge exporters.

Run directly, with no test framework:

    python check_exports.py

For every category and country, the script exports a generated frame to CSV,
JSON, Excel, and Parquet, reads each file back, and asserts that the row count
and column names match. It also checks that Chinese names survive every format.
"""

from __future__ import annotations

import re
from io import BytesIO

import pandas as pd

from exporters import to_csv, to_excel, to_json, to_parquet
from generators import generate_dataset, list_categories, list_countries

ROWS = 50
SEED = 42
CJK_PATTERN = re.compile(r"[\u4e00-\u9fff]")
NAME_COLUMNS = {
    "employees": "full_name",
    "students": "full_name",
    "banking": "customer_name",
    "healthcare": "patient_name",
    "insurance": "holder_name",
}


def read_csv(payload: bytes) -> pd.DataFrame:
    return pd.read_csv(BytesIO(payload), encoding="utf-8-sig")


def read_json(payload: bytes) -> pd.DataFrame:
    return pd.read_json(BytesIO(payload), orient="records")


def read_excel(payload: bytes) -> pd.DataFrame:
    return pd.read_excel(BytesIO(payload), engine="openpyxl")


def read_parquet(payload: bytes) -> pd.DataFrame:
    return pd.read_parquet(BytesIO(payload), engine="pyarrow")


FORMATS = (
    ("CSV", to_csv, read_csv),
    ("JSON", to_json, read_json),
    ("Excel", to_excel, read_excel),
    ("Parquet", to_parquet, read_parquet),
)


def check_chinese_values(
    original: pd.DataFrame, restored: pd.DataFrame, category_key: str, label: str
) -> None:
    """Assert Chinese text, especially names, is unchanged after a round trip."""
    name_column = NAME_COLUMNS.get(category_key)
    if name_column is not None:
        assert any(
            CJK_PATTERN.search(str(value)) for value in original[name_column]
        ), f"{label}: expected Chinese names in {name_column}"

    for column in original.columns:
        expected = original[column].tolist()
        if not any(CJK_PATTERN.search(str(value)) for value in expected):
            continue
        actual = restored[column].tolist()
        assert actual == expected, f"{label}: Chinese text changed in {column}"


def main() -> None:
    combinations = 0
    exports = 0

    for country in list_countries():
        for category in list_categories():
            frame = generate_dataset(
                category.key, ROWS, seed=SEED, country=country.code
            )
            for format_name, exporter, reader in FORMATS:
                label = f"{category.key}/{country.code}/{format_name}"
                payload = exporter(frame)
                assert isinstance(payload, bytes), f"{label}: exporter did not return bytes"

                restored = reader(payload)
                assert len(restored) == len(frame), (
                    f"{label}: expected {len(frame)} rows, got {len(restored)}"
                )
                assert list(restored.columns) == list(frame.columns), (
                    f"{label}: columns differ\n"
                    f"expected: {list(frame.columns)}\n"
                    f"actual:   {list(restored.columns)}"
                )
                if country.code == "CN":
                    check_chinese_values(frame, restored, category.key, label)
                exports += 1
            combinations += 1

    print(
        f"Checked {exports} exports across {combinations} category/country "
        "combinations. All formats round-tripped successfully."
    )


if __name__ == "__main__":
    main()
