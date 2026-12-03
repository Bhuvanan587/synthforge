"""Serialize generated datasets for download.

This module has no Streamlit dependency so the converters can be reused from
scripts and checked without launching the app. Each function takes a DataFrame
and returns the encoded file contents as bytes.
"""

from __future__ import annotations

from io import BytesIO

import pandas as pd


def to_csv(frame: pd.DataFrame) -> bytes:
    """Return UTF-8 CSV bytes with a BOM so Excel opens non-ASCII names."""
    return frame.to_csv(index=False).encode("utf-8-sig")


def to_json(frame: pd.DataFrame) -> bytes:
    """Return a JSON array of records, keeping non-ASCII text readable."""
    return frame.to_json(orient="records", force_ascii=False).encode("utf-8")


def to_excel(frame: pd.DataFrame) -> bytes:
    """Return an .xlsx workbook built with openpyxl, without the index."""
    buffer = BytesIO()
    frame.to_excel(buffer, index=False, engine="openpyxl")
    return buffer.getvalue()


def to_parquet(frame: pd.DataFrame) -> bytes:
    """Return a Parquet file built with pyarrow, without the index."""
    buffer = BytesIO()
    frame.to_parquet(buffer, index=False, engine="pyarrow")
    return buffer.getvalue()
