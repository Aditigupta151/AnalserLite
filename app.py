from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import pandas as pd
import json, os, uuid, time
from werkzeug.utils import secure_filename
from modules.data_loader import load_data
from modules.analyzer import get_columns, analyze_column, get_summary_stats, get_extended_stats
from modules.filter import apply_filter
from modules.ai_query import ask_ai
from modules.etl import apply_etl_step
from modules.forecasting import run_forecast

app = Flask(__name__)
app.secret_key = "analyserlite_secret_2024"
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

USERS = {
    "admin": {"password": "admin123", "name": "Admin User", "role": "Admin", "avatar": "AU"},
    "demo":  {"password": "demo123",  "name": "Demo User",  "role": "Analyst", "avatar": "DU"},
}
DATASETS   = {}
DASHBOARDS = {}
REPORTS    = {}
AI_HISTORY = {}

def get_user():
    return session.get("user")

def user_datasets(user):
    return DATASETS.get(user, {})

def require_login(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated

@app.route("/")
def index():
    if "user" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("dashboard"))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        if username in USERS and USERS[username]["password"] == password:
            session["user"] = username
            session["name"] = USERS[username]["name"]
            session["role"] = USERS[username]["role"]
            session["avatar"] = USERS[username]["avatar"]
            return redirect(url_for("dashboard"))
        error = "Invalid username or password."
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html", user=session)

@app.route("/upload", methods=["POST"])
@require_login
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"})
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"})
    filename = secure_filename(file.filename)
    uid = str(uuid.uuid4())[:8]
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], f"{uid}_{filename}")
    file.save(save_path)
    try:
        df = load_data(save_path)
        user = get_user()
        if user not in DATASETS:
            DATASETS[user] = {}
        DATASETS[user][uid] = {
            "df": df, "path": save_path, "name": filename,
            "rows": len(df), "cols": len(df.columns),
            "created": time.strftime("%Y-%m-%d %H:%M"), "id": uid
        }
        session["active_dataset"] = uid
        session.modified = True
        return jsonify({
            "success": True, "id": uid,
            "columns": get_columns(df), "rows": len(df), "cols": len(df.columns),
            "name": filename, "preview": df.head(5).to_dict(orient="records"),
            "dtypes": {col: str(df[col].dtype) for col in df.columns}
        })
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route("/api/datasets")
@require_login
def api_datasets():
    user = get_user()
    result = [{"id": v["id"], "name": v["name"], "rows": v["rows"],
               "cols": v["cols"], "created": v["created"]}
              for v in user_datasets(user).values()]
    return jsonify({"datasets": result})

@app.route("/api/dataset/activate", methods=["POST"])
@require_login
def api_activate_dataset():
    data = request.json
    ds_id = data.get("id")
    user = get_user()
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "Dataset not found"})
    session["active_dataset"] = ds_id
    session.modified = True
    info = ds[ds_id]
    df = info["df"]
    return jsonify({
        "success": True, "id": ds_id, "name": info["name"],
        "rows": info["rows"], "cols": info["cols"],
        "columns": get_columns(df),
        "preview": df.head(5).to_dict(orient="records"),
        "dtypes": {col: str(df[col].dtype) for col in df.columns}
    })

@app.route("/api/dataset/delete", methods=["POST"])
@require_login
def api_delete_dataset():
    data = request.json
    ds_id = data.get("id")
    user = get_user()
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "Dataset not found"})
    info = ds.pop(ds_id)
    try:
        if os.path.exists(info["path"]):
            os.remove(info["path"])
    except Exception:
        pass
    if session.get("active_dataset") == ds_id:
        session.pop("active_dataset", None)
    return jsonify({"success": True})

@app.route("/api/dataset/preview", methods=["POST"])
@require_login
def api_dataset_preview():
    user = get_user()
    data = request.json or {}
    ds_id = data.get("id") or session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "Dataset not found"})
    df = ds[ds_id]["df"]
    extended = get_extended_stats(df)
    return jsonify({
        "name": ds[ds_id]["name"], "rows": len(df), "cols": len(df.columns),
        "columns": list(df.columns),
        "dtypes": {col: str(df[col].dtype) for col in df.columns},
        "preview": df.head(100).to_dict(orient="records"),
        "extended": extended
    })

@app.route("/values", methods=["POST"])
@require_login
def values():
    data = request.json
    column = data.get("column")
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"values": []})
    df = ds[ds_id]["df"]
    if column not in df.columns:
        return jsonify({"values": []})
    if df[column].dtype == "object" or df[column].nunique() < 50:
        vals = sorted([str(v) for v in df[column].dropna().unique()])
    else:
        vals = []
    return jsonify({"values": vals, "dtype": str(df[column].dtype)})

@app.route("/analyze", methods=["POST"])
@require_login
def analyze():
    data = request.json
    column = data.get("column")
    value = data.get("value", "ALL")
    chart_type = data.get("chart_type", "bar")
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset loaded"})
    df = ds[ds_id]["df"]
    filtered_df = apply_filter(df, column, value)
    result = analyze_column(filtered_df, column)
    if result is None:
        return jsonify({"error": "Column not found"})
    labels = [str(x) for x in result.index.tolist()]
    values = result.values.tolist()
    return jsonify({"labels": labels, "values": values, "chart_type": chart_type, "column": column})

@app.route("/stats", methods=["POST"])
@require_login
def stats():
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset loaded"})
    df = ds[ds_id]["df"]
    return jsonify(get_summary_stats(df))

@app.route("/scatter", methods=["POST"])
@require_login
def scatter():
    data = request.json
    x_col = data.get("x")
    y_col = data.get("y")
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset"})
    df = ds[ds_id]["df"]
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if x_col not in numeric_cols or y_col not in numeric_cols:
        return jsonify({"error": "Columns must be numeric"})
    sample = df[[x_col, y_col]].dropna().head(500)
    return jsonify({"x": sample[x_col].tolist(), "y": sample[y_col].tolist(), "x_col": x_col, "y_col": y_col})

@app.route("/ai", methods=["POST"])
@require_login
def ai_query():
    data = request.json
    query = data.get("query", "")
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset loaded"})
    df = ds[ds_id]["df"]
    result = ask_ai(df, query)
    column = result.get("column", df.columns[0])
    filter_val = result.get("filter", "ALL")
    chart = result.get("chart", "bar")
    insight = result.get("insight", "")
    filtered_df = apply_filter(df, column, filter_val)
    analysis = analyze_column(filtered_df, column)
    labels = [str(x) for x in analysis.index.tolist()] if isinstance(analysis, pd.Series) else []
    values = analysis.values.tolist() if isinstance(analysis, pd.Series) else []
    if user not in AI_HISTORY:
        AI_HISTORY[user] = []
    AI_HISTORY[user].insert(0, {"query": query, "column": column, "chart": chart,
                                 "insight": insight, "created": time.strftime("%Y-%m-%d %H:%M")})
    AI_HISTORY[user] = AI_HISTORY[user][:20]
    return jsonify({"column": column, "filter": filter_val, "chart": chart,
                    "insight": insight, "labels": labels, "values": values})

@app.route("/api/ai/history")
@require_login
def ai_history():
    return jsonify({"history": AI_HISTORY.get(get_user(), [])})

@app.route("/api/etl/apply", methods=["POST"])
@require_login
def api_etl_apply():
    data = request.json
    steps = data.get("steps", [])
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset loaded"})
    try:
        df, log = apply_etl_step(ds[ds_id]["df"].copy(), steps)
        return jsonify({"success": True, "log": log, "rows": len(df),
                        "cols": len(df.columns), "columns": list(df.columns),
                        "preview": df.head(5).to_dict(orient="records")})
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route("/api/etl/save", methods=["POST"])
@require_login
def api_etl_save():
    data = request.json
    steps = data.get("steps", [])
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset loaded"})
    try:
        df, log = apply_etl_step(ds[ds_id]["df"].copy(), steps)
        new_id = str(uuid.uuid4())[:8]
        base, ext = os.path.splitext(ds[ds_id]["name"])
        new_name = f"{base}_transformed.csv"
        new_path = os.path.join(app.config["UPLOAD_FOLDER"], f"{new_id}_{new_name}")
        df.to_csv(new_path, index=False)
        DATASETS[user][new_id] = {"df": df, "path": new_path, "name": new_name,
                                   "rows": len(df), "cols": len(df.columns),
                                   "created": time.strftime("%Y-%m-%d %H:%M"), "id": new_id}
        session["active_dataset"] = new_id
        session.modified = True
        return jsonify({"success": True, "id": new_id, "name": new_name, "log": log})
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route("/api/forecast", methods=["POST"])
@require_login
def api_forecast():
    data = request.json
    col = data.get("column")
    period = int(data.get("period", 6))
    model_type = data.get("model", "linear")
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset loaded"})
    try:
        return jsonify(run_forecast(ds[ds_id]["df"], col, period, model_type))
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route("/api/dashboards")
@require_login
def api_dashboards():
    return jsonify({"dashboards": DASHBOARDS.get(get_user(), [])})

@app.route("/api/dashboard/save", methods=["POST"])
@require_login
def api_dashboard_save():
    data = request.json
    user = get_user()
    if user not in DASHBOARDS:
        DASHBOARDS[user] = []
    db_id = data.get("id") or str(uuid.uuid4())[:8]
    name = data.get("name", "Untitled Dashboard")
    widgets = data.get("widgets", [])
    existing = next((d for d in DASHBOARDS[user] if d["id"] == db_id), None)
    if existing:
        existing.update({"name": name, "widgets": widgets, "updated": time.strftime("%Y-%m-%d %H:%M")})
    else:
        DASHBOARDS[user].append({"id": db_id, "name": name, "widgets": widgets,
                                   "created": time.strftime("%Y-%m-%d %H:%M")})
    return jsonify({"success": True, "id": db_id})

@app.route("/api/dashboard/delete", methods=["POST"])
@require_login
def api_dashboard_delete():
    data = request.json
    user = get_user()
    if user in DASHBOARDS:
        DASHBOARDS[user] = [d for d in DASHBOARDS[user] if d["id"] != data.get("id")]
    return jsonify({"success": True})

@app.route("/api/reports")
@require_login
def api_reports():
    return jsonify({"reports": REPORTS.get(get_user(), [])})

@app.route("/api/report/generate", methods=["POST"])
@require_login
def api_report_generate():
    data = request.json
    user = get_user()
    if user not in REPORTS:
        REPORTS[user] = []
    rep_id = str(uuid.uuid4())[:8]
    name = data.get("name", "Report " + time.strftime("%Y-%m-%d"))
    REPORTS[user].insert(0, {"id": rep_id, "name": name, "type": data.get("type", "Summary"),
                              "created": time.strftime("%Y-%m-%d %H:%M"), "status": "Ready"})
    return jsonify({"success": True, "id": rep_id, "name": name})

@app.route("/api/report/delete", methods=["POST"])
@require_login
def api_report_delete():
    data = request.json
    user = get_user()
    if user in REPORTS:
        REPORTS[user] = [r for r in REPORTS[user] if r["id"] != data.get("id")]
    return jsonify({"success": True})

@app.route("/api/home/stats")
@require_login
def api_home_stats():
    user = get_user()
    ds = user_datasets(user)
    activity = []
    for v in list(ds.values())[-3:]:
        activity.append({"type": "dataset", "icon": "upload", "text": f"Uploaded: {v['name']}", "time": v["created"]})
    for r in REPORTS.get(user, [])[:3]:
        activity.append({"type": "report", "icon": "file", "text": f"Report: {r['name']}", "time": r["created"]})
    for h in AI_HISTORY.get(user, [])[:3]:
        activity.append({"type": "ai", "icon": "sparkle", "text": f"AI: {h['query'][:35]}...", "time": h["created"]})
    activity.sort(key=lambda x: x["time"], reverse=True)
    return jsonify({
        "datasets": len(ds), "dashboards": len(DASHBOARDS.get(user, [])),
        "reports": len(REPORTS.get(user, [])), "ai_insights": len(AI_HISTORY.get(user, [])),
        "recent_datasets": list(ds.values())[-5:][::-1],
        "recent_reports": REPORTS.get(user, [])[:5],
        "recent_activity": activity[:8]
    })

if __name__ == "__main__":
    os.makedirs("uploads", exist_ok=True)
    app.run(debug=True, port=5050)

# ─────────────────────────────────────────
# Export Routes
# ─────────────────────────────────────────
from flask import Response, make_response
import io

@app.route("/api/export/csv")
@require_login
def export_csv():
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset loaded"}), 400
    df = ds[ds_id]["df"]
    name = ds[ds_id]["name"].replace(".xlsx","").replace(".xls","").replace(".csv","")
    csv_data = df.to_csv(index=False)
    response = make_response(csv_data)
    response.headers["Content-Disposition"] = f"attachment; filename={name}_export.csv"
    response.headers["Content-Type"] = "text/csv"
    return response

@app.route("/api/export/excel")
@require_login
def export_excel():
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset loaded"}), 400
    df = ds[ds_id]["df"]
    name = ds[ds_id]["name"].replace(".xlsx","").replace(".xls","").replace(".csv","")
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Data")
    output.seek(0)
    response = make_response(output.read())
    response.headers["Content-Disposition"] = f"attachment; filename={name}_export.xlsx"
    response.headers["Content-Type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return response

@app.route("/api/widget/data", methods=["POST"])
@require_login
def api_widget_data():
    """Return chart data for a dashboard widget."""
    data = request.json
    widget_type = data.get("type")
    column = data.get("column")
    aggregation = data.get("aggregation", "sum")
    user = get_user()
    ds_id = session.get("active_dataset")
    ds = user_datasets(user)
    if ds_id not in ds:
        return jsonify({"error": "No dataset loaded"})
    df = ds[ds_id]["df"]
    if not column or column not in df.columns:
        # pick first suitable column
        if widget_type == "kpi":
            num_cols = df.select_dtypes(include="number").columns.tolist()
            column = num_cols[0] if num_cols else df.columns[0]
        else:
            column = df.columns[0]
    try:
        if widget_type == "kpi":
            series = pd.to_numeric(df[column], errors="coerce").dropna()
            agg_map = {
                "sum": float(series.sum()),
                "average": round(float(series.mean()), 2),
                "count": int(len(series)),
                "max": float(series.max()),
                "min": float(series.min()),
            }
            value = agg_map.get(aggregation.lower(), float(series.sum()))
            return jsonify({"value": value, "column": column, "aggregation": aggregation})
        else:
            analysis = analyze_column(df, column)
            if analysis is None:
                return jsonify({"error": "Could not analyze column"})
            labels = [str(x) for x in analysis.index.tolist()]
            values = analysis.values.tolist()
            return jsonify({"labels": labels, "values": values, "column": column})
    except Exception as e:
        return jsonify({"error": str(e)})

# ─────────────────────────────────────────
# Dashboard Load Route (was missing)
# ─────────────────────────────────────────
@app.route("/api/dashboard/load", methods=["POST"])
@require_login
def api_dashboard_load():
    data = request.json
    db_id = data.get("id")
    user = get_user()
    dbs = DASHBOARDS.get(user, [])
    db = next((d for d in dbs if d["id"] == db_id), None)
    if not db:
        return jsonify({"error": "Dashboard not found"})
    return jsonify(db)
