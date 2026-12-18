# Digital Product User Behavior & Testing Analytics

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![SQL](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white) ![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?logo=pandas) ![Power BI](https://img.shields.io/badge/Power%20BI-DAX%20starter-F2C811?logo=powerbi)

An independently runnable portfolio demonstration aligned with Sara Siddiqui's data analytics project topics.

## Analysis preview

![Analysis generated from the synthetic data](assets/analysis_preview.png)

## Business objective

Distinct-user funnel, fixed user assignment, conversion difference, pooled two-proportion z-test and exact day-7 return activity.

## Data and methodology

- Inputs: `data/events.csv` and `data/users.csv` (deterministically generated synthetic data).
- Data dictionary (source columns): event_id, user_id, event_date, variant, converted, stage; user_id, platform, assigned_variant.
- Validate identifiers, dates, foreign keys and domain rules; quarantine invalid rows without modifying raw files.
- Perform a many-to-one dimension join, calculate domain metrics with pandas, load raw and validated data into SQLite, and reconcile key SQL calculations.
- Export reports, quality audit, and a standalone interactive HTML dashboard with a **platform** slicer.
- Two intentional bad input records demonstrate quarantine and reconciliation.

## Quick start

Python 3.12 recommended. From the repository root:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
python -m unittest discover -s tests -v
```

Open **outputs/dashboard.html** in a browser (no server or internet required). Select a filter and report, then export its CSV. The bundled dashboard is a generated snapshot; rerun the pipeline after editing inputs. To regenerate all synthetic data, remove both source CSVs and run again. The SQL database is created under outputs; run the views in SQLite or use the already exported SQL summary.

## Repository layout

```
data/              Synthetic fact and lookup CSVs
project.py         Domain generator, validation and analytics
common.py          Auditing, database load, dashboard generation
run.py             End-to-end execution
sql/analysis.sql   KPI and analytical SQL views
tests/             Automated reconciliation and filter checks
outputs/           Results, quality audit and offline dashboard
powerbi/           CSV import guide and DAX measures
.github/workflows/ Continuous integration workflow
```

## Interpretation and limitations

Synthetic randomized assignment. The z-test is exploratory, assumes independent users and adequate expected counts; no claims about actual product impact. All users have at least seven days of observation in the generated dataset.

All figures are simulated, not employer or client data. This demonstration is newly built from the earlier practice-lab concept; it is not evidence of production deployment. Please review, run and understand the work before presenting it in an interview.

## Author / portfolio

Prepared for Sara Siddiqui · Chicago, IL · [GitHub profile](https://github.com/siddiquisara2603-Analyst).
