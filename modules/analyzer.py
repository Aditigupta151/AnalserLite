import pandas as pd

def get_columns(df):
    return list(df.columns)

def analyze_column(df, column):
    if column not in df.columns:
        return None
    if df[column].dtype == "object" or df[column].nunique() < 50:
        return df[column].value_counts().head(20)
    else:
        return df[column].value_counts(bins=10).sort_index()

def get_summary_stats(df):
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    categorical_cols = df.select_dtypes(include="object").columns.tolist()
    missing = int(df.isnull().sum().sum())
    stats = {
        "rows": len(df), "cols": len(df.columns),
        "numeric_cols": numeric_cols, "categorical_cols": categorical_cols,
        "missing": missing,
        "completeness": round((1 - missing / max(df.size, 1)) * 100, 1),
        "numeric_summary": {}
    }
    for col in numeric_cols[:5]:
        s = df[col].describe()
        stats["numeric_summary"][col] = {
            "mean": round(float(s["mean"]), 2),
            "min": round(float(s["min"]), 2),
            "max": round(float(s["max"]), 2),
            "std": round(float(s["std"]), 2),
        }
    return stats

def get_extended_stats(df):
    col_stats = []
    for col in df.columns:
        series = df[col]
        missing = int(series.isnull().sum())
        missing_pct = round(missing / len(df) * 100, 1) if len(df) else 0
        unique = int(series.nunique())
        dtype = str(series.dtype)
        stat = {
            "name": col, "dtype": dtype, "missing": missing,
            "missing_pct": missing_pct, "unique": unique, "total": len(df)
        }
        if "int" in dtype or "float" in dtype:
            stat.update({
                "min": round(float(series.min()), 3) if not series.empty else None,
                "max": round(float(series.max()), 3) if not series.empty else None,
                "mean": round(float(series.mean()), 3) if not series.empty else None,
                "std": round(float(series.std()), 3) if not series.empty else None,
                "median": round(float(series.median()), 3) if not series.empty else None,
            })
        elif dtype == "object":
            top = series.value_counts().head(3)
            stat["top_values"] = [{"value": str(k), "count": int(v)} for k, v in top.items()]
        col_stats.append(stat)
    duplicated_rows = int(df.duplicated().sum())
    return {
        "columns": col_stats,
        "duplicated_rows": duplicated_rows,
        "duplicated_rows_pct": round(duplicated_rows / max(len(df), 1) * 100, 1),
        "memory_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2)
    }
