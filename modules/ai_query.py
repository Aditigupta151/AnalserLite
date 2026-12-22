import json, os

def ask_ai(df, query):
    columns = list(df.columns)
    dtypes = {col: str(df[col].dtype) for col in columns}
    sample_vals = {}
    for col in columns[:8]:
        if df[col].dtype == "object":
            sample_vals[col] = df[col].dropna().unique()[:5].tolist()
        else:
            sample_vals[col] = {"min": float(df[col].min()), "max": float(df[col].max())}

    prompt = f"""You are a data analyst AI for a BI dashboard tool called AnalyserLite.

Dataset info:
- Columns: {columns}
- Data types: {dtypes}
- Sample values: {json.dumps(sample_vals, default=str)}
- Total rows: {len(df)}

User query: "{query}"

Analyze the query and return ONLY valid JSON with these fields:
{{
    "column": "exact_column_name_from_list",
    "filter": "specific_value_or_ALL",
    "chart": "bar|pie|line|scatter",
    "insight": "2-3 sentence explanation of what this chart shows and key patterns to look for"
}}

Rules:
- column MUST be from the columns list above
- filter must be "ALL" or an exact value from that column
- chart should be the most appropriate type for the data
- insight should be helpful and specific"""

    try:
        import urllib.request
        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        if not api_key:
            raise Exception("No API key")
        payload = json.dumps({
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 300,
            "messages": [{"role": "user", "content": prompt}]
        }).encode()
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01"
            }
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read())
            content = result["content"][0]["text"].strip()
            if "```" in content:
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            return json.loads(content.strip())
    except Exception as e:
        print("AI Error:", e)
        col = columns[0] if columns else "unknown"
        return {
            "column": col,
            "filter": "ALL",
            "chart": "bar",
            "insight": f"Showing distribution of {col}. Configure your ANTHROPIC_API_KEY for AI-powered insights."
        }
