import pandas as pd
import numpy as np

def apply_etl_step(df, steps):
    """Apply a list of ETL steps to a dataframe. Returns (df, log)."""
    log = []
    for step in steps:
        step_type = step.get("type")
        try:
            if step_type == "remove_nulls":
                strategy = step.get("strategy", "drop")
                col = step.get("column", None)
                before = df.isnull().sum().sum()
                if col and col in df.columns:
                    if strategy == "drop":
                        df = df.dropna(subset=[col])
                    elif strategy == "mean" and df[col].dtype != "object":
                        df[col] = df[col].fillna(df[col].mean())
                    elif strategy == "median" and df[col].dtype != "object":
                        df[col] = df[col].fillna(df[col].median())
                    elif strategy == "mode":
                        df[col] = df[col].fillna(df[col].mode()[0] if not df[col].mode().empty else "Unknown")
                    elif strategy == "zero":
                        df[col] = df[col].fillna(0)
                    elif strategy == "empty":
                        df[col] = df[col].fillna("")
                else:
                    if strategy == "drop":
                        df = df.dropna()
                    else:
                        df = df.fillna(0)
                after = df.isnull().sum().sum()
                log.append(f"Remove Nulls: {before - after} null values removed")

            elif step_type == "rename_column":
                old_name = step.get("old_name")
                new_name = step.get("new_name")
                if old_name in df.columns and new_name:
                    df = df.rename(columns={old_name: new_name})
                    log.append(f"Rename: '{old_name}' → '{new_name}'")

            elif step_type == "change_dtype":
                col = step.get("column")
                target_type = step.get("dtype")
                if col in df.columns:
                    if target_type == "int":
                        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
                    elif target_type == "float":
                        df[col] = pd.to_numeric(df[col], errors="coerce")
                    elif target_type == "str":
                        df[col] = df[col].astype(str)
                    elif target_type == "datetime":
                        df[col] = pd.to_datetime(df[col], errors="coerce")
                    log.append(f"Type Change: '{col}' → {target_type}")

            elif step_type == "drop_column":
                col = step.get("column")
                if col in df.columns:
                    df = df.drop(columns=[col])
                    log.append(f"Drop Column: '{col}' removed")

            elif step_type == "drop_duplicates":
                before = len(df)
                df = df.drop_duplicates()
                log.append(f"Drop Duplicates: {before - len(df)} rows removed")

            elif step_type == "create_column":
                new_col = step.get("name")
                expression = step.get("expression", "")
                if new_col and expression:
                    # Safe eval with column references
                    local_vars = {col: df[col] for col in df.columns}
                    df[new_col] = eval(expression, {"__builtins__": {}}, local_vars)
                    log.append(f"Create Column: '{new_col}' = {expression}")

            elif step_type == "filter_rows":
                col = step.get("column")
                op = step.get("operator", "==")
                val = step.get("value")
                before = len(df)
                if col in df.columns and val is not None:
                    if op == "==":
                        df = df[df[col].astype(str) == str(val)]
                    elif op == "!=":
                        df = df[df[col].astype(str) != str(val)]
                    elif op == ">":
                        df = df[pd.to_numeric(df[col], errors="coerce") > float(val)]
                    elif op == "<":
                        df = df[pd.to_numeric(df[col], errors="coerce") < float(val)]
                    elif op == "contains":
                        df = df[df[col].astype(str).str.contains(str(val), na=False)]
                log.append(f"Filter: {col} {op} {val} → {before - len(df)} rows removed")

            elif step_type == "trim_strings":
                col = step.get("column", None)
                if col and col in df.columns:
                    df[col] = df[col].astype(str).str.strip()
                else:
                    for c in df.select_dtypes(include="object").columns:
                        df[c] = df[c].str.strip()
                log.append(f"Trim Strings: whitespace removed")

            elif step_type == "to_lowercase":
                col = step.get("column")
                if col and col in df.columns:
                    df[col] = df[col].astype(str).str.lower()
                    log.append(f"Lowercase: '{col}' converted")

        except Exception as e:
            log.append(f"Error in {step_type}: {str(e)}")

    return df, log
