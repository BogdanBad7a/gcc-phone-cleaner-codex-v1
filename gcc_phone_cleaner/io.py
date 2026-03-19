from io import BytesIO

import pandas as pd

from gcc_phone_cleaner.parser import records_as_dicts


def load_tabular_file(uploaded_file) -> pd.DataFrame:
    filename = uploaded_file.name.lower()

    if filename.endswith(".csv"):
        dataframe = pd.read_csv(uploaded_file)
        dataframe["__sheet_name__"] = "CSV"
        return dataframe

    workbook = pd.ExcelFile(uploaded_file)
    frames = []
    for sheet_name in workbook.sheet_names:
        sheet_df = pd.read_excel(workbook, sheet_name=sheet_name)
        sheet_df["__sheet_name__"] = sheet_name
        frames.append(sheet_df)
    if not frames:
        raise ValueError("The uploaded workbook does not contain readable sheets.")
    return pd.concat(frames, ignore_index=True)


def records_to_dataframe(records) -> pd.DataFrame:
    dataframe = pd.DataFrame(records_as_dicts(records))
    if dataframe.empty:
        return pd.DataFrame(
            columns=[
                "source_sheet",
                "source_row",
                "source_column",
                "source_value",
                "candidate",
                "cleaned_number",
                "status",
                "detected_country",
                "number_type",
                "confidence",
                "notes",
            ]
        )
    return dataframe.sort_values(
        by=["status", "detected_country", "cleaned_number", "source_sheet", "source_row"],
        ascending=[True, True, True, True, True],
    ).reset_index(drop=True)


def dataframe_to_csv_bytes(dataframe: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    dataframe.to_csv(buffer, index=False)
    return buffer.getvalue()
