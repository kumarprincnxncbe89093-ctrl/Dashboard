from __future__ import annotations

import html
import json
import math
import os
import re
import shutil
import textwrap
from pathlib import Path

MPL_CACHE_DIR = Path(__file__).resolve().parent / ".cache" / "matplotlib"
MPL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE_DIR))

import matplotlib

matplotlib.use("Agg")

import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
import pandas as pd
import seaborn as sns


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "indian_union_budget_fy_21_22_to_23_24.csv"
LOGO_PATH = BASE_DIR / "assets" / "cutm-logo.jpeg"
OUTPUT_DIR = BASE_DIR / "project_report_output"
CHART_DIR = OUTPUT_DIR / "charts"
PDF_PATH = OUTPUT_DIR / "indian_union_budget_project_report.pdf"
HTML_PATH = OUTPUT_DIR / "indian_union_budget_project_report.html"
CODE_PATH = OUTPUT_DIR / "full_project_code.txt"
OUTPUT_SNAPSHOT_DIR = OUTPUT_DIR / "output_snapshots"
DESKTOP_DIR = Path.home() / "Desktop"

YEAR_CONFIG = {
    "actual": {
        "label": "Actual 2021-22",
        "revenue": "actual_2021_2022_revenue",
        "capital": "actual_2021_2022_capital",
        "total": "actual_2021_2022_total",
    },
    "budget22": {
        "label": "Budget 2022-23",
        "revenue": "budget_2022_2023_revenue",
        "capital": "budget_2022_2023_capital",
        "total": "budget_2022_2023_total",
    },
    "revised22": {
        "label": "Revised 2022-23",
        "revenue": "revised_2022_2023_revenue",
        "capital": "revised_2022_2023_capital",
        "total": "revised_2022_2023_total",
    },
    "budget23": {
        "label": "Budget 2023-24",
        "revenue": "budget_2023_2024_revenue",
        "capital": "budget_2023_2024_capital",
        "total": "budget_2023_2024_total",
    },
}
YEAR_ORDER = list(YEAR_CONFIG.keys())
REPORT_GRAPH_COUNT = 10
REPORT_TEAM_MEMBERS = [
    ("Prince Kumar", "250101370075"),
    ("Abhinav Kumar", "250101370064"),
    ("Shivam Kumar", "250101370072"),
    ("Kadagala Kiran", "250101370068"),
]
PROJECT_GUIDE = "Subhankanta Panda"
PROJECT_FILES = [
    BASE_DIR / "app.py",
    BASE_DIR / "assets" / "styles.css",
    BASE_DIR / "README.md",
    BASE_DIR / "requirements.txt",
    BASE_DIR / "Indian_Union_Budget_Analysis.ipynb",
    BASE_DIR / "app.ipynb",
]
CODE_APPENDIX_FILES = [
    BASE_DIR / "app.ipynb",
]
CODE_APPENDIX_TARGET_PAGES = 15
OUTPUT_SNAPSHOT_SOURCES = [
    {
        "title": "Interface Home Page",
        "caption": "Landing page presenting the project identity, institution details, contributor list, faculty guide information, and top-level budget indicators.",
        "source_path": DESKTOP_DIR / "Screenshot 2026-04-24 at 2.04.17\u202fPM.png",
        "target_name": "01_interface_home_page.png",
    },
    {
        "title": "Secure Workspace Sign-In",
        "caption": "Authentication screen combining secure-access messaging, key workspace metrics, and protected username and password fields for dashboard entry.",
        "source_path": DESKTOP_DIR / "Screenshot 2026-04-24 at 2.04.06\u202fPM.png",
        "target_name": "02_secure_workspace_signin.png",
    },
    {
        "title": "Executive Spotlight and KPI Summary",
        "caption": "Primary analytics section showing the live spotlight charts, quick comparisons, and adaptive KPI cards for the currently selected fiscal lens.",
        "source_path": DESKTOP_DIR / "Screenshot 2026-04-24 at 2.04.33\u202fPM.png",
        "target_name": "03_executive_spotlight_kpi_summary.png",
    },
    {
        "title": "Data Snapshot Ranked Table",
        "caption": "Ranked tabular view for the active portfolio selection, including scheme counts, revenue, capital, total allocation, and capital-share comparison.",
        "source_path": Path(
            "/var/folders/t1/51ys7pgx5w90lzwnwcmqy2sw0000gn/T/TemporaryItems/NSIRD_screencaptureui_MeFx5p/Screenshot 2026-04-24 at 2.33.54\u202fPM.png"
        ),
        "target_name": "04_data_snapshot_ranked_table.png",
    },
]
PDF_CONDENSED_FUNCTIONS = {
    "build_meta_strip",
    "build_signal_band",
    "create_stat_card",
    "build_kpi_cards",
    "create_allocation_mix_pie",
    "create_fiscal_trend_line",
    "create_area_trend_chart",
    "create_stacked_mix_bar",
    "create_share_comparison_chart",
    "create_growth_delta_chart",
    "create_stem_plot",
    "create_lollipop_chart",
    "create_funnel_chart",
    "create_plotly_rank_bar",
    "create_scatter_chart",
    "create_plotly_trend_chart",
    "create_waterfall_chart",
    "create_share_polar_chart",
    "create_spotlight_trend_chart",
    "create_spotlight_mix_chart",
    "create_spotlight_rank_chart",
    "create_treemap_chart",
    "create_sunburst_chart",
    "create_boxplot",
    "create_violinplot",
    "create_stripplot",
    "create_pointplot",
    "create_swarmplot",
    "create_ecdf_plot",
    "create_histplot",
    "create_heatmap",
    "insight_panel",
    "matplotlib_insights",
    "plotly_insights",
    "seaborn_insights",
    "build_table",
    "build_team_grid",
    "build_project_guide_callout",
    "build_spotlight_card",
    "build_spotlight_cards",
    "build_welcome_layout",
    "build_login_layout",
    "build_dashboard_layout",
    "display_page",
    "login_auth",
    "clear_login_error",
    "toggle_password_visibility",
    "logout",
    "update_dashboard_spotlight",
    "update_kpis",
    "update_matplotlib_panel",
    "update_plotly_panel",
    "update_seaborn_panel",
    "update_table",
}


def clean_text(value):
    text = "" if pd.isna(value) else str(value)
    text = text.replace("\xa0", " ").replace("\n", " ")
    return " ".join(text.split())


def compact_budget(amount):
    amount = float(amount)
    if abs(amount) >= 100000:
        return f"{amount / 100000:.2f} lakh crore"
    if abs(amount) >= 1000:
        return f"{amount / 1000:.2f} thousand crore"
    return f"{amount:.2f} crore"


def format_budget(amount):
    return f"Rs. {float(amount):,.2f} crore"


def tick_formatter(value, _):
    if abs(value) >= 100000:
        return f"{value / 100000:.1f} LC"
    if abs(value) >= 1000:
        return f"{value / 1000:.0f}K"
    return f"{value:.0f}"


def load_budget_data(path: Path) -> pd.DataFrame:
    raw_df = pd.read_csv(path)
    renamed_df = raw_df.copy()
    renamed_df.columns = [clean_text(column) for column in renamed_df.columns]

    rename_map = {
        renamed_df.columns[0]: "category",
        renamed_df.columns[1]: "serial_no",
        renamed_df.columns[2]: "ministry_department",
        renamed_df.columns[3]: "scheme",
        renamed_df.columns[4]: "actual_2021_2022_revenue",
        renamed_df.columns[5]: "actual_2021_2022_capital",
        renamed_df.columns[6]: "actual_2021_2022_total",
        renamed_df.columns[7]: "budget_2022_2023_revenue",
        renamed_df.columns[8]: "budget_2022_2023_capital",
        renamed_df.columns[9]: "budget_2022_2023_total",
        renamed_df.columns[10]: "revised_2022_2023_revenue",
        renamed_df.columns[11]: "revised_2022_2023_capital",
        renamed_df.columns[12]: "revised_2022_2023_total",
        renamed_df.columns[13]: "budget_2023_2024_revenue",
        renamed_df.columns[14]: "budget_2023_2024_capital",
        renamed_df.columns[15]: "budget_2023_2024_total",
    }

    df = renamed_df.rename(columns=rename_map)
    for column in ["category", "ministry_department", "scheme"]:
        df[column] = df[column].map(clean_text)

    df["serial_no"] = pd.to_numeric(df["serial_no"], errors="coerce").fillna(0).astype(int)
    numeric_columns = [
        column
        for column in df.columns
        if column not in {"category", "serial_no", "ministry_department", "scheme"}
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0)
    return df


def build_department_summary(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("ministry_department", as_index=False)
        .agg(
            scheme_count=("scheme", "nunique"),
            actual_2021_2022_revenue=("actual_2021_2022_revenue", "sum"),
            actual_2021_2022_capital=("actual_2021_2022_capital", "sum"),
            actual_2021_2022_total=("actual_2021_2022_total", "sum"),
            budget_2022_2023_revenue=("budget_2022_2023_revenue", "sum"),
            budget_2022_2023_capital=("budget_2022_2023_capital", "sum"),
            budget_2022_2023_total=("budget_2022_2023_total", "sum"),
            revised_2022_2023_revenue=("revised_2022_2023_revenue", "sum"),
            revised_2022_2023_capital=("revised_2022_2023_capital", "sum"),
            revised_2022_2023_total=("revised_2022_2023_total", "sum"),
            budget_2023_2024_revenue=("budget_2023_2024_revenue", "sum"),
            budget_2023_2024_capital=("budget_2023_2024_capital", "sum"),
            budget_2023_2024_total=("budget_2023_2024_total", "sum"),
        )
        .sort_values("budget_2023_2024_total", ascending=False)
        .reset_index(drop=True)
    )
    return summary


def build_year_summary(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "year_key": key,
                "year_label": config["label"],
                "revenue": float(df[config["revenue"]].sum()),
                "capital": float(df[config["capital"]].sum()),
                "total": float(df[config["total"]].sum()),
            }
            for key, config in YEAR_CONFIG.items()
        ]
    )


def build_file_inventory(paths=None):
    paths = paths or PROJECT_FILES
    inventory = []
    for path in paths:
        if path.suffix == ".ipynb":
            lines = len(export_notebook_cells(path).splitlines())
            descriptor = f"{path.name} (notebook export)"
        else:
            lines = len(path.read_text(encoding="utf-8", errors="ignore").splitlines())
            descriptor = path.name
        inventory.append(
            {
                "file_name": descriptor,
                "relative_path": str(path.relative_to(BASE_DIR)),
                "line_count": lines,
            }
        )
    return inventory


def build_report_page_map(chart_count: int, output_snapshot_count: int):
    chart_section_start = 11
    chart_pair_pages = math.ceil(chart_count / 2)
    result_summary_page = chart_section_start + chart_pair_pages
    conclusion_page = result_summary_page + 1
    assessment_page = conclusion_page + 1
    appendix_intro_page = assessment_page + 1
    appendix_code_start_page = appendix_intro_page + 1
    appendix_code_end_page = appendix_code_start_page + CODE_APPENDIX_TARGET_PAGES - 1
    output_snapshot_pages = math.ceil(output_snapshot_count / 2)
    appendix_output_start_page = appendix_code_end_page + 1 if output_snapshot_count else None
    appendix_output_end_page = (
        appendix_output_start_page + output_snapshot_pages - 1 if appendix_output_start_page else None
    )
    if appendix_output_end_page is not None:
        course_outcome_page = appendix_output_end_page + 1
    else:
        course_outcome_page = appendix_code_end_page + 1
    faculty_page = course_outcome_page + 1
    return {
        "chart_section_start": chart_section_start,
        "result_summary_page": result_summary_page,
        "conclusion_page": conclusion_page,
        "assessment_page": assessment_page,
        "course_outcome_page": course_outcome_page,
        "faculty_page": faculty_page,
        "appendix_intro_page": appendix_intro_page,
        "appendix_code_start_page": appendix_code_start_page,
        "appendix_code_end_page": appendix_code_end_page,
        "appendix_output_start_page": appendix_output_start_page,
        "appendix_output_end_page": appendix_output_end_page,
    }


def export_notebook_cells(path: Path) -> str:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    parts = [f"# {path.name}", ""]
    code_index = 0
    for cell in notebook.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        code_index += 1
        parts.append(f"# Code Cell {code_index}")
        source = "".join(cell.get("source", [])).rstrip()
        parts.append(source)
        parts.append("")
    return "\n".join(parts).strip() + "\n"


def export_notebook_cells_for_pdf(path: Path) -> str:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    parts = []
    for cell in notebook.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        parts.append("".join(cell.get("source", [])).rstrip())

    full_source = "\n\n".join(part for part in parts if part)
    lines = full_source.splitlines()
    condensed = []
    index = 0
    top_level_def = re.compile(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(")

    while index < len(lines):
        line = lines[index].rstrip()
        match = top_level_def.match(line)
        if match and match.group(1) in PDF_CONDENSED_FUNCTIONS:
            function_name = match.group(1)
            condensed.append(line)
            condensed.append("    # Printable PDF appendix: repetitive layout/visualization body condensed.")
            condensed.append(f"    # Full implementation remains available in {path.name}.")
            condensed.append("    pass")
            index += 1
            while index < len(lines):
                next_line = lines[index]
                if next_line and not next_line.startswith((" ", "\t")):
                    break
                index += 1
            continue

        if line.strip():
            condensed.append(line)
        index += 1

    return "\n".join(condensed).strip() + "\n"


def write_code_bundle():
    sections = []
    for path in CODE_APPENDIX_FILES:
        sections.append("=" * 120)
        sections.append(f"FILE: {path.relative_to(BASE_DIR)}")
        sections.append("=" * 120)
        if path.suffix == ".ipynb":
            sections.append(export_notebook_cells(path).rstrip())
        else:
            sections.append(path.read_text(encoding="utf-8", errors="ignore").rstrip())
        sections.append("")
    CODE_PATH.write_text("\n".join(sections), encoding="utf-8")


def prepare_output_snapshots():
    snapshots = []
    active_targets = {source["target_name"] for source in OUTPUT_SNAPSHOT_SOURCES}
    for existing_path in OUTPUT_SNAPSHOT_DIR.glob("*.png"):
        if existing_path.name not in active_targets:
            existing_path.unlink()

    for source in OUTPUT_SNAPSHOT_SOURCES:
        copied_path = OUTPUT_SNAPSHOT_DIR / source["target_name"]
        original_path = None
        if "source_path" in source:
            source_path = Path(source["source_path"])
            if source_path.exists():
                original_path = source_path
        elif "glob" in source:
            matches = sorted(DESKTOP_DIR.glob(source["glob"]))
            if matches:
                original_path = matches[0]

        if original_path is not None and original_path.resolve() != copied_path.resolve():
            shutil.copy2(original_path, copied_path)
        elif original_path is None and not copied_path.exists():
            continue

        source_label_path = original_path if original_path is not None else copied_path
        snapshots.append(
            {
                "title": source["title"],
                "caption": source["caption"],
                "source_name": source_label_path.name.replace("\u202f", " "),
                "file_name": copied_path.name,
                "path": copied_path,
            }
        )
    return snapshots


def save_figure(fig, output_path: Path):
    fig.tight_layout()
    fig.savefig(output_path, dpi=220, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def chart_summary(title: str, insight: str, file_name: str):
    return {
        "title": title,
        "insight": insight,
        "file_name": file_name,
        "path": CHART_DIR / file_name,
    }


def generate_charts(df: pd.DataFrame, department_summary: pd.DataFrame, year_summary: pd.DataFrame):
    sns.set_theme(style="whitegrid")
    charts = []
    latest_total_col = YEAR_CONFIG["budget23"]["total"]
    latest_revenue_col = YEAR_CONFIG["budget23"]["revenue"]
    latest_capital_col = YEAR_CONFIG["budget23"]["capital"]

    fig, ax = plt.subplots(figsize=(10, 5.8))
    fig.patch.set_facecolor("#fffaf4")
    ax.plot(year_summary["year_label"], year_summary["total"], marker="o", linewidth=3, color="#17324d")
    ax.fill_between(year_summary["year_label"], year_summary["total"], color="#d9b36c", alpha=0.2)
    ax.set_title("Total Budget Trend Across Fiscal Views", fontsize=17, weight="bold", color="#17324d")
    ax.set_ylabel("Allocation (Rs. crore)")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(tick_formatter))
    growth = year_summary.iloc[-1]["total"] - year_summary.iloc[0]["total"]
    peak_row = year_summary.loc[year_summary["total"].idxmax()]
    charts.append(
        chart_summary(
            "Total Budget Trend Across Fiscal Views",
            f"The highest aggregate allocation appears in {peak_row['year_label']} at "
            f"{compact_budget(peak_row['total'])}, and the overall change from the first to the "
            f"last fiscal view is {compact_budget(growth)}.",
            "01_total_budget_trend.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    fig, ax = plt.subplots(figsize=(10, 5.8))
    fig.patch.set_facecolor("#fffaf4")
    ax.bar(year_summary["year_label"], year_summary["revenue"], color="#0f766e", label="Revenue")
    ax.bar(
        year_summary["year_label"],
        year_summary["capital"],
        bottom=year_summary["revenue"],
        color="#d7a03d",
        label="Capital",
    )
    ax.set_title("Revenue and Capital Composition by Fiscal View", fontsize=17, weight="bold", color="#17324d")
    ax.set_ylabel("Allocation (Rs. crore)")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(tick_formatter))
    ax.legend(frameon=False)
    latest_revenue_share = year_summary.iloc[-1]["revenue"] / year_summary.iloc[-1]["total"]
    charts.append(
        chart_summary(
            "Revenue and Capital Composition by Fiscal View",
            f"Revenue expenditure remains the dominant component. In {year_summary.iloc[-1]['year_label']}, "
            f"revenue accounts for {latest_revenue_share:.1%} of the total allocation.",
            "02_revenue_capital_stacked_bar.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    latest_total = year_summary.iloc[-1]["total"]
    latest_revenue = year_summary.iloc[-1]["revenue"]
    latest_capital = year_summary.iloc[-1]["capital"]
    fig, ax = plt.subplots(figsize=(7.4, 6.2))
    fig.patch.set_facecolor("#fffaf4")
    ax.pie(
        [latest_revenue, latest_capital],
        labels=["Revenue", "Capital"],
        autopct="%1.1f%%",
        startangle=90,
        colors=["#0f766e", "#d7a03d"],
        wedgeprops={"width": 0.42, "edgecolor": "#fffaf4", "linewidth": 3},
        textprops={"fontsize": 12, "color": "#17324d"},
    )
    ax.text(0, 0, compact_budget(latest_total), ha="center", va="center", fontsize=13, weight="bold", color="#17324d")
    ax.set_title("Budget 2023-24 Revenue vs Capital Mix", fontsize=17, weight="bold", color="#17324d")
    charts.append(
        chart_summary(
            "Budget 2023-24 Revenue vs Capital Mix",
            f"For Budget 2023-24, the combined allocation is {compact_budget(latest_total)} with "
            f"revenue at {latest_revenue / latest_total:.1%} and capital at {latest_capital / latest_total:.1%}.",
            "03_budget_2023_mix_pie.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    top_10_departments = department_summary.nlargest(10, latest_total_col).sort_values(latest_total_col)
    leader = top_10_departments.iloc[-1]
    fig, ax = plt.subplots(figsize=(11, 6.2))
    fig.patch.set_facecolor("#fffaf4")
    ax.barh(top_10_departments["ministry_department"], top_10_departments[latest_total_col], color="#c77830")
    ax.set_title("Top 10 Ministries by Budget 2023-24 Allocation", fontsize=17, weight="bold", color="#17324d")
    ax.set_xlabel("Allocation (Rs. crore)")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(tick_formatter))
    charts.append(
        chart_summary(
            "Top 10 Ministries by Budget 2023-24 Allocation",
            f"The leading ministry is {leader['ministry_department']}, with "
            f"{compact_budget(leader[latest_total_col])} allocated in Budget 2023-24.",
            "04_top_10_ministries_bar.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    heatmap_df = (
        department_summary.nlargest(10, latest_total_col)[["ministry_department"] + [YEAR_CONFIG[key]["total"] for key in YEAR_ORDER]]
        .set_index("ministry_department")
        .rename(columns={YEAR_CONFIG[key]["total"]: YEAR_CONFIG[key]["label"] for key in YEAR_ORDER})
    )
    fig, ax = plt.subplots(figsize=(11.2, 7.2))
    fig.patch.set_facecolor("#fffaf4")
    sns.heatmap(heatmap_df, cmap="YlOrBr", linewidths=0.4, ax=ax)
    ax.set_title("Top 10 Ministries Across All Fiscal Views", fontsize=17, weight="bold", color="#17324d")
    ax.set_xlabel("")
    ax.set_ylabel("")
    charts.append(
        chart_summary(
            "Top 10 Ministries Across All Fiscal Views",
            "The heatmap shows that the same high-value ministries continue to dominate across the four budget views, "
            "but the intensity still changes period by period, which is useful for spotting shifts in priority.",
            "05_top_10_ministries_heatmap.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    delta_df = year_summary.assign(change=year_summary["total"].diff()).iloc[1:].copy()
    delta_colors = ["#0f766e" if value >= 0 else "#b85745" for value in delta_df["change"]]
    fig, ax = plt.subplots(figsize=(10, 5.8))
    fig.patch.set_facecolor("#fffaf4")
    ax.bar(delta_df["year_label"], delta_df["change"], color=delta_colors, width=0.55)
    ax.axhline(0, color="#17324d", linewidth=1)
    ax.set_title("Change in Aggregate Allocation Between Fiscal Views", fontsize=17, weight="bold", color="#17324d")
    ax.set_ylabel("Difference (Rs. crore)")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(tick_formatter))
    biggest_delta = delta_df.iloc[delta_df["change"].abs().idxmax() - delta_df.index[0]]
    charts.append(
        chart_summary(
            "Change in Aggregate Allocation Between Fiscal Views",
            f"The sharpest movement occurs at {biggest_delta['year_label']}, where the aggregate allocation changes by "
            f"{compact_budget(biggest_delta['change'])} relative to the previous fiscal view.",
            "06_allocation_change_bar.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    scatter_df = department_summary[department_summary[latest_total_col] > 0].copy()
    correlation = scatter_df[latest_revenue_col].corr(scatter_df[latest_capital_col])
    fig, ax = plt.subplots(figsize=(10, 6.2))
    fig.patch.set_facecolor("#fffaf4")
    scatter = ax.scatter(
        scatter_df[latest_revenue_col],
        scatter_df[latest_capital_col],
        s=scatter_df[latest_total_col] / 50,
        c=scatter_df[latest_total_col],
        cmap="YlOrBr",
        alpha=0.78,
        edgecolors="white",
        linewidth=0.7,
    )
    ax.set_title("Revenue vs Capital Allocation by Ministry (Budget 2023-24)", fontsize=17, weight="bold", color="#17324d")
    ax.set_xlabel("Revenue allocation (Rs. crore)")
    ax.set_ylabel("Capital allocation (Rs. crore)")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(tick_formatter))
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(tick_formatter))
    fig.colorbar(scatter, ax=ax, label="Total allocation")
    charts.append(
        chart_summary(
            "Revenue vs Capital Allocation by Ministry (Budget 2023-24)",
            f"The ministry-level revenue and capital allocations show a correlation of {correlation:.2f}, "
            "which indicates that larger ministries generally remain large across both expenditure types.",
            "07_revenue_capital_scatter.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    category_df = (
        df.groupby("category", as_index=False)[latest_total_col]
        .sum()
        .sort_values(latest_total_col, ascending=False)
        .head(10)
    )
    category_leader = category_df.iloc[0]
    fig, ax = plt.subplots(figsize=(11, 6.2))
    fig.patch.set_facecolor("#fffaf4")
    sns.barplot(
        data=category_df,
        x=latest_total_col,
        y="category",
        hue="category",
        palette="flare",
        dodge=False,
        legend=False,
        ax=ax,
    )
    ax.set_title("Top Categories by Budget 2023-24 Allocation", fontsize=17, weight="bold", color="#17324d")
    ax.set_xlabel("Allocation (Rs. crore)")
    ax.set_ylabel("Category")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(tick_formatter))
    charts.append(
        chart_summary(
            "Top Categories by Budget 2023-24 Allocation",
            f"The category with the largest total allocation is {category_leader['category']}, "
            f"at {compact_budget(category_leader[latest_total_col])} in Budget 2023-24.",
            "08_top_categories_bar.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    top_ministry_name = department_summary.iloc[0]["ministry_department"]
    top_ministry_schemes = (
        df[df["ministry_department"].eq(top_ministry_name)][["scheme", latest_total_col]]
        .sort_values(latest_total_col, ascending=False)
        .head(10)
        .sort_values(latest_total_col)
    )
    top_scheme = top_ministry_schemes.iloc[-1]
    fig, ax = plt.subplots(figsize=(11, 6.6))
    fig.patch.set_facecolor("#fffaf4")
    ax.barh(top_ministry_schemes["scheme"], top_ministry_schemes[latest_total_col], color="#2a6f6a")
    ax.set_title(
        f"Top 10 Schemes Inside {top_ministry_name}",
        fontsize=17,
        weight="bold",
        color="#17324d",
    )
    ax.set_xlabel("Allocation (Rs. crore)")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(tick_formatter))
    charts.append(
        chart_summary(
            f"Top 10 Schemes Inside {top_ministry_name}",
            f"Within the highest-funded ministry, the leading scheme is {top_scheme['scheme']}, "
            f"with {compact_budget(top_scheme[latest_total_col])} allocated in Budget 2023-24.",
            "09_top_schemes_in_top_ministry.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    distribution_df = department_summary[[YEAR_CONFIG[key]["total"] for key in YEAR_ORDER]].copy()
    distribution_df.columns = [YEAR_CONFIG[key]["label"] for key in YEAR_ORDER]
    melt_df = distribution_df.melt(var_name="Fiscal View", value_name="Allocation")
    fig, ax = plt.subplots(figsize=(10, 6))
    fig.patch.set_facecolor("#fffaf4")
    sns.boxplot(
        data=melt_df,
        x="Fiscal View",
        y="Allocation",
        hue="Fiscal View",
        palette="crest",
        legend=False,
        ax=ax,
    )
    ax.set_title("Distribution of Ministry Allocations Across Fiscal Views", fontsize=17, weight="bold", color="#17324d")
    ax.set_ylabel("Allocation (Rs. crore)")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(tick_formatter))
    charts.append(
        chart_summary(
            "Distribution of Ministry Allocations Across Fiscal Views",
            "The boxplot highlights a strongly skewed distribution, which means a few ministries receive very large allocations "
            "while most others stay clustered much lower.",
            "10_ministry_distribution_boxplot.png",
        )
    )
    save_figure(fig, charts[-1]["path"])

    return charts


def wrapped_lines(text: str, width: int = 92):
    lines = []
    for paragraph in text.split("\n"):
        stripped = paragraph.strip()
        if not stripped:
            lines.append("")
            continue
        lines.extend(textwrap.wrap(stripped, width=width) or [""])
    return lines


def make_formal_page(page_number: int | None = None, title: str | None = None, subtitle: str | None = None):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0.04, 0.04), 0.92, 0.92, fill=False, linewidth=1.0, edgecolor="#44576b"))
    if title:
        fig.text(0.5, 0.94, title, fontsize=16, fontweight="bold", color="#17324d", ha="center", va="top")
    if subtitle:
        fig.text(0.5, 0.915, subtitle, fontsize=10.5, color="#5a6878", ha="center", va="top")
    return fig


def add_section_block(fig, start_y: float, heading: str, body: str, body_width: int = 95):
    y = start_y
    fig.text(0.08, y, heading, fontsize=12.5, fontweight="bold", color="#17324d", ha="left", va="top")
    y -= 0.028
    for line in wrapped_lines(body, width=body_width):
        fig.text(0.09, y, line, fontsize=10.4, color="#2f3f4f", ha="left", va="top")
        y -= 0.019
    return y


def add_bullet_block(fig, start_y: float, items, width: int = 92):
    y = start_y
    for item in items:
        wrapped = wrapped_lines(item, width=width)
        if not wrapped:
            continue
        fig.text(0.10, y, f"- {wrapped[0]}", fontsize=10.4, color="#2f3f4f", ha="left", va="top")
        y -= 0.019
        for line in wrapped[1:]:
            fig.text(0.125, y, line, fontsize=10.4, color="#2f3f4f", ha="left", va="top")
            y -= 0.019
        y -= 0.004
    return y


def add_rounded_panel(ax, x: float, y: float, width: float, height: float, facecolor: str, edgecolor: str):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.008,rounding_size=0.02",
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=0.9,
        )
    )


def add_catalog_banner(fig, eyebrow: str, intro: str, accent_color: str = "#17324d"):
    ax = fig.axes[0]
    add_rounded_panel(ax, 0.08, 0.79, 0.84, 0.095, accent_color, accent_color)
    add_rounded_panel(ax, 0.10, 0.845, 0.17, 0.028, "#f6ecdf", "#f6ecdf")
    fig.text(0.185, 0.859, eyebrow, fontsize=9.2, fontweight="bold", color="#8a5a2b", ha="center", va="center")

    y = 0.833
    for line in wrapped_lines(intro, width=86)[:2]:
        fig.text(0.11, y, line, fontsize=10.0, color="#f7f0e7", ha="left", va="top")
        y -= 0.018


def add_page_chip(fig, x: float, y: float, label: str, facecolor: str = "#eaf2ef", ink: str = "#2a6f6a"):
    ax = fig.axes[0]
    add_rounded_panel(ax, x, y, 0.075, 0.026, facecolor, "#d9e4df")
    fig.text(x + 0.0375, y + 0.013, label, fontsize=9.2, fontweight="bold", color=ink, ha="center", va="center")


def add_cover_page(pdf: PdfPages, project_stats: dict):
    fig = make_formal_page()
    if LOGO_PATH.exists():
        try:
            logo = mpimg.imread(LOGO_PATH)
            logo_ax = fig.add_axes([0.38, 0.80, 0.24, 0.10])
            logo_ax.imshow(logo)
            logo_ax.axis("off")
        except Exception:
            pass

    fig.text(0.5, 0.73, "DATA ANALYSIS VISUALISATION USING PYTHON", fontsize=18, fontweight="bold", ha="center")
    fig.text(0.5, 0.69, "INDIAN UNION BUDGET DATASET", fontsize=17, fontweight="bold", ha="center")
    fig.text(0.5, 0.63, "A PROJECT REPORT", fontsize=15, fontweight="bold", ha="center")
    fig.text(0.5, 0.57, "Submitted by", fontsize=12.5, ha="center")
    fig.text(
        0.5,
        0.50,
        "\n".join(f"{name} (Regn. No. {roll})" for name, roll in REPORT_TEAM_MEMBERS),
        fontsize=11.5,
        ha="center",
        linespacing=1.55,
    )
    fig.text(0.5, 0.38, "in partial fulfillment for the award of the degree of", fontsize=11.5, ha="center")
    fig.text(0.5, 0.34, "BACHELOR OF TECHNOLOGY", fontsize=14.5, fontweight="bold", ha="center")
    fig.text(0.5, 0.30, "in", fontsize=11.5, ha="center")
    fig.text(0.5, 0.27, "COMPUTER SCIENCE AND ENGINEERING", fontsize=13.5, fontweight="bold", ha="center")
    fig.text(0.5, 0.19, "SCHOOL OF ENGINEERING AND TECHNOLOGY", fontsize=11.8, fontweight="bold", ha="center")
    fig.text(0.5, 0.16, "PARALAKHEMUNDI CAMPUS", fontsize=11.2, ha="center")
    fig.text(0.5, 0.13, "CENTURION UNIVERSITY OF TECHNOLOGY AND MANAGEMENT", fontsize=11.2, ha="center")
    fig.text(0.5, 0.10, "ODISHA", fontsize=11.2, ha="center")
    fig.text(0.5, 0.07, "APRIL 2026", fontsize=11.2, ha="center")
    fig.text(
        0.5,
        0.045,
        f"Dataset rows: {project_stats['rows']} | Ministries: {project_stats['ministries']} | Schemes: {project_stats['schemes']}",
        fontsize=9,
        ha="center",
        color="#5a6878",
    )
    pdf.savefig(fig)
    plt.close(fig)


def add_certificate_page(pdf: PdfPages, page_number: int):
    fig = make_formal_page(page_number, "BONAFIDE CERTIFICATE", "Department of Computer Science and Engineering")
    body = (
        "Certified that this project report titled INDIAN UNION BUDGET DATASET is the bonafide work of "
        "Prince Kumar, Abhinav Kumar, Shivam Kumar, and Kadagala Kiran, who carried out the project work "
        f"under the supervision of Mr. {PROJECT_GUIDE}. This is to further certify, to the best of my knowledge, "
        "that this project has not been carried out earlier in this institute and the university in the same form."
    )
    y = add_section_block(fig, 0.84, "Certificate", body, body_width=92)
    y -= 0.02
    fig.text(0.10, y, "Guide Signature", fontsize=11, fontweight="bold", ha="left")
    fig.text(0.10, y - 0.04, f"Mr. {PROJECT_GUIDE}", fontsize=10.5, ha="left")
    fig.text(0.10, y - 0.065, "Professor of Computer Science and Engineering", fontsize=10.2, ha="left")

    fig.text(0.58, y, "Head of Department Signature", fontsize=11, fontweight="bold", ha="left")
    fig.text(0.58, y - 0.04, "Head of the Department", fontsize=10.5, ha="left")
    fig.text(0.58, y - 0.065, "Computer Science and Engineering", fontsize=10.2, ha="left")
    pdf.savefig(fig)
    plt.close(fig)


def add_declaration_page(pdf: PdfPages, page_number: int):
    fig = make_formal_page(page_number, "DECLARATION")
    declaration = (
        "We hereby declare that the project entitled INDIAN UNION BUDGET DATASET submitted for Project 1 in "
        "Data Analysis and Visualization using Python is our original work. The project has not formed the basis "
        "for the award of any Degree, Diploma, or similar title in any other University or Institute."
    )
    y = add_section_block(fig, 0.84, "Student Declaration", declaration, body_width=92)
    y -= 0.02
    fig.text(
        0.10,
        y,
        "\n".join(f"Name: {name}    Registration No: {roll}" for name, roll in REPORT_TEAM_MEMBERS),
        fontsize=10.5,
        ha="left",
        linespacing=1.6,
    )
    fig.text(0.10, 0.20, "Place: Paralakhemundi", fontsize=10.5, ha="left")
    fig.text(0.10, 0.16, "Date:", fontsize=10.5, ha="left")
    fig.text(0.62, 0.16, "Signature of the Students", fontsize=10.5, ha="left")
    pdf.savefig(fig)
    plt.close(fig)


def add_acknowledgement_page(pdf: PdfPages, page_number: int):
    fig = make_formal_page(page_number, "ACKNOWLEDGEMENT")
    acknowledgement = (
        f"We express our sincere gratitude to Mr. {PROJECT_GUIDE}, Department of Computer Science and Engineering, "
        "for his guidance, encouragement, and valuable suggestions throughout this project. We also thank the Head "
        "of the Department and the faculty members of the School of Engineering and Technology, Paralakhemundi Campus, "
        "for their support during the development of this analysis and dashboard. Finally, we thank our classmates and "
        "institution for providing the learning environment and resources needed to complete this work successfully."
    )
    add_section_block(fig, 0.84, "Acknowledgement", acknowledgement, body_width=92)
    fig.text(0.10, 0.18, "Place: Paralakhemundi", fontsize=10.5, ha="left")
    fig.text(0.10, 0.14, "Date:", fontsize=10.5, ha="left")
    fig.text(0.62, 0.14, "Signature of the Students", fontsize=10.5, ha="left")
    pdf.savefig(fig)
    plt.close(fig)


def main_section_page(pdf_page_number: int):
    return pdf_page_number - 7


def main_section_range(start_pdf_page: int, end_pdf_page: int):
    start_page = main_section_page(start_pdf_page)
    end_page = main_section_page(end_pdf_page)
    if start_page == end_page:
        return str(start_page)
    return f"{start_page}-{end_page}"


def add_toc_page(pdf: PdfPages, page_number: int, page_map: dict):
    fig = make_formal_page(page_number, "TABLE OF CONTENTS")
    fig.text(0.12, 0.85, "CHAPTER", fontsize=12.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.12, 0.827, "NO.", fontsize=12.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.32, 0.838, "TITLE", fontsize=12.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.86, 0.838, "PAGE", fontsize=12.5, fontweight="bold", color="#111111", ha="center", va="center")
    fig.add_artist(plt.Line2D([0.10, 0.90], [0.805, 0.805], color="#444444", linewidth=0.9))

    entries = [
        {"chapter": "", "title": "CERTIFICATE", "page": "i", "kind": "front"},
        {"chapter": "", "title": "DECLARATION", "page": "ii", "kind": "front"},
        {"chapter": "", "title": "ACKNOWLEDGEMENT", "page": "iii", "kind": "front"},
        {"chapter": "", "title": "LIST OF FIGURES", "page": "iv", "kind": "front"},
        {"chapter": "", "title": "ABSTRACT", "page": "vi", "kind": "front"},
        {"chapter": "1.", "title": "CHAPTER 1  INTRODUCTION", "page": "1", "kind": "chapter"},
        {"chapter": "", "title": "1.1 Introduction", "page": "1", "kind": "sub"},
        {"chapter": "", "title": "1.2 Objective", "page": "1", "kind": "sub"},
        {"chapter": "", "title": "1.3 Motivation", "page": "1", "kind": "sub"},
        {"chapter": "2.", "title": "CHAPTER 2  FORMULATION OF PROJECT", "page": "2", "kind": "chapter"},
        {"chapter": "", "title": "2.1 Problem Formulation", "page": "2", "kind": "sub"},
        {"chapter": "", "title": "2.2 Analytical Approach", "page": "2", "kind": "sub"},
        {"chapter": "3.", "title": "CHAPTER 3  METHODOLOGY", "page": "3", "kind": "chapter"},
        {"chapter": "", "title": "3.1 Dataset Description", "page": "3", "kind": "sub"},
        {"chapter": "", "title": "3.2 Python Libraries Used", "page": "3", "kind": "sub"},
        {"chapter": "", "title": "3.3 Programming Breakdown", "page": "3", "kind": "sub"},
        {
            "chapter": "4.",
            "title": "CHAPTER 4  RESULT AND DISCUSSION",
            "page": main_section_range(page_map["chart_section_start"], page_map["result_summary_page"]),
            "kind": "chapter",
        },
        {
            "chapter": "",
            "title": "4.1 Dashboard Summary",
            "page": str(main_section_page(page_map["result_summary_page"])),
            "kind": "sub",
        },
        {
            "chapter": "",
            "title": "4.2 Discussion",
            "page": str(main_section_page(page_map["result_summary_page"])),
            "kind": "sub",
        },
        {
            "chapter": "5.",
            "title": "CHAPTER 5  CONCLUSION AND FUTURE SCOPE",
            "page": str(main_section_page(page_map["conclusion_page"])),
            "kind": "chapter",
        },
        {"chapter": "", "title": "5.1 Conclusion", "page": str(main_section_page(page_map["conclusion_page"])), "kind": "sub"},
        {"chapter": "", "title": "5.2 Future Scope", "page": str(main_section_page(page_map["conclusion_page"])), "kind": "sub"},
        {"chapter": "", "title": "ASSESSMENT", "page": str(main_section_page(page_map["assessment_page"])), "kind": "other"},
        {
            "chapter": "",
            "title": "APPENDIX A  FULL PROJECT CODE",
            "page": main_section_range(page_map["appendix_intro_page"], page_map["appendix_code_end_page"]),
            "kind": "other",
        },
    ]
    if page_map["appendix_output_start_page"] is not None:
        entries.append(
            {
                "chapter": "",
                "title": "APPENDIX B  INTERFACE SNAPSHOTS",
                "page": main_section_range(page_map["appendix_output_start_page"], page_map["appendix_output_end_page"]),
                "kind": "other",
            }
        )
    entries.extend(
        [
            {
                "chapter": "",
                "title": "COURSE OUTCOME (COs) ATTAINMENT",
                "page": str(main_section_page(page_map["course_outcome_page"])),
                "kind": "other",
            },
            {
                "chapter": "",
                "title": "FACULTY REMARKS",
                "page": str(main_section_page(page_map["faculty_page"])),
                "kind": "other",
            },
        ]
    )

    y = 0.775
    for entry in entries:
        kind = entry["kind"]
        if kind == "chapter":
            fig.text(0.11, y, entry["chapter"], fontsize=10.8, fontweight="bold", fontstyle="italic", color="#111111", ha="left", va="center")
            fig.text(0.15, y, entry["title"], fontsize=10.8, fontweight="bold", fontstyle="italic", color="#111111", ha="left", va="center")
            fig.text(0.86, y, entry["page"], fontsize=10.8, fontweight="bold", color="#111111", ha="center", va="center")
            y -= 0.029
        elif kind == "front":
            fig.text(0.33, y, entry["title"], fontsize=10.2, fontweight="bold", color="#111111", ha="left", va="center")
            fig.text(0.86, y, entry["page"], fontsize=10.2, color="#111111", ha="center", va="center")
            y -= 0.029
        else:
            fig.text(0.18, y, entry["title"], fontsize=9.7, color="#111111", ha="left", va="center")
            fig.text(0.86, y, entry["page"], fontsize=9.7, color="#111111", ha="center", va="center")
            y -= 0.024
    pdf.savefig(fig)
    plt.close(fig)


def add_list_of_figures_page(pdf: PdfPages, page_number: int, chart_descriptions):
    fig = make_formal_page(page_number, "LIST OF FIGURES")
    fig.text(0.12, 0.85, "FIGURE", fontsize=12.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.12, 0.827, "NO.", fontsize=12.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.28, 0.838, "TITLE", fontsize=12.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.86, 0.838, "PAGE", fontsize=12.5, fontweight="bold", color="#111111", ha="center", va="center")
    fig.add_artist(plt.Line2D([0.10, 0.90], [0.805, 0.805], color="#444444", linewidth=0.9))

    y = 0.775
    for index, chart in enumerate(chart_descriptions, start=1):
        fig.text(0.12, y, f"{index}.", fontsize=10.2, color="#111111", ha="left", va="center")
        title_lines = wrapped_lines(chart["title"], width=54)[:2]
        title_y = y
        for line in title_lines:
            fig.text(0.19, title_y, line, fontsize=10.0, color="#111111", ha="left", va="center")
            title_y -= 0.018
        fig.text(
            0.86,
            y,
            str(main_section_page(11 + ((index - 1) // 2))),
            fontsize=10.0,
            color="#111111",
            ha="center",
            va="center",
        )
        y -= 0.046 if len(title_lines) == 1 else 0.060
    pdf.savefig(fig)
    plt.close(fig)


def add_abstract_page(pdf: PdfPages, page_number: int, project_stats: dict):
    fig = make_formal_page(page_number, "ABSTRACT")
    abstract = (
        "This project presents a detailed analysis of the Indian Union Budget dataset using Python. The dataset covers "
        "Actual 2021-22, Budget 2022-23, Revised 2022-23, and Budget 2023-24 allocations, and contains ministry, "
        f"scheme, revenue, capital, and total allocation information across {project_stats['rows']} records. "
        "Using pandas, Matplotlib, Seaborn, Plotly, and Dash, the project cleans the dataset, builds grouped summaries, "
        "and creates interactive and static visualizations that highlight budget trends, leading ministries, category-level "
        "patterns, and allocation distributions. The report includes 10 selected graphs, methodology notes, discussion, "
        "future scope, and the complete project code as an appendix for academic review."
    )
    add_section_block(fig, 0.84, "Project Abstract", abstract, body_width=92)
    pdf.savefig(fig)
    plt.close(fig)


def add_chapter_page(pdf: PdfPages, page_number: int, chapter_title: str, sections):
    fig = make_formal_page(pdf_page_number := page_number, chapter_title)
    y = 0.86
    for heading, body in sections:
        y = add_section_block(fig, y, heading, body, body_width=92)
        y -= 0.022
    pdf.savefig(fig)
    plt.close(fig)


def add_result_chart_pair_page(pdf: PdfPages, page_number: int, chart_items):
    fig = make_formal_page(page_number, "CHAPTER 4: RESULT AND DISCUSSION")

    slots = [
        {"title_y": 0.90, "image_box": [0.10, 0.58, 0.80, 0.22], "obs_y": 0.54},
        {"title_y": 0.46, "image_box": [0.10, 0.14, 0.80, 0.22], "obs_y": 0.10},
    ]

    for slot, (_chart_index, chart) in zip(slots, chart_items):
        fig.text(
            0.10,
            slot["title_y"],
            chart["title"],
            fontsize=11.2,
            fontweight="bold",
            color="#17324d",
            ha="left",
            va="top",
        )
        chart_ax = fig.add_axes(slot["image_box"])
        chart_ax.imshow(mpimg.imread(chart["path"]))
        chart_ax.axis("off")
        summary_lines = wrapped_lines(chart["insight"], width=90)[:3]
        y = slot["obs_y"]
        for line in summary_lines:
            fig.text(0.11, y, line, fontsize=9.4, color="#2f3f4f", ha="left", va="top")
            y -= 0.017

    pdf.savefig(fig)
    plt.close(fig)


def add_assessment_page(pdf: PdfPages, page_number: int):
    fig = make_formal_page(page_number, "ASSESSMENT")
    fig.text(0.10, 0.88, "Internal:", fontsize=10.5, ha="left")
    fig.text(0.10, 0.85, "Date:", fontsize=10.5, ha="left")
    fig.text(0.62, 0.85, "Signature of the Faculty", fontsize=10.5, ha="left")

    columns = ["SL NO", "RUBRICS", "FULL MARK", "MARKS OBTAINED", "REMARKS"]
    rows = [
        ["1", "Understanding the relevance, scope and dimension of the project", "10", "", ""],
        ["2", "Methodology", "10", "", ""],
        ["3", "Quality of Analysis and Results", "10", "", ""],
        ["4", "Interpretations and Conclusions", "10", "", ""],
        ["5", "Report", "10", "", ""],
        ["", "Total", "50", "", ""],
    ]
    x_positions = [0.08, 0.16, 0.56, 0.68, 0.82]
    y_top = 0.78
    row_height = 0.085
    for x in [0.06, 0.14, 0.54, 0.66, 0.80, 0.94]:
        fig.add_artist(plt.Line2D([x, x], [0.26, y_top], color="#44576b", linewidth=0.8))
    for row_index in range(len(rows) + 2):
        y = y_top - (row_index * row_height)
        fig.add_artist(plt.Line2D([0.06, 0.94], [y, y], color="#44576b", linewidth=0.8))

    for x, heading in zip(x_positions, columns):
        fig.text(x, y_top - 0.03, heading, fontsize=9.5, fontweight="bold", ha="left")
    for row_index, row in enumerate(rows, start=1):
        y = y_top - (row_index * row_height) - 0.03
        for x, value in zip(x_positions, row):
            fig.text(x, y, value, fontsize=9.3, ha="left")
    pdf.savefig(fig)
    plt.close(fig)


def add_course_outcome_page(pdf: PdfPages, page_number: int):
    fig = make_formal_page(page_number, "COURSE OUTCOME (COs) ATTAINMENT")
    body = (
        "Expected Course Outcomes (COs):\n"
        "1. Understand data analysis workflow using Python.\n"
        "2. Apply data cleaning and aggregation on real datasets.\n"
        "3. Create statistical and visual summaries for decision making.\n"
        "4. Build dashboards and communicate insights clearly."
    )
    y = add_section_block(fig, 0.86, "Expected Course Outcomes", body, body_width=90)
    y -= 0.03
    y = add_section_block(
        fig,
        y,
        "Course Outcome Attained",
        "This project demonstrates practical application of Python-based data cleaning, visualization, dashboard design, "
        "and structured reporting using a real budget dataset.",
        body_width=90,
    )
    y -= 0.03
    fig.text(0.10, y, "Learning Gap (if any):", fontsize=10.5, fontweight="bold", ha="left")
    for offset in [0.03, 0.06, 0.09]:
        fig.add_artist(plt.Line2D([0.10, 0.90], [y - offset, y - offset], color="#6d7b8b", linewidth=0.8))
    fig.text(0.10, 0.20, "Books / Manuals Referred:", fontsize=10.5, fontweight="bold", ha="left")
    for offset in [0.03, 0.06, 0.09]:
        fig.add_artist(plt.Line2D([0.10, 0.90], [0.20 - offset, 0.20 - offset], color="#6d7b8b", linewidth=0.8))
    fig.text(0.10, 0.08, "Date:", fontsize=10.5, ha="left")
    fig.text(0.64, 0.08, "Signature of the Student", fontsize=10.5, ha="left")
    pdf.savefig(fig)
    plt.close(fig)


def add_faculty_remarks_page(pdf: PdfPages, page_number: int):
    fig = make_formal_page(page_number, "FACULTY REMARKS")
    fig.text(0.10, 0.84, "(By the Course Faculty)", fontsize=11, fontweight="bold", ha="left")
    for offset in [0.10, 0.17, 0.24, 0.31, 0.38]:
        fig.add_artist(plt.Line2D([0.10, 0.90], [0.84 - offset, 0.84 - offset], color="#6d7b8b", linewidth=0.8))
    fig.text(0.10, 0.12, "Date:", fontsize=10.5, ha="left")
    fig.text(0.64, 0.12, "Signature of the Faculty", fontsize=10.5, ha="left")
    pdf.savefig(fig)
    plt.close(fig)


def add_appendix_intro_page(pdf: PdfPages, page_number: int, inventory):
    fig = make_formal_page(page_number, "APPENDIX A: FULL PROJECT CODE")
    intro = (
        "The following appendix pages contain a printable code export from the notebook version of this project. "
        "Only app.ipynb is included in the appendix. Blank lines and repetitive layout/visualization sections are condensed in the PDF copy "
        "so the printed code stays readable, while the full notebook implementation remains unchanged in the project files."
    )
    y = add_section_block(fig, 0.84, "Appendix Note", intro, body_width=92)
    y -= 0.02
    fig.text(0.08, y, "Included Files", fontsize=12, fontweight="bold", ha="left")
    y -= 0.03
    file_items = [f"{item['relative_path']} - {item['line_count']} lines" for item in inventory]
    add_bullet_block(fig, y, file_items, width=88)
    pdf.savefig(fig)
    plt.close(fig)


def build_code_page_lines():
    prepared = []
    for path in CODE_APPENDIX_FILES:
        prepared.append("=" * 108)
        prepared.append(f"FILE: {path.relative_to(BASE_DIR)}")
        prepared.append("=" * 108)
        if path.suffix == ".ipynb":
            content = export_notebook_cells_for_pdf(path)
        else:
            content = path.read_text(encoding="utf-8", errors="ignore")
        for raw_line in content.splitlines():
            source_line = raw_line.expandtabs(4)
            if not source_line:
                prepared.append("")
                continue
            wrapped = textwrap.wrap(
                source_line,
                width=44,
                break_long_words=False,
                break_on_hyphens=False,
                drop_whitespace=False,
            ) or [""]
            prepared.extend(wrapped)
        prepared.append("")
    return prepared


def add_code_listing_pages(pdf: PdfPages, starting_page_number: int):
    code_lines = build_code_page_lines()
    lines_per_page = math.ceil(len(code_lines) / CODE_APPENDIX_TARGET_PAGES)
    lines_per_column = math.ceil(lines_per_page / 2)
    page_number = starting_page_number
    for page_index in range(CODE_APPENDIX_TARGET_PAGES):
        start = page_index * lines_per_page
        page_lines = code_lines[start : start + lines_per_page]
        fig = make_formal_page(page_number)
        left_lines = page_lines[:lines_per_column]
        right_lines = page_lines[lines_per_column:]
        line_step = 0.86 / max(lines_per_column, 1)

        y_left = 0.93
        for line in left_lines:
            fig.text(0.055, y_left, line, fontsize=10, family="monospace", color="#222a34", ha="left", va="top")
            y_left -= line_step

        y_right = 0.93
        for line in right_lines:
            fig.text(0.515, y_right, line, fontsize=10, family="monospace", color="#222a34", ha="left", va="top")
            y_right -= line_step

        fig.add_artist(plt.Line2D([0.49, 0.49], [0.05, 0.95], color="#c9d2da", linewidth=0.7))
        pdf.savefig(fig)
        plt.close(fig)
        page_number += 1


def add_fitted_image(fig, image, box):
    fig_width, fig_height = fig.get_size_inches()
    box_x, box_y, box_w, box_h = box
    image_height, image_width = image.shape[:2]
    image_ratio = image_width / image_height
    box_ratio = (box_w * fig_width) / (box_h * fig_height)

    draw_x, draw_y, draw_w, draw_h = box_x, box_y, box_w, box_h
    if image_ratio > box_ratio:
        draw_h = (box_w * fig_width) / (image_ratio * fig_height)
        draw_y = box_y + (box_h - draw_h) / 2
    else:
        draw_w = (box_h * fig_height * image_ratio) / fig_width
        draw_x = box_x + (box_w - draw_w) / 2

    image_ax = fig.add_axes([draw_x, draw_y, draw_w, draw_h])
    image_ax.imshow(image)
    image_ax.axis("off")


def add_output_snapshot_pair_page(pdf: PdfPages, page_number: int, snapshot_items):
    fig = make_formal_page(page_number, "APPENDIX B: INTERFACE SNAPSHOTS")
    slots = [
        {"title_y": 0.91, "caption_y": 0.885, "image_box": [0.08, 0.53, 0.84, 0.31]},
        {"title_y": 0.47, "caption_y": 0.445, "image_box": [0.08, 0.09, 0.84, 0.31]},
    ]

    for slot, (snapshot_index, snapshot) in zip(slots, snapshot_items):
        fig.text(
            0.08,
            slot["title_y"],
            snapshot["title"],
            fontsize=11.4,
            fontweight="bold",
            color="#17324d",
            ha="left",
            va="top",
        )
        caption_lines = wrapped_lines(snapshot["caption"], width=90)[:2]
        caption_y = slot["caption_y"]
        for line in caption_lines:
            fig.text(0.08, caption_y, line, fontsize=9.5, color="#2f3f4f", ha="left", va="top")
            caption_y -= 0.016

        add_fitted_image(fig, mpimg.imread(snapshot["path"]), slot["image_box"])

    pdf.savefig(fig)
    plt.close(fig)


def build_pdf_report(project_stats: dict, chart_descriptions, inventory, output_snapshots):
    chapter_one_sections = [
        (
            "1.1 Introduction",
            "The Indian Union Budget is a major financial statement that reflects government priorities across ministries, "
            "departments, and schemes. Analyzing this dataset helps us understand allocation trends, expenditure structure, "
            "and shifts in fiscal emphasis across multiple budget views.",
        ),
        (
            "1.2 Objective",
            "To analyze Indian Union Budget data using Python and visualize key trends such as total allocation changes, "
            "revenue versus capital composition, top ministries, top categories, scheme-level rankings, and distribution patterns.",
        ),
        (
            "1.3 Motivation",
            "This project combines data cleaning, statistical summary, dashboard design, and academic reporting in one workflow. "
            "It demonstrates how raw CSV data can be converted into insights that are both technically meaningful and easy to present.",
        ),
    ]

    chapter_two_sections = [
        (
            "2.1 Problem Formulation",
            "To structure the analysis, we define the following questions: Which ministries receive the highest allocation? "
            "How does the total envelope change across Actual, Budget, and Revised views? What proportion belongs to revenue "
            "and capital expenditure? Which categories and schemes dominate the latest budget? How skewed is the ministry-level allocation distribution?",
        ),
        (
            "2.2 Analytical Approach",
            "The project loads the CSV dataset, cleans the column labels, converts numeric fields, groups records by ministry, "
            "prepares year-wise summaries, and builds chart-ready tables for both the notebook and the dashboard.",
        ),
    ]

    chapter_three_sections = [
        (
            "3.1 Dataset Description",
            f"Source file: data/indian_union_budget_fy_21_22_to_23_24.csv. The dataset contains {project_stats['rows']} rows, "
            f"{project_stats['columns']} columns, {project_stats['ministries']} ministries/departments, and "
            f"{project_stats['schemes']} unique schemes.",
        ),
        (
            "3.2 Python Libraries Used",
            "pandas for transformation, Matplotlib and Seaborn for plotting, Plotly and Dash for interactive visualization, "
            "and Jupyter Notebook support for notebook-based execution.",
        ),
        (
            "3.3 Programming Breakdown",
            "The main file app.py defines dataset loading, grouped summaries, KPI generation, chart functions, and the final "
            "Dash application layout. Supporting files include assets/styles.css, notebook versions, README instructions, and requirements.",
        ),
    ]

    result_summary_sections = [
        (
            "4.1 Dashboard Summary",
            "The generated graphs show that budget totals vary across fiscal views, revenue expenditure dominates the allocation mix, "
            "a small number of ministries hold very large shares, and scheme-level rankings inside the top ministry reveal concentrated funding patterns.",
        ),
        (
            "4.2 Discussion",
            "The budget distribution is strongly skewed, which means headline totals can be influenced heavily by a limited number of ministries. "
            "Cross-year comparisons and revenue-capital splits together provide a clearer picture than any single chart in isolation.",
        ),
    ]

    conclusion_sections = [
        (
            "5.1 Conclusion",
            "This project demonstrates how Python can be used to analyze and visualize the Indian Union Budget dataset through both notebook and dashboard workflows. "
            "The selected 10 graphs reveal fiscal trends, distribution patterns, and high-value ministries and schemes in a teacher-friendly format.",
        ),
        (
            "5.2 Future Scope",
            "Future improvements can include predictive models for budget movement, richer ministry drilldowns, automated PDF exports from the dashboard, "
            "and deployment of the Dash application to a cloud environment for wider access.",
        ),
    ]

    page_map = build_report_page_map(len(chart_descriptions), len(output_snapshots))

    with PdfPages(PDF_PATH) as pdf:
        add_cover_page(pdf, project_stats)
        add_certificate_page(pdf, 2)
        add_declaration_page(pdf, 3)
        add_acknowledgement_page(pdf, 4)
        add_toc_page(pdf, 5, page_map)
        add_list_of_figures_page(pdf, 6, chart_descriptions)
        add_abstract_page(pdf, 7, project_stats)
        add_chapter_page(pdf, 8, "CHAPTER 1: INTRODUCTION", chapter_one_sections)
        add_chapter_page(pdf, 9, "CHAPTER 2: FORMULATION OF PROJECT", chapter_two_sections)
        add_chapter_page(pdf, 10, "CHAPTER 3: METHODOLOGY", chapter_three_sections)
        for page_offset, start_index in enumerate(range(0, len(chart_descriptions), 2)):
            chart_items = list(enumerate(chart_descriptions[start_index : start_index + 2], start=start_index + 1))
            add_result_chart_pair_page(pdf, page_map["chart_section_start"] + page_offset, chart_items)
        add_chapter_page(
            pdf,
            page_map["result_summary_page"],
            "CHAPTER 4: RESULT AND DISCUSSION",
            result_summary_sections,
        )
        add_chapter_page(pdf, page_map["conclusion_page"], "CHAPTER 5: CONCLUSION AND FUTURE SCOPE", conclusion_sections)
        add_assessment_page(pdf, page_map["assessment_page"])
        add_appendix_intro_page(pdf, page_map["appendix_intro_page"], inventory)
        add_code_listing_pages(pdf, page_map["appendix_code_start_page"])
        if page_map["appendix_output_start_page"] is not None:
            for page_offset, start_index in enumerate(range(0, len(output_snapshots), 2)):
                snapshot_items = list(enumerate(output_snapshots[start_index : start_index + 2], start=start_index + 1))
                add_output_snapshot_pair_page(
                    pdf,
                    page_map["appendix_output_start_page"] + page_offset,
                    snapshot_items,
                )
        add_course_outcome_page(pdf, page_map["course_outcome_page"])
        add_faculty_remarks_page(pdf, page_map["faculty_page"])


def build_html_report(project_stats: dict, chart_descriptions, inventory, output_snapshots):
    logo_reference = ""
    if LOGO_PATH.exists():
        copied_logo = OUTPUT_DIR / LOGO_PATH.name
        shutil.copy2(LOGO_PATH, copied_logo)
        logo_reference = f'<img src="{copied_logo.name}" alt="CUTM logo" class="logo" />'

    totals_html = "".join(
        f"<div class='metric'><span>{row['year_label']}</span><strong>{compact_budget(row['total'])}</strong></div>"
        for row in project_stats["year_summary"].to_dict("records")
    )

    chart_html = "".join(
        f"""
        <section class="card chart-card">
            <div class="chart-copy">
                <p class="eyebrow">Graph {index}</p>
                <h3>{html.escape(chart['title'])}</h3>
                <p>{html.escape(chart['insight'])}</p>
                <p class="file-ref">Saved file: charts/{html.escape(chart['file_name'])}</p>
            </div>
            <img src="charts/{html.escape(chart['file_name'])}" alt="{html.escape(chart['title'])}" />
        </section>
        """
        for index, chart in enumerate(chart_descriptions, start=1)
    )

    inventory_rows = "".join(
        f"<tr><td>{html.escape(item['relative_path'])}</td><td>{item['line_count']}</td></tr>"
        for item in inventory
    )

    snapshot_sequence_items = "".join(
        f"<li><strong>Screen {index}:</strong> {html.escape(snapshot['title'])} - {html.escape(snapshot['caption'])}</li>"
        for index, snapshot in enumerate(output_snapshots, start=1)
    )

    snapshot_cards_html = "".join(
        f"""
        <section class="card snapshot-card">
            <div class="snapshot-copy">
                <p class="eyebrow">Screen {index}</p>
                <h3>{html.escape(snapshot['title'])}</h3>
                <p>{html.escape(snapshot['caption'])}</p>
                <p class="file-ref">Saved file: output_snapshots/{html.escape(snapshot['file_name'])}</p>
            </div>
            <img src="output_snapshots/{html.escape(snapshot['file_name'])}" alt="{html.escape(snapshot['title'])}" />
        </section>
        """
        for index, snapshot in enumerate(output_snapshots, start=1)
    )

    code_sections = []
    for path in CODE_APPENDIX_FILES:
        if path.suffix == ".ipynb":
            content = export_notebook_cells(path)
        else:
            content = path.read_text(encoding="utf-8", errors="ignore")
        code_sections.append(
            f"""
            <details class="code-block">
                <summary>{html.escape(str(path.relative_to(BASE_DIR)))}</summary>
                <pre>{html.escape(content)}</pre>
            </details>
            """
        )

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Indian Union Budget Analysis Project Report</title>
    <style>
        :root {{
            --bg: #f6ecdf;
            --panel: #fffaf4;
            --ink: #17324d;
            --muted: #5e6875;
            --line: #e7d8c6;
            --brand: #c77830;
            --teal: #2a6f6a;
            --gold: #d9a441;
            --shadow: 0 20px 48px rgba(29, 24, 17, 0.09);
        }}
        * {{
            box-sizing: border-box;
        }}
        body {{
            margin: 0;
            font-family: "Segoe UI", sans-serif;
            background:
                radial-gradient(circle at top left, rgba(217, 164, 65, 0.16), transparent 22%),
                radial-gradient(circle at bottom right, rgba(42, 111, 106, 0.12), transparent 28%),
                var(--bg);
            color: var(--ink);
        }}
        .page {{
            width: min(1180px, calc(100% - 40px));
            margin: 0 auto;
            padding: 32px 0 56px;
        }}
        .hero {{
            background: linear-gradient(135deg, #12253b, #224969 55%, #2a6f6a);
            color: #f7f0e7;
            border-radius: 28px;
            padding: 32px;
            box-shadow: var(--shadow);
        }}
        .hero h1 {{
            margin: 10px 0 12px;
            font-size: clamp(2rem, 4vw, 3.4rem);
        }}
        .eyebrow {{
            display: inline-block;
            padding: 6px 12px;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.12);
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }}
        .hero-grid {{
            display: grid;
            gap: 18px;
            grid-template-columns: 1.2fr 0.8fr;
            margin-top: 22px;
        }}
        .hero-grid ul {{
            margin: 0;
            padding-left: 18px;
            line-height: 1.7;
        }}
        .logo {{
            width: 130px;
            max-width: 100%;
            border-radius: 14px;
            background: white;
            padding: 8px;
        }}
        .metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 14px;
            margin: 24px 0;
        }}
        .metric, .card {{
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 22px;
            box-shadow: var(--shadow);
        }}
        .metric {{
            padding: 18px 20px;
        }}
        .metric span {{
            display: block;
            color: var(--muted);
            font-size: 13px;
            margin-bottom: 8px;
        }}
        .metric strong {{
            font-size: 1.35rem;
        }}
        .section-title {{
            margin: 36px 0 18px;
            font-size: 1.7rem;
        }}
        .two-col {{
            display: grid;
            gap: 18px;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
        }}
        .card {{
            padding: 24px;
        }}
        .card h3 {{
            margin: 0 0 10px;
        }}
        .card p, .card li {{
            line-height: 1.7;
            color: #2f3f4f;
        }}
        .chart-card {{
            display: grid;
            gap: 18px;
            grid-template-columns: 0.95fr 1.05fr;
            align-items: center;
            margin-bottom: 18px;
        }}
        .snapshot-sequence {{
            margin: 0;
            padding-left: 22px;
        }}
        .snapshot-sequence li {{
            margin-bottom: 12px;
            line-height: 1.7;
        }}
        .snapshot-grid {{
            display: grid;
            gap: 18px;
        }}
        .snapshot-card {{
            display: grid;
            gap: 18px;
            grid-template-columns: 0.92fr 1.08fr;
            align-items: center;
            margin-bottom: 0;
        }}
        .snapshot-card img {{
            width: 100%;
            border-radius: 18px;
            border: 1px solid var(--line);
            background: white;
        }}
        .chart-card img {{
            width: 100%;
            border-radius: 18px;
            border: 1px solid var(--line);
            background: white;
        }}
        .file-ref {{
            color: var(--brand);
            font-weight: 700;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        th, td {{
            padding: 12px 14px;
            border-bottom: 1px solid var(--line);
            text-align: left;
        }}
        th {{
            color: var(--muted);
            font-size: 13px;
        }}
        .code-block {{
            margin-bottom: 12px;
            border: 1px solid var(--line);
            border-radius: 18px;
            background: white;
            overflow: hidden;
        }}
        .code-block summary {{
            cursor: pointer;
            padding: 16px 18px;
            font-weight: 700;
            background: #f8efe4;
        }}
        .code-block pre {{
            margin: 0;
            padding: 18px;
            overflow: auto;
            font-size: 12px;
            line-height: 1.5;
            background: #fffdf9;
        }}
        @media (max-width: 860px) {{
            .hero-grid,
            .chart-card,
            .snapshot-card {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>
<body>
    <div class="page">
        <section class="hero">
            <p class="eyebrow">Auto-generated project package</p>
            <h1>Indian Union Budget Analysis</h1>
            <p>This report package was created from the current project files to provide a submission-ready overview with 10 graphs, implementation notes, dataset details, and the full project code appendix.</p>
            <div class="hero-grid">
                <div>
                    <ul>
                        <li>Team: {"; ".join(f"{name} ({roll})" for name, roll in REPORT_TEAM_MEMBERS)}</li>
                        <li>Guide: {html.escape(PROJECT_GUIDE)}</li>
                        <li>Dataset rows: {project_stats['rows']}</li>
                        <li>Ministries/Departments: {project_stats['ministries']}</li>
                        <li>Schemes: {project_stats['schemes']}</li>
                        <li>Code appendix file: {html.escape(CODE_PATH.name)}</li>
                    </ul>
                </div>
                <div>{logo_reference}</div>
            </div>
        </section>

        <div class="metrics">{totals_html}</div>

        <h2 class="section-title">Project Summary</h2>
        <div class="two-col">
            <section class="card">
                <h3>What the project does</h3>
                <p>The project analyzes Indian Union Budget allocation data across four fiscal views and presents the results in both notebook and dashboard formats. The current implementation includes data cleaning, grouped ministry summaries, KPI cards, interactive tables, and multiple visualization families.</p>
            </section>
            <section class="card">
                <h3>Main technologies</h3>
                <p>Python, pandas, Matplotlib, Seaborn, Plotly, Dash, Jupyter Notebook, and a styled asset layer in CSS. The dashboard code currently defines a broad set of visualizations while this report curates 10 of them into a compact document.</p>
            </section>
            <section class="card">
                <h3>Dataset and scope</h3>
                <p>The dataset tracks revenue, capital, and total allocations for Actual 2021-22, Budget 2022-23, Revised 2022-23, and Budget 2023-24. The analysis can be viewed at all-ministry level or drilled down into specific ministries and schemes.</p>
            </section>
            <section class="card">
                <h3>Run instructions</h3>
                <p>Install dependencies with <code>python3 -m pip install -r requirements.txt</code>. Run the dashboard using <code>python3 app.py</code> or open the notebook files in Jupyter / Anaconda Navigator for notebook-based exploration.</p>
            </section>
        </div>

        <h2 class="section-title">Interface Output Sequence</h2>
        <section class="card">
            <p>The interface screens below are arranged in the same order as the user-facing flow defined in the application: welcome page, secure sign-in, dashboard spotlight, and the final ranked data table.</p>
            <ol class="snapshot-sequence">{snapshot_sequence_items}</ol>
        </section>
        <div class="snapshot-grid">{snapshot_cards_html}</div>

        <h2 class="section-title">10 Graphs</h2>
        {chart_html}

        <h2 class="section-title">Project File Inventory</h2>
        <section class="card">
            <table>
                <thead>
                    <tr><th>File</th><th>Approx. lines exported</th></tr>
                </thead>
                <tbody>{inventory_rows}</tbody>
            </table>
        </section>

        <h2 class="section-title">Full Project Code</h2>
        <section class="card">
            <p>The following sections include the current project source content used to generate this report. A plain text bundle is also saved separately as <code>{html.escape(CODE_PATH.name)}</code>.</p>
        </section>
        {''.join(code_sections)}
    </div>
</body>
</html>
"""
    HTML_PATH.write_text(html_content, encoding="utf-8")


def copy_static_assets():
    OUTPUT_DIR.mkdir(exist_ok=True)
    CHART_DIR.mkdir(exist_ok=True)
    OUTPUT_SNAPSHOT_DIR.mkdir(exist_ok=True)


def main():
    copy_static_assets()
    df = load_budget_data(DATA_PATH)
    department_summary = build_department_summary(df)
    year_summary = build_year_summary(df)
    write_code_bundle()
    output_snapshots = prepare_output_snapshots()

    chart_descriptions = generate_charts(df, department_summary, year_summary)
    inventory = build_file_inventory()
    appendix_inventory = build_file_inventory(CODE_APPENDIX_FILES)

    project_stats = {
        "rows": len(df),
        "columns": len(df.columns),
        "ministries": df["ministry_department"].nunique(),
        "schemes": df["scheme"].nunique(),
        "year_summary": year_summary,
    }

    build_pdf_report(project_stats, chart_descriptions, appendix_inventory, output_snapshots)
    build_html_report(project_stats, chart_descriptions, inventory, output_snapshots)

    print(f"Created PDF report: {PDF_PATH}")
    print(f"Created HTML report: {HTML_PATH}")
    print(f"Created code appendix: {CODE_PATH}")
    print(f"Prepared {len(output_snapshots)} output screenshots in: {OUTPUT_SNAPSHOT_DIR}")
    print(f"Saved {len(chart_descriptions)} chart images in: {CHART_DIR}")


if __name__ == "__main__":
    main()
