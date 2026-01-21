import pandas as pd
import io

def convert_to_dataframe(items):
    """Converts a list of DynamoDB items to a Pandas DataFrame."""
    if not items:
        return pd.DataFrame()
    return pd.DataFrame(items)

def prepare_csv_download(df):
    """Prepares a DataFrame for CSV download with Excel compatibility."""
    output = io.StringIO()
    # Using utf-8-sig for Excel compatibility (BOM)
    df.to_csv(output, index=False, encoding='utf-8-sig', sep=';')
    return output.getvalue()
