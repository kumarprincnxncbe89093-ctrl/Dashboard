# Indian Union Budget Analysis Dashboard

An interactive Dash dashboard and notebook analysis of Indian Union Budget allocations across FY 2021–22 through FY 2023–24. The project explores actuals, budget estimates and revised estimates through charts and tables.

## Explore the project

- Compare spending across years and ministries.
- Examine revenue and capital allocations and drill into budget scopes.
- Use the notebook for exploratory analysis and the Dash app for interactive views.
- Review the generated charts, report and interface snapshots in `project_report_output/`.

## Run the dashboard

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open the URL printed by the app. The default port starts at 8210 and the app can select another available port. Set `DASH_PORT` to choose a starting port. The dashboard has a development login. Set `DASH_ADMIN_USER` and `DASH_ADMIN_PASSWORD` before exposing it beyond your local machine.

## Run the analysis

```bash
jupyter notebook
```

Open `Indian_Union_Budget_Analysis.ipynb` for the analysis or `app.ipynb` for the dashboard notebook. To regenerate the report artifacts, review and run `generate_project_report.py`.

## Dashboard walkthrough

The welcome and sign-in screens lead to the budget dashboard. Use the scope controls to explore ministry and department allocations, then inspect the executive spotlight, KPI cards and chart panels. The Matplotlib, Plotly and Seaborn panels present trends, rankings, allocation mixes and distributions. The table provides a closer look at the underlying records.

## Data and calculations

`app.py` loads the CSV in `data/`, cleans column labels and builds summaries for actual expenditure, budget estimates and revised estimates. The analysis includes FY 2021–22 actuals, FY 2022–23 budget and revised estimates, and FY 2023–24 budget estimates. When interpreting changes, compare the estimate types as well as the fiscal years.

The project includes notebooks for exploratory analysis and the dashboard. The report generator creates charts, an HTML report, a PDF report and a code appendix in `project_report_output/`. Review existing output before regenerating it because the script writes to those paths.

## Review materials

- [Dashboard screenshots](project_report_output/output_snapshots/)
- [HTML project report](project_report_output/indian_union_budget_project_report.html)
- [Generated charts](project_report_output/charts/)

## Configuration

The local dashboard reads `DASH_ADMIN_USER`, `DASH_ADMIN_PASSWORD` and `DASH_PORT` from the environment. The built-in login is for demonstration. Use your own credentials and a production-grade authentication design before public deployment.

## Project map

- `app.py` — interactive Dash application
- `data/indian_union_budget_fy_21_22_to_23_24.csv` — dashboard dataset
- `Indian_Union_Budget_Analysis.ipynb` — exploratory analysis
- `generate_project_report.py` — chart and report generation
- `assets/` — styling and images
- `project_report_output/` — generated reports and charts

## Contributors

The original project README credits Prince Kumar, Abhinav Kumar, Shivam Kumar and Nitesh Kumar.
