# Indian Union Budget Analysis Notebook

This project now uses the dataset `data/indian_union_budget_fy_21_22_to_23_24.csv` and the main submission file is `Indian_Union_Budget_Analysis.ipynb`.

## Group Members

- Prince Kumar - 250101370075
- Abhinav Kumar - 250101370064
- Shivam Kumar - 250101370072
- Nitesh Kumar - 250101370089

## Project structure

- `Indian_Union_Budget_Analysis.ipynb`: main Jupyter notebook for analysis
- `data/indian_union_budget_fy_21_22_to_23_24.csv`: dataset used by the notebook
- `requirements.txt`: Python dependencies for running the notebook
- `app.py`: original Dash app kept in the workspace

## Open in Jupyter Notebook or Anaconda Navigator

```bash
python3 -m pip install -r requirements.txt
jupyter notebook
```

Then open `Indian_Union_Budget_Analysis.ipynb` and run all cells.

If you use Anaconda Navigator, open the project folder and launch the same notebook from there.

## Notes

- The notebook cleans the column names and renames the repeated revised-estimate column by position so the analysis stays consistent.
- The analysis covers FY 2021-22 actuals, FY 2022-23 budget estimates, FY 2022-23 revised estimates, and FY 2023-24 budget estimates.
