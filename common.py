"""Reusable fail-closed data ingestion and reporting utilities."""
from pathlib import Path
import json
import sqlite3
import pandas as pd
import numpy as np

def clean(fact, dim, key, foreign, date, numeric, rules):
    """Validate, quarantine and join records; preserve raw data."""
    f = fact.copy()
    if dim[foreign].isna().any() or dim[foreign].duplicated().any():
        raise ValueError("Dimension keys must be present and unique")
    f[date] = pd.to_datetime(f[date], errors="coerce")
    for col in numeric:
        f[col] = pd.to_numeric(f[col], errors="coerce")
    checks = {
        "missing_primary_key": f[key].isna(),
        "duplicate_primary_key": f[key].duplicated(keep="first"),
        "invalid_date": f[date].isna(),
        "unknown_foreign_key": ~f[foreign].isin(dim[foreign]),
    }
    checks.update({f"rule_{name}": mask for name, mask in rules(f).items()})
    reason = pd.Series("", index=f.index)
    for name, mask in checks.items():
        reason = reason + np.where(mask.fillna(True), name + ";", "")
    rejected = f.loc[reason.ne("")].copy()
    rejected["quality_reason"] = reason[reason.ne("")]
    accepted = f.loc[reason.eq("")].merge(dim, on=foreign, how="left", validate="many_to_one")
    audit = pd.DataFrame({"check": list(checks), "failed_rows": [int(m.fillna(True).sum()) for m in checks.values()]})
    if len(accepted) + len(rejected) != len(f):
        raise AssertionError("Reconciliation failed")
    return accepted, rejected, audit

def safe_div(x, y):
    return float(x / y) if y else 0.0

def table(df):
    """JSON-compatible rows with blanks for unknowns."""
    return json.loads(df.to_json(orient="records", date_format="iso"))

def run(root, config, generate, prepare, analyze):
    root = Path(root)
    raw = root / "data"
    out = root / "outputs"
    raw.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    factp, dimp = raw / config["fact_file"], raw / config["dim_file"]
    if factp.exists() != dimp.exists():
        raise FileNotFoundError("Both source CSVs are required; restore the missing file or remove both to regenerate.")
    if not factp.exists():
        fact, dim = generate()
        fact.to_csv(factp, index=False)
        dim.to_csv(dimp, index=False)
    fact, dim = pd.read_csv(factp), pd.read_csv(dimp)
    cleaned, rejected, audit = prepare(fact, dim)
    if cleaned.empty:
        raise ValueError("No valid records remain after validation")
    scope = config["filter"]
    views = {}
    for label, subset in [("All records", cleaned)] + [(str(v), cleaned.loc[cleaned[scope].eq(v)]) for v in sorted(cleaned[scope].dropna().unique())]:
        metrics, series, reports = analyze(subset)
        views[label] = {"metrics": metrics, "series": table(series), "reports": {k:table(v) for k,v in reports.items()}}
    _, _, reports = analyze(cleaned)
    cleaned.to_csv(out / "cleaned_data.csv", index=False)
    rejected.to_csv(out / "rejected_records.csv", index=False)
    audit.to_csv(out / "quality_audit.csv", index=False)
    for name, df in reports.items():
        df.to_csv(out / (name + ".csv"), index=False)
    with sqlite3.connect(out / "analytics.sqlite") as con:
        fact.to_sql("raw_fact", con, if_exists="replace", index=False)
        dim.to_sql("dimension", con, if_exists="replace", index=False)
        cleaned.to_sql("fact", con, if_exists="replace", index=False)
        rejected.to_sql("quarantine", con, if_exists="replace", index=False)
        con.executescript((root / "sql" / "analysis.sql").read_text())
        sql_summary = pd.read_sql_query("SELECT * FROM kpi_summary", con)
        sql_summary.to_csv(out / "sql_kpi_summary.csv", index=False)
    payload = {"title": config["title"], "subtitle": config["subtitle"], "filter":scope.replace("_"," ").title(),
               "chart":config["chart"], "views":views, "quality":{"raw":len(fact), "accepted":len(cleaned), "rejected":len(rejected)},
               "audit":table(audit)}
    template = (root/"dashboard_template.html").read_text()
    txt = json.dumps(payload, allow_nan=False).replace("<", "\\u003c")
    (out / "dashboard.html").write_text(template.replace("/*__DATA__*/", txt), encoding="utf-8")
    (out / "results.json").write_text(json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8")
    print(f"{config['title']}: {len(fact)} raw / {len(cleaned)} valid / {len(rejected)} quarantined")
    return cleaned, rejected, audit, sql_summary

def inject_errors(df, key, foreign):
    duplicate = df.iloc[[0]].copy()
    bad = df.iloc[[1]].copy()
    bad[key] = 999999
    bad[foreign] = 999999
    return pd.concat([df, duplicate, bad], ignore_index=True)
