# Indian Union Budget Analysis Project

This project uses the dataset `data/indian_union_budget_fy_21_22_to_23_24.csv` and now includes both:

- `Indian_Union_Budget_Analysis.ipynb` for Jupyter Notebook / Anaconda Navigator
- `app.py` for the enhanced Dash web dashboard
- `app.ipynb` for the same Dash dashboard in notebook format

## Group Members

- Prince Kumar - 250101370075
- Abhinav Kumar - 250101370064
- Shivam Kumar - 250101370072
- Nitesh Kumar - 250101370089

## Project structure

- `Indian_Union_Budget_Analysis.ipynb`: Jupyter notebook version of the analysis
- `app.py`: enhanced Dash dashboard with welcome page, login page, and interactive charts
- `app.ipynb`: notebook version of the Dash dashboard for Jupyter/Anaconda use
- `data/indian_union_budget_fy_21_22_to_23_24.csv`: dataset used by the notebook
- `requirements.txt`: Python dependencies for running the notebook
- `assets/styles.css`: dashboard styling

## Open in Jupyter Notebook or Anaconda Navigator

```bash
python3 -m pip install -r requirements.txt
jupyter notebook
```

Then open `Indian_Union_Budget_Analysis.ipynb` and run all cells.

If you use Anaconda Navigator, open the project folder and launch the same notebook from there.

To run the dashboard in notebook form, open `app.ipynb`, run the setup cells, and then run the last cell to start Dash in external Jupyter mode.

## Run the Dash dashboard

```bash
python3 -m pip install -r requirements.txt
python3 app.py
```

Then open [http://127.0.0.1:8205](http://127.0.0.1:8205).

Default login:

- Username: `admin`
- Password: `budget2024`

## Notes

- The notebook cleans the column names and renames the repeated revised-estimate column by position so the analysis stays consistent.
- The analysis covers FY 2021-22 actuals, FY 2022-23 budget estimates, FY 2022-23 revised estimates, and FY 2023-24 budget estimates.
- The Dash dashboard uses the same cleaned dataset and presents Matplotlib, Plotly, and Seaborn views with scope-wise drilldown.
# Dashboard
