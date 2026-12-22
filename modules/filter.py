import pandas as pd

def apply_filter(df, column, value):
    if value == "ALL" or value is None or value == "":
        return df
    if column not in df.columns:
        return df
    return df[df[column].astype(str) == str(value)]
