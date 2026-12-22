import pandas as pd

def load_data(file):
    if hasattr(file, 'name'):
        name = file.name
    elif isinstance(file, str):
        name = file
    else:
        name = ""
    if name.endswith(".csv"):
        df = pd.read_csv(file)
    elif name.endswith((".xlsx", ".xls")):
        df = pd.read_excel(file)
    else:
        try:
            df = pd.read_csv(file)
        except Exception:
            df = pd.read_excel(file)
    df.columns = [str(c).strip() for c in df.columns]
    return df
