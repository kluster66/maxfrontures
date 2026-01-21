import pandas as pd
from src.export_utils import convert_to_dataframe, prepare_csv_download

def test_convert_to_dataframe():
    items = [{'id': '1', 'val': 'a'}, {'id': '2', 'val': 'b'}]
    df = convert_to_dataframe(items)
    assert len(df) == 2
    assert list(df.columns) == ['id', 'val']

def test_prepare_csv_download():
    df = pd.DataFrame([{'a': 1, 'b': 2}])
    csv_str = prepare_csv_download(df)
    
    # Check if string starts with UTF-8-SIG BOM
    assert csv_str.startswith('\ufeff')
    assert "a;b" in csv_str
    assert "1;2" in csv_str
