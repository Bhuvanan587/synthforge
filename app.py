"""Streamlit interface for SynthForge.

The page collects a country, a topic, a row count, and an optional seed, then
asks ``generators`` for a fictional table. The generated frame is validated and
returned with compact dtypes, so previews stay small in memory.
"""

from __future__ import annotations

import streamlit as st

from exporters import to_csv, to_excel, to_json, to_parquet
from generators import (
    CURRENCY_COLUMN,
    generate_dataset,
    list_categories,
    list_countries,
)

st.set_page_config(page_title="SynthForge", page_icon=":material/dataset:", layout="wide")

st.title("SynthForge")
st.caption("Educational synthetic data. Every record is fictional.")

st.info(
    "All generated records are synthetic. Names, IDs, and amounts are "
    "invented for learning. Do not treat a download as real personal data."
)

categories = list_categories()
labels = {category.label: category.key for category in categories}
countries = list_countries()
country_labels = {country.label: country.code for country in countries}

with st.sidebar:
    st.header("Generate")
    selected_country_label = st.selectbox("Country", list(country_labels))
    selected_label = st.selectbox("Dataset", list(labels))
    n_rows = st.number_input(
        "Number of records", min_value=1, max_value=5000, value=50
    )
    use_seed = st.checkbox("Use a fixed random seed", value=True)
    seed = st.number_input(
        "Seed",
        min_value=0,
        max_value=2**31 - 1,
        value=42,
        disabled=not use_seed,
    )
    generate_clicked = st.button("Generate dataset", type="primary")

category_key = labels[selected_label]
country_code = country_labels[selected_country_label]
selected = next(category for category in categories if category.key == category_key)
selected_country = next(
    country for country in countries if country.code == country_code
)
currency_note = (
    f" · {selected_country.currency_code}"
    if CURRENCY_COLUMN in selected.columns
    else ""
)
st.subheader(selected.label)
st.caption(
    f"{selected.description} · {selected_country.label}{currency_note}"
)
with st.expander("Columns", expanded=False):
    st.write(", ".join(f"`{name}`" for name in selected.columns))

if generate_clicked:
    try:
        frame = generate_dataset(
            category_key,
            int(n_rows),
            seed=int(seed) if use_seed else None,
            country=country_code,
        )
    except (NotImplementedError, ValueError) as exc:
        st.warning(str(exc))
    else:
        footprint_kb = frame.memory_usage(deep=True).sum() / 1024
        st.caption(f"{len(frame):,} records · {footprint_kb:,.0f} KB in memory")
        st.dataframe(frame, width="stretch", hide_index=True)

        seed_token = f"seed{int(seed)}" if use_seed else "random"
        base_name = (
            f"synthforge_{category_key}_{country_code}_{len(frame)}rows_{seed_token}"
        )
        downloads = (
            ("CSV", to_csv(frame), "text/csv", "csv"),
            ("JSON", to_json(frame), "application/json", "json"),
            (
                "Excel",
                to_excel(frame),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "xlsx",
            ),
            (
                "Parquet",
                to_parquet(frame),
                "application/vnd.apache.parquet",
                "parquet",
            ),
        )
        st.caption("Download this dataset")
        download_columns = st.columns(len(downloads))
        for column, (label, payload, mime, extension) in zip(
            download_columns, downloads
        ):
            column.download_button(
                label=f"Download {label}",
                data=payload,
                file_name=f"{base_name}.{extension}",
                mime=mime,
                on_click="ignore",
            )
