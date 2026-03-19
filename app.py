import streamlit as st

from gcc_phone_cleaner import GCCPhoneCleaner, GCC_COUNTRY_OPTIONS
from gcc_phone_cleaner.io import dataframe_to_csv_bytes, load_tabular_file, records_to_dataframe


st.set_page_config(page_title="GCC Phone Cleaner", layout="wide")

COUNTRY_LABELS = {code: name for code, name in GCC_COUNTRY_OPTIONS}


def render_setup():
    st.title("GCC Phone Cleaner")
    st.caption(
        "Clean phone numbers across the GCC with country hints, confidence scoring, "
        "and review tabs for valid, ambiguous, and rejected results."
    )

    with st.container(border=True):
        st.subheader("Processing setup")
        scope_mode = st.radio(
            "Which countries should I expect in this file?",
            (
                "One country only",
                "A few selected countries",
                "I do not know, auto-detect",
            ),
            index=1,
        )

        if scope_mode == "One country only":
            country = st.selectbox("Country", GCC_COUNTRY_OPTIONS, format_func=lambda item: item[1])
            selected_countries = [country[0]]
        elif scope_mode == "A few selected countries":
            selected_countries = st.multiselect(
                "Countries",
                options=[code for code, _ in GCC_COUNTRY_OPTIONS],
                default=["AE", "SA"],
                format_func=lambda code: COUNTRY_LABELS[code],
            )
        else:
            selected_countries = [code for code, _ in GCC_COUNTRY_OPTIONS]

        strictness = st.select_slider(
            "How strict should the cleaner be?",
            options=["Strict", "Balanced", "Aggressive"],
            value="Balanced",
        )

        show_review_tabs = st.toggle(
            "Show ambiguous and rejected review tabs",
            value=True,
        )

    uploaded_file = st.file_uploader(
        "Upload a spreadsheet or CSV",
        type=["csv", "xls", "xlsx"],
    )
    return selected_countries, strictness.lower(), show_review_tabs, uploaded_file


def render_download_button(label, df, filename):
    if df.empty:
        return
    st.download_button(
        label=label,
        data=dataframe_to_csv_bytes(df),
        file_name=filename,
        mime="text/csv",
    )


def render_metrics(valid_df, ambiguous_df, rejected_df):
    metric_valid, metric_ambiguous, metric_rejected = st.columns(3)
    metric_valid.metric("Valid", len(valid_df))
    metric_ambiguous.metric("Ambiguous", len(ambiguous_df))
    metric_rejected.metric("Rejected", len(rejected_df))


selected_countries, strictness, show_review_tabs, uploaded_file = render_setup()

if uploaded_file is not None:
    if not selected_countries:
        st.error("Select at least one country before processing the file.")
        st.stop()

    with st.spinner("Cleaning phone numbers..."):
        try:
            source_df = load_tabular_file(uploaded_file)
            cleaner = GCCPhoneCleaner(
                allowed_countries=selected_countries,
                strictness=strictness,
            )
            result_df = records_to_dataframe(cleaner.process_dataframe(source_df))
        except Exception as exc:
            st.error(f"Processing failed: {exc}")
            st.stop()

    valid_df = result_df[result_df["status"] == "valid"].reset_index(drop=True)
    ambiguous_df = result_df[result_df["status"] == "ambiguous"].reset_index(drop=True)
    rejected_df = result_df[result_df["status"] == "rejected"].reset_index(drop=True)

    render_metrics(valid_df, ambiguous_df, rejected_df)

    tabs = ["Valid"]
    if show_review_tabs:
        tabs.extend(["Ambiguous", "Rejected"])

    view_tabs = st.tabs(tabs)

    with view_tabs[0]:
        st.dataframe(valid_df, use_container_width=True, hide_index=True)
        render_download_button("Download valid numbers", valid_df, "gcc_phone_numbers_valid.csv")

    if show_review_tabs:
        with view_tabs[1]:
            st.dataframe(ambiguous_df, use_container_width=True, hide_index=True)
            render_download_button(
                "Download ambiguous numbers",
                ambiguous_df,
                "gcc_phone_numbers_ambiguous.csv",
            )

        with view_tabs[2]:
            st.dataframe(rejected_df, use_container_width=True, hide_index=True)
            render_download_button(
                "Download rejected rows",
                rejected_df,
                "gcc_phone_numbers_rejected.csv",
            )
