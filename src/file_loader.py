"""
Reads uploaded CSV or Excel files into Pandas DataFrames, with basic
error handling for common problems: wrong file type, empty file, or a
file that isn't valid CSV/Excel at all.
"""

import pandas as pd


class FileLoadError(Exception):
    """Raised when an uploaded file cannot be read into a DataFrame.
    Using a custom exception (instead of letting raw Pandas errors bubble
    up) lets us show the user a clear, friendly message instead of a
    scary technical traceback."""
    pass


def load_uploaded_file(uploaded_file) -> pd.DataFrame:
    """
    Takes a Streamlit UploadedFile object and returns a Pandas DataFrame.

    Input:
        uploaded_file: the object Streamlit's st.file_uploader() returns.
                        It has a .name attribute (the filename) and behaves
                        like a file you can read from.

    Output:
        A pandas DataFrame containing the file's data.

    Raises:
        FileLoadError if the file is missing, empty, or unreadable.
    """
    if uploaded_file is None:
        raise FileLoadError("No file was provided.")

    filename = uploaded_file.name.lower()

    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        elif filename.endswith(".xlsx") or filename.endswith(".xls"):
            df = pd.read_excel(uploaded_file)
        else:
            raise FileLoadError(
                f"Unsupported file type: '{uploaded_file.name}'. "
                "Please upload a .csv or .xlsx file."
            )
    except pd.errors.EmptyDataError:
        raise FileLoadError(f"The file '{uploaded_file.name}' is empty.")
    except Exception as exc:
        # Catches anything else Pandas might throw (corrupted file,
        # wrong encoding, etc.) and re-raises it as our own clear error type.
        raise FileLoadError(
            f"Could not read '{uploaded_file.name}'. It may be corrupted "
            f"or not a valid CSV/Excel file. Details: {exc}"
        )

    if df.empty:
        raise FileLoadError(f"The file '{uploaded_file.name}' contains no rows.")

    return df