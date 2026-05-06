import base64
import io
import os
import socket
from pathlib import Path

import pandas as pd

try:
    BASE_DIR = Path(__file__).resolve().parent
except NameError:
    BASE_DIR = Path.cwd()
MPL_CACHE_DIR = BASE_DIR / ".cache" / "matplotlib"
MPL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE_DIR))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
from dash import Dash, Input, Output, State, dash_table, dcc, html, no_update


DATA_PATH = BASE_DIR / "data" / "indian_union_budget_fy_21_22_to_23_24.csv"
ALL_SCOPES = "__all__"
VALID_USERNAME = os.getenv("DASH_ADMIN_USER", "admin")
VALID_PASSWORD = os.getenv("DASH_ADMIN_PASSWORD", "budget2024")
DEFAULT_DASH_PORT = int(os.getenv("DASH_PORT", "8210"))

TEAM_MEMBERS = [
    ("Prince Kumar", "250101370075"),
    ("Abhinav Kumar", "250101370064"),
    ("Shivam Kumar", "250101370072"),
    ("Kadagala Kiran", "250101370068"),
]
PROJECT_GUIDE = "Subhankanta Panda"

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
PLOTLY_SCALE = ["#ffd166", "#ef476f", "#118ab2", "#073b4c"]
MATPLOTLIB_OPTIONS = [
    {"label": "Allocation Mix Pie", "value": "pie"},
    {"label": "Top Allocation Stem Plot", "value": "stem"},
    {"label": "Fiscal Trend Line", "value": "line"},
    {"label": "Revenue vs Capital Area Chart", "value": "area"},
    {"label": "Revenue vs Capital Stacked Bar", "value": "stacked"},
    {"label": "Lollipop Ranking", "value": "lollipop"},
    {"label": "Revenue vs Capital Share", "value": "sharebar"},
    {"label": "Period Change Bars", "value": "delta"},
]
PLOTLY_OPTIONS = [
    {"label": "Funnel Chart", "value": "funnel"},
    {"label": "Scatter Plot", "value": "scatter"},
    {"label": "Ranked Bar Chart", "value": "bar"},
    {"label": "Treemap", "value": "treemap"},
    {"label": "Sunburst", "value": "sunburst"},
    {"label": "Multi-Line Trend", "value": "trend"},
    {"label": "Waterfall Change View", "value": "waterfall"},
    {"label": "Revenue-Capital Polar", "value": "polar"},
]
SEABORN_OPTIONS = [
    {"label": "Boxplot", "value": "box"},
    {"label": "Histplot", "value": "hist"},
    {"label": "Heatmap", "value": "heatmap"},
    {"label": "Violin Plot", "value": "violin"},
    {"label": "Strip Plot", "value": "strip"},
    {"label": "Point Plot", "value": "point"},
    {"label": "Swarm Plot", "value": "swarm"},
    {"label": "ECDF Curve", "value": "ecdf"},
]
SPOTLIGHT_GRAPH_COUNT = 3
TOTAL_GRAPH_COUNT = len(MATPLOTLIB_OPTIONS) + len(PLOTLY_OPTIONS) + len(SEABORN_OPTIONS) + SPOTLIGHT_GRAPH_COUNT


def clean_text(value):
    text = "" if pd.isna(value) else str(value)
    text = text.replace("\xa0", " ")
    return " ".join(text.split())


def shorten_text(value, limit=42):
    text = clean_text(value)
    if len(text) <= limit:
        return text
    return f"{text[: limit - 3].rstrip()}..."


def format_budget(amount):
    if amount >= 100000:
        return f"Rs. {amount / 100000:,.2f} lakh crore"
    return f"Rs. {amount:,.2f} crore"


def compact_budget(amount):
    if amount >= 100000:
        return f"{amount / 100000:.2f} LC"
    if amount >= 1000:
        return f"{amount / 1000:.1f}K Cr"
    return f"{amount:.0f} Cr"


def budget_tick_formatter(value, _):
    return compact_budget(value)


def fig_to_uri(fig):
    buffer = io.BytesIO()
    fig.tight_layout()
    fig.savefig(
        buffer,
        format="png",
        dpi=160,
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
    )
    plt.close(fig)
    buffer.seek(0)
    encoded = base64.b64encode(buffer.read()).decode("utf-8")
    return f"data:image/png;base64,{encoded}"


def get_available_port(start_port=DEFAULT_DASH_PORT, max_tries=40):
    for port in range(start_port, start_port + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    return start_port


def run_dashboard_in_notebook(app_instance, mode="tab"):
    """
    Stable Jupyter runner.
    Re-running the notebook reuses the same primary port so old tabs do not
    drift onto stale app instances.
    Default mode opens the dashboard in a new browser tab so the notebook
    stays clean and the app has full page space.
    """
    launch_mode = "tab" if mode in {"tab", "browser", "external", "link"} else mode
    run_kwargs = {
        "debug": False,
        "jupyter_mode": launch_mode,
        "jupyter_height": 960,
        "dev_tools_hot_reload": False,
        "dev_tools_ui": False,
    }

    launch_port = DEFAULT_DASH_PORT
    try:
        app_instance.run(port=launch_port, **run_kwargs)
    except OSError:
        launch_port = get_available_port(start_port=DEFAULT_DASH_PORT + 1)
        print(f"Primary port {DEFAULT_DASH_PORT} is busy, using {launch_port} instead.")
        app_instance.run(port=launch_port, **run_kwargs)

    if launch_mode in {"external", "tab"}:
        launch_url = f"http://127.0.0.1:{launch_port}/"
        try:
            from IPython.display import HTML, display

            display(
                HTML(
                    f'<div style="margin-top: 12px;">'
                    f'<a href="{launch_url}" target="_blank" rel="noopener noreferrer">'
                    "Open dashboard in a new browser tab"
                    "</a></div>"
                )
            )
        except Exception:
            print(f"Open dashboard in a new browser tab: {launch_url}")


def load_budget_data(path):
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")

    raw_df = pd.read_csv(path)
    renamed_df = raw_df.copy()
    renamed_df.columns = [clean_text(column).replace("\n", " ") for column in renamed_df.columns]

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

    numeric_columns = [column for column in df.columns if column not in {"category", "serial_no", "ministry_department", "scheme"}]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0)

    return df


def build_department_summary(df):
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


def build_overall_totals(df):
    totals = {
        "ministry_department": "All Ministries / Departments",
        "scheme_count": int(df["scheme"].nunique()),
    }
    for config in YEAR_CONFIG.values():
        totals[config["revenue"]] = float(df[config["revenue"]].sum())
        totals[config["capital"]] = float(df[config["capital"]].sum())
        totals[config["total"]] = float(df[config["total"]].sum())
    return pd.Series(totals)


BUDGET_DF = load_budget_data(DATA_PATH)
DEPARTMENT_SUMMARY = build_department_summary(BUDGET_DF)
OVERALL_TOTALS = build_overall_totals(BUDGET_DF)
LATEST_YEAR_KEY = "budget23"
TOP_DEPARTMENT_ROW = DEPARTMENT_SUMMARY.nlargest(1, YEAR_CONFIG[LATEST_YEAR_KEY]["total"]).iloc[0]

SCOPE_OPTIONS = [{"label": "All Ministries / Departments", "value": ALL_SCOPES}] + [
    {"label": name, "value": name} for name in sorted(DEPARTMENT_SUMMARY["ministry_department"].tolist())
]


def resolve_scope_totals(scope):
    if scope == ALL_SCOPES:
        return OVERALL_TOTALS

    match = DEPARTMENT_SUMMARY[DEPARTMENT_SUMMARY["ministry_department"].eq(scope)]
    if not match.empty:
        return match.iloc[0]
    return OVERALL_TOTALS


def get_scope_frame(scope):
    if scope == ALL_SCOPES:
        return DEPARTMENT_SUMMARY.copy(), "ministry_department", "ministries / departments"

    scoped_df = BUDGET_DF[BUDGET_DF["ministry_department"].eq(scope)].copy()
    return scoped_df, "scheme", "schemes"


def current_columns(year_key):
    config = YEAR_CONFIG[year_key]
    return config["revenue"], config["capital"], config["total"], config["label"]


def scope_title(scope):
    return "All Ministries / Departments" if scope == ALL_SCOPES else scope


def build_meta_strip(items):
    return html.Div(
        className="meta-strip",
        children=[html.Span(item, className="meta-pill") for item in items],
    )


def build_signal_band(items, class_name="signal-band"):
    return html.Div(
        className=class_name,
        children=[
            html.Div(
                className="signal-card",
                children=[
                    html.P(label),
                    html.H4(value),
                ],
            )
            for label, value in items
        ],
    )


def build_year_summary(scope):
    selected = resolve_scope_totals(scope)
    return pd.DataFrame(
        [
            {
                "year_key": key,
                "year_label": config["label"],
                "revenue": selected[config["revenue"]],
                "capital": selected[config["capital"]],
                "total": selected[config["total"]],
            }
            for key, config in YEAR_CONFIG.items()
        ]
    )


def build_period_matrix(scope, top_n):
    total_columns = [YEAR_CONFIG[key]["total"] for key in YEAR_ORDER]
    chart_df, label_column, unit_label = get_scope_frame(scope)
    matrix_df = chart_df[[label_column] + total_columns].copy()
    matrix_df = matrix_df[matrix_df[total_columns].sum(axis=1) > 0]
    matrix_df["latest_sort"] = matrix_df[YEAR_CONFIG[LATEST_YEAR_KEY]["total"]]
    matrix_df = matrix_df.nlargest(top_n, "latest_sort").drop(columns="latest_sort")
    matrix_df = matrix_df.set_index(label_column)
    matrix_df.columns = [YEAR_CONFIG[key]["label"] for key in YEAR_ORDER]
    return matrix_df, unit_label


def build_distribution_frame(scope):
    total_columns = [YEAR_CONFIG[key]["total"] for key in YEAR_ORDER]
    label_map = {YEAR_CONFIG[key]["total"]: YEAR_CONFIG[key]["label"] for key in YEAR_ORDER}
    chart_df, label_column, unit_label = get_scope_frame(scope)

    melt_df = chart_df[[label_column] + total_columns].melt(
        id_vars=[label_column],
        value_vars=total_columns,
        var_name="year_column",
        value_name="budget_total",
    )
    melt_df["year_label"] = melt_df["year_column"].map(label_map)
    melt_df = melt_df[melt_df["budget_total"] >= 0].copy()
    return melt_df, label_column, unit_label


def create_stat_card(label, value, note, accent):
    return html.Div(
        className=f"kpi-card accent-{accent}",
        children=[
            html.P(label, className="kpi-label"),
            html.H3(value, className="kpi-value"),
            html.P(note, className="kpi-note"),
        ],
    )


def build_kpi_cards(scope, year_key):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)
    selected = resolve_scope_totals(scope)

    if scope == ALL_SCOPES:
        leader = DEPARTMENT_SUMMARY.nlargest(1, total_col).iloc[0]
        total_value = selected[total_col]
        revenue_share = selected[revenue_col] / total_value if total_value else 0
        capital_share = selected[capital_col] / total_value if total_value else 0
        leader_share = leader[total_col] / total_value if total_value else 0
        return [
            create_stat_card(
                f"{year_label} Envelope",
                format_budget(total_value),
                "Combined allocation across the full dataset",
                "neutral",
            ),
            create_stat_card(
                "Revenue Allocation",
                format_budget(selected[revenue_col]),
                f"{revenue_share:.1%} of the selected fiscal view",
                "revenue",
            ),
            create_stat_card(
                "Capital Allocation",
                format_budget(selected[capital_col]),
                f"{capital_share:.1%} of the selected fiscal view",
                "capital",
            ),
            create_stat_card(
                "Largest Allocation",
                shorten_text(leader["ministry_department"], 30),
                f"{format_budget(leader[total_col])} and {leader_share:.1%} of total",
                "highlight",
            ),
        ]

    scoped_df = BUDGET_DF[BUDGET_DF["ministry_department"].eq(scope)].copy()
    top_scheme = scoped_df.nlargest(1, total_col).iloc[0]
    total_value = selected[total_col]
    revenue_share = selected[revenue_col] / total_value if total_value else 0
    capital_share = selected[capital_col] / total_value if total_value else 0
    return [
        create_stat_card(
            "Selected Scope",
            shorten_text(scope, 34),
            f"{int(selected['scheme_count'])} schemes in the dataset",
            "neutral",
        ),
        create_stat_card(
            f"{year_label} Total",
            format_budget(total_value),
            f"Highest-value scheme: {shorten_text(top_scheme['scheme'], 34)}",
            "highlight",
        ),
        create_stat_card(
            "Revenue Share",
            f"{revenue_share:.1%}",
            format_budget(selected[revenue_col]),
            "revenue",
        ),
        create_stat_card(
            "Capital Share",
            f"{capital_share:.1%}",
            format_budget(selected[capital_col]),
            "capital",
        ),
    ]


def create_allocation_mix_pie(scope, year_key):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)
    selected = resolve_scope_totals(scope)
    title_scope = "All Ministries / Departments" if scope == ALL_SCOPES else scope

    values = [selected[revenue_col], selected[capital_col]]
    total_value = sum(values)
    if total_value == 0:
        values = [1, 0]

    fig, ax = plt.subplots(figsize=(7.2, 5.8))
    fig.patch.set_facecolor("#fffaf4")

    _, _, autotexts = ax.pie(
        values,
        labels=["Revenue", "Capital"],
        autopct="%1.1f%%",
        startangle=90,
        colors=["#0f766e", "#f59e0b"],
        wedgeprops={"width": 0.38, "edgecolor": "#fffaf4", "linewidth": 3},
        textprops={"fontsize": 11, "color": "#17324d", "fontweight": "bold"},
    )
    for auto_text in autotexts:
        auto_text.set_color("#17324d")

    ax.text(
        0,
        0,
        compact_budget(selected[total_col]),
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#17324d",
    )
    ax.set_title(
        f"Allocation Mix Pie\n{year_label} | {title_scope}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    return fig_to_uri(fig)


def create_fiscal_trend_line(scope):
    trend_df = build_year_summary(scope)
    title_scope = scope_title(scope)

    fig, ax = plt.subplots(figsize=(8.8, 5.8))
    fig.patch.set_facecolor("#fffaf4")
    ax.plot(
        trend_df["year_label"],
        trend_df["total"],
        marker="o",
        linewidth=3,
        markersize=8,
        color="#17324d",
    )
    ax.fill_between(trend_df["year_label"], trend_df["total"], color="#d9b36c", alpha=0.18)

    for x_value, y_value in zip(trend_df["year_label"], trend_df["total"]):
        ax.text(x_value, y_value, compact_budget(y_value), ha="center", va="bottom", fontsize=10, color="#17324d")

    ax.set_title(
        f"Fiscal Trend Line\n{title_scope}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("")
    ax.set_ylabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="y", linestyle="--", alpha=0.24)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_area_trend_chart(scope):
    trend_df = build_year_summary(scope)
    title_scope = scope_title(scope)
    positions = list(range(len(trend_df)))

    fig, ax = plt.subplots(figsize=(8.8, 5.8))
    fig.patch.set_facecolor("#fffaf4")
    ax.stackplot(
        positions,
        trend_df["revenue"],
        trend_df["capital"],
        labels=["Revenue", "Capital"],
        colors=["#0f766e", "#d7a03d"],
        alpha=0.86,
    )
    ax.plot(positions, trend_df["total"], color="#17324d", linewidth=2.8, marker="o")

    for x_value, y_value in zip(positions, trend_df["total"]):
        ax.text(x_value, y_value, compact_budget(y_value), ha="center", va="bottom", fontsize=10, color="#17324d")

    ax.set_title(
        f"Revenue vs Capital Area Chart\n{title_scope}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xticks(positions)
    ax.set_xticklabels(trend_df["year_label"])
    ax.set_xlabel("")
    ax.set_ylabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.legend(frameon=False, ncol=2, loc="upper left")
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_stacked_mix_bar(scope):
    trend_df = build_year_summary(scope)
    title_scope = scope_title(scope)

    fig, ax = plt.subplots(figsize=(8.8, 5.8))
    fig.patch.set_facecolor("#fffaf4")
    ax.bar(trend_df["year_label"], trend_df["revenue"], color="#0f766e", label="Revenue")
    ax.bar(
        trend_df["year_label"],
        trend_df["capital"],
        bottom=trend_df["revenue"],
        color="#d7a03d",
        label="Capital",
    )

    totals = trend_df["revenue"] + trend_df["capital"]
    for x_value, y_value in zip(trend_df["year_label"], totals):
        ax.text(x_value, y_value, compact_budget(y_value), ha="center", va="bottom", fontsize=10, color="#17324d")

    ax.set_title(
        f"Revenue vs Capital Stacked Bar\n{title_scope}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("")
    ax.set_ylabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.legend(frameon=False, ncol=2, loc="upper left")
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_share_comparison_chart(scope):
    trend_df = build_year_summary(scope).copy()
    totals = trend_df["total"].replace(0, pd.NA)
    trend_df["revenue_share"] = trend_df["revenue"].div(totals).fillna(0.0) * 100
    trend_df["capital_share"] = trend_df["capital"].div(totals).fillna(0.0) * 100
    title_scope = scope_title(scope)

    fig, ax = plt.subplots(figsize=(8.8, 5.8))
    fig.patch.set_facecolor("#fffaf4")
    ax.bar(trend_df["year_label"], trend_df["revenue_share"], color="#0f766e", label="Revenue share")
    ax.bar(
        trend_df["year_label"],
        trend_df["capital_share"],
        bottom=trend_df["revenue_share"],
        color="#d7a03d",
        label="Capital share",
    )

    for x_value, revenue_value, capital_value in zip(
        trend_df["year_label"], trend_df["revenue_share"], trend_df["capital_share"]
    ):
        ax.text(x_value, revenue_value / 2, f"{revenue_value:.1f}%", ha="center", va="center", fontsize=9, color="white")
        ax.text(
            x_value,
            revenue_value + (capital_value / 2),
            f"{capital_value:.1f}%",
            ha="center",
            va="center",
            fontsize=9,
            color="#17324d",
        )

    ax.set_title(
        f"Revenue vs Capital Share by Fiscal View\n{title_scope}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("")
    ax.set_ylabel("Share of total allocation (%)", color="#17324d")
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, ncol=2, loc="upper left")
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_growth_delta_chart(scope):
    trend_df = build_year_summary(scope).copy()
    delta_df = trend_df.assign(change=trend_df["total"].diff()).iloc[1:].copy()
    title_scope = scope_title(scope)
    colors = ["#0f766e" if value >= 0 else "#b85745" for value in delta_df["change"]]

    fig, ax = plt.subplots(figsize=(8.8, 5.8))
    fig.patch.set_facecolor("#fffaf4")
    ax.bar(delta_df["year_label"], delta_df["change"], color=colors, width=0.58)
    ax.axhline(0, color="#17324d", linewidth=1.2, alpha=0.7)

    for x_value, y_value in zip(delta_df["year_label"], delta_df["change"]):
        ax.text(
            x_value,
            y_value + (max(delta_df["change"].abs()) * 0.04 if not delta_df.empty else 1),
            compact_budget(abs(y_value)) if y_value >= 0 else f"-{compact_budget(abs(y_value))}",
            ha="center",
            va="bottom",
            fontsize=9,
            color="#17324d",
        )

    ax.set_title(
        f"Period-on-Period Budget Change\n{title_scope}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("")
    ax.set_ylabel("Change from previous fiscal view (Rs. crore)", color="#17324d")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_stem_plot(scope, year_key, top_n):
    _, _, total_col, year_label = current_columns(year_key)
    chart_df, label_column, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy()
    top_df = chart_df.nlargest(top_n, total_col).reset_index(drop=True)
    positions = list(range(1, len(top_df) + 1))
    labels = [shorten_text(value, 22) for value in top_df[label_column]]

    fig, ax = plt.subplots(figsize=(10.4, 6.2))
    fig.patch.set_facecolor("#fffaf4")
    markerline, stemlines, baseline = ax.stem(positions, top_df[total_col], basefmt=" ")
    plt.setp(stemlines, color="#0f4c5c", linewidth=2.2)
    plt.setp(markerline, color="#c04b37", markersize=9)

    ax.set_title(
        f"Stem Plot of Top {len(top_df)} {unit_label.title()}\n{year_label}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel(unit_label.title(), color="#17324d")
    ax.set_ylabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.set_xticks(positions)
    ax.set_xticklabels(labels, rotation=28, ha="right")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="y", linestyle="--", alpha=0.22)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for x_value, y_value in zip(positions, top_df[total_col]):
        ax.text(x_value, y_value, compact_budget(y_value), ha="center", va="bottom", fontsize=9, color="#17324d")

    return fig_to_uri(fig)


def create_lollipop_chart(scope, year_key, top_n):
    _, _, total_col, year_label = current_columns(year_key)
    chart_df, label_column, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy()
    top_df = chart_df.nlargest(top_n, total_col).sort_values(total_col).reset_index(drop=True)
    labels = [shorten_text(value, 26) for value in top_df[label_column]]
    positions = list(range(len(top_df)))
    max_value = float(top_df[total_col].max()) if not top_df.empty else 0
    label_offset = max_value * 0.02 if max_value else 1

    fig, ax = plt.subplots(figsize=(10.4, 6.2))
    fig.patch.set_facecolor("#fffaf4")
    ax.hlines(y=positions, xmin=0, xmax=top_df[total_col], color="#d8e6e2", linewidth=3.5)
    ax.scatter(top_df[total_col], positions, s=120, color="#c77830", edgecolor="#17324d", linewidth=1.1, zorder=3)

    for x_value, y_value in zip(top_df[total_col], positions):
        ax.text(x_value + label_offset, y_value, compact_budget(x_value), va="center", fontsize=9, color="#17324d")

    ax.set_title(
        f"Lollipop Ranking of Top {len(top_df)} {unit_label.title()}\n{year_label}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.set_ylabel(unit_label.title(), color="#17324d")
    ax.set_yticks(positions)
    ax.set_yticklabels(labels)
    ax.yaxis.grid(False)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="x", linestyle="--", alpha=0.22)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.invert_yaxis()
    return fig_to_uri(fig)


def create_funnel_chart(scope, year_key, top_n):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)
    chart_df, label_column, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy().nlargest(top_n, total_col)
    chart_df["label_text"] = chart_df[total_col].map(compact_budget)

    title = (
        f"Funnel Chart: Top {len(chart_df)} Departments"
        if scope == ALL_SCOPES
        else f"Funnel Chart: Top Schemes in {scope}"
    )

    fig = px.funnel(
        chart_df,
        x=total_col,
        y=label_column,
        color=label_column,
        color_discrete_sequence=["#ffd166", "#ef476f", "#118ab2", "#073b4c", "#f78c6b", "#3ec1d3"],
        custom_data=[revenue_col, capital_col],
        text="label_text",
    )
    fig.update_traces(
        texttemplate="%{text}",
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Total: Rs. %{x:,.2f} Cr<br>"
            "Revenue: Rs. %{customdata[0]:,.2f} Cr<br>"
            "Capital: Rs. %{customdata[1]:,.2f} Cr<extra></extra>"
        )
    )
    fig.update_layout(
        title=f"{title}<br><sup>{year_label}</sup>",
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        margin={"l": 8, "r": 18, "t": 70, "b": 12},
        height=460,
        xaxis_title="Budget allocation (Rs. crore)",
        yaxis_title="",
    )
    return fig


def create_plotly_rank_bar(scope, year_key, top_n):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)
    chart_df, label_column, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy().nlargest(top_n, total_col).sort_values(total_col)

    fig = px.bar(
        chart_df,
        x=total_col,
        y=label_column,
        orientation="h",
        color=total_col,
        color_continuous_scale=PLOTLY_SCALE,
        custom_data=[revenue_col, capital_col],
        text=chart_df[total_col].map(compact_budget),
    )
    fig.update_traces(
        textposition="outside",
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Total: Rs. %{x:,.2f} Cr<br>"
            "Revenue: Rs. %{customdata[0]:,.2f} Cr<br>"
            "Capital: Rs. %{customdata[1]:,.2f} Cr<extra></extra>"
        ),
    )
    fig.update_layout(
        title=f"Ranked Bar Chart: Top {len(chart_df)} {unit_label.title()}<br><sup>{year_label}</sup>",
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False,
        margin={"l": 8, "r": 18, "t": 70, "b": 12},
        height=460,
        xaxis_title="Budget allocation (Rs. crore)",
        yaxis_title="",
    )
    return fig


def create_scatter_chart(scope, year_key):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)
    chart_df, label_column, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy()

    fig = px.scatter(
        chart_df,
        x=revenue_col,
        y=capital_col,
        size=total_col,
        color=total_col,
        color_continuous_scale=PLOTLY_SCALE,
        hover_name=label_column,
        custom_data=[total_col],
    )
    fig.update_traces(
        marker={"opacity": 0.84, "line": {"width": 1, "color": "rgba(255,255,255,0.72)"}},
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            "Revenue: Rs. %{x:,.2f} Cr<br>"
            "Capital: Rs. %{y:,.2f} Cr<br>"
            "Total: Rs. %{customdata[0]:,.2f} Cr<extra></extra>"
        ),
    )

    if scope == ALL_SCOPES:
        leader = chart_df.nlargest(1, total_col).iloc[0]
        fig.add_annotation(
            x=leader[revenue_col],
            y=leader[capital_col],
            text=shorten_text(leader[label_column], 28),
            showarrow=True,
            arrowhead=2,
            arrowcolor="#b91c1c",
            bgcolor="rgba(255,255,255,0.92)",
        )

    fig.update_layout(
        title=f"Scatter Plot of Revenue vs Capital<br><sup>{year_label}</sup>",
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False,
        margin={"l": 8, "r": 18, "t": 70, "b": 12},
        height=460,
        xaxis_title="Revenue allocation (Rs. crore)",
        yaxis_title="Capital allocation (Rs. crore)",
    )
    return fig


def create_plotly_trend_chart(scope):
    trend_df = build_year_summary(scope).copy()
    metric_labels = {"revenue": "Revenue", "capital": "Capital", "total": "Total"}
    melt_df = trend_df.melt(
        id_vars=["year_label"],
        value_vars=["revenue", "capital", "total"],
        var_name="metric",
        value_name="amount",
    )
    melt_df["metric"] = melt_df["metric"].map(metric_labels)

    fig = px.line(
        melt_df,
        x="year_label",
        y="amount",
        color="metric",
        markers=True,
        color_discrete_map={
            "Revenue": "#0f766e",
            "Capital": "#d7a03d",
            "Total": "#17324d",
        },
    )
    fig.update_traces(
        mode="lines+markers",
        line={"width": 3},
        marker={"size": 10},
        hovertemplate="<b>%{fullData.name}</b><br>%{x}: Rs. %{y:,.2f} Cr<extra></extra>",
    )
    fig.update_layout(
        title=f"Multi-Line Fiscal Trend<br><sup>{scope_title(scope)}</sup>",
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 8, "r": 18, "t": 70, "b": 12},
        height=460,
        xaxis_title="Fiscal view",
        yaxis_title="Budget allocation (Rs. crore)",
        legend_title_text="",
    )
    return fig


def create_waterfall_chart(scope):
    trend_df = build_year_summary(scope).copy()
    measures = ["absolute"] + ["relative"] * (len(trend_df) - 1)
    values = [trend_df.iloc[0]["total"]] + trend_df["total"].diff().iloc[1:].tolist()

    fig = go.Figure(
        go.Waterfall(
            measure=measures,
            x=trend_df["year_label"],
            y=values,
            connector={"line": {"color": "rgba(23, 50, 77, 0.35)"}},
            increasing={"marker": {"color": "#0f766e"}},
            decreasing={"marker": {"color": "#b85745"}},
            totals={"marker": {"color": "#17324d"}},
            text=[compact_budget(abs(value)) for value in values],
            textposition="outside",
            hovertemplate="%{x}<br>Change: Rs. %{y:,.2f} Cr<extra></extra>",
        )
    )
    fig.update_layout(
        title=f"Waterfall Change View<br><sup>{scope_title(scope)}</sup>",
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 8, "r": 18, "t": 70, "b": 12},
        height=460,
        xaxis_title="Fiscal view",
        yaxis_title="Change in allocation (Rs. crore)",
        showlegend=False,
    )
    return fig


def create_share_polar_chart(scope):
    trend_df = build_year_summary(scope).copy()
    totals = trend_df["total"].replace(0, pd.NA)
    trend_df["revenue_share"] = trend_df["revenue"].div(totals).fillna(0.0) * 100
    trend_df["capital_share"] = trend_df["capital"].div(totals).fillna(0.0) * 100

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=trend_df["revenue_share"],
            theta=trend_df["year_label"],
            fill="toself",
            name="Revenue share",
            line={"color": "#0f766e", "width": 3},
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=trend_df["capital_share"],
            theta=trend_df["year_label"],
            fill="toself",
            name="Capital share",
            line={"color": "#d7a03d", "width": 3},
        )
    )
    fig.update_layout(
        title=f"Revenue-Capital Polar Balance<br><sup>{scope_title(scope)}</sup>",
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        polar={
            "bgcolor": "rgba(0,0,0,0)",
            "radialaxis": {"visible": True, "range": [0, 100], "ticksuffix": "%", "gridcolor": "rgba(23, 50, 77, 0.1)"},
            "angularaxis": {"gridcolor": "rgba(23, 50, 77, 0.08)"},
        },
        margin={"l": 8, "r": 18, "t": 70, "b": 12},
        height=460,
        legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": 1.08},
    )
    return fig


def create_spotlight_trend_chart(scope):
    trend_df = build_year_summary(scope)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=trend_df["year_label"],
            y=trend_df["total"],
            mode="lines+markers",
            line={"color": "#17324d", "width": 3},
            marker={"size": 9, "color": "#d9a441"},
            fill="tozeroy",
            fillcolor="rgba(23, 50, 77, 0.12)",
            hovertemplate="%{x}<br>Total: Rs. %{y:,.2f} Cr<extra></extra>",
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 8, "r": 8, "t": 8, "b": 12},
        height=250,
        showlegend=False,
        xaxis_title="",
        yaxis_title="",
        font={"family": "DM Sans", "size": 12, "color": "#17324d"},
    )
    fig.update_yaxes(showgrid=True, gridcolor="rgba(23, 50, 77, 0.08)", zeroline=False)
    fig.update_xaxes(showgrid=False)
    return fig


def create_spotlight_mix_chart(scope, year_key):
    revenue_col, capital_col, total_col, _ = current_columns(year_key)
    selected = resolve_scope_totals(scope)
    values = [selected[revenue_col], selected[capital_col]]

    if sum(values) == 0:
        values = [1, 0]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=["Revenue", "Capital"],
                values=values,
                hole=0.66,
                sort=False,
                marker={"colors": ["#1f7a72", "#d9a441"]},
                textinfo="percent",
                hovertemplate="%{label}: Rs. %{value:,.2f} Cr<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 8, "r": 8, "t": 8, "b": 8},
        height=250,
        showlegend=True,
        legend={
            "orientation": "h",
            "x": 0.5,
            "y": -0.08,
            "xanchor": "center",
            "font": {"family": "DM Sans", "size": 11},
        },
        annotations=[
            {
                "text": compact_budget(selected[total_col]),
                "showarrow": False,
                "font": {"family": "Space Grotesk", "size": 18, "color": "#17324d"},
            }
        ],
        font={"family": "DM Sans", "size": 12, "color": "#17324d"},
    )
    return fig


def create_spotlight_rank_chart(scope, year_key, top_n):
    _, _, total_col, _ = current_columns(year_key)
    chart_df, label_column, _ = get_scope_frame(scope)
    top_df = chart_df[chart_df[total_col] > 0].copy().nlargest(top_n, total_col).sort_values(total_col)
    labels = [shorten_text(value, 28) for value in top_df[label_column]]

    fig = go.Figure(
        data=[
            go.Bar(
                x=top_df[total_col],
                y=labels,
                orientation="h",
                marker={
                    "color": ["#d9a441", "#cf7f39", "#2a6f6a", "#5b7fa3", "#17324d"][: len(top_df)],
                    "line": {"color": "rgba(255,255,255,0.9)", "width": 1},
                },
                text=[compact_budget(value) for value in top_df[total_col]],
                textposition="outside",
                hovertemplate="%{y}<br>Total: Rs. %{x:,.2f} Cr<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 8, "r": 24, "t": 8, "b": 12},
        height=250,
        showlegend=False,
        xaxis_title="",
        yaxis_title="",
        font={"family": "DM Sans", "size": 12, "color": "#17324d"},
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(23, 50, 77, 0.08)", zeroline=False)
    fig.update_yaxes(showgrid=False, automargin=True)
    return fig


def create_treemap_chart(scope, year_key, top_n):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)

    if scope == ALL_SCOPES:
        top_scopes = DEPARTMENT_SUMMARY.nlargest(top_n, total_col)["ministry_department"]
        chart_df = BUDGET_DF[BUDGET_DF["ministry_department"].isin(top_scopes)].copy()
        chart_df = chart_df[chart_df[total_col] > 0].copy()
        chart_df["portfolio"] = year_label
        path = ["portfolio", "ministry_department", "scheme"]
        title = f"Treemap of Top {top_n} Portfolio Scopes"
    else:
        chart_df = BUDGET_DF[BUDGET_DF["ministry_department"].eq(scope)].copy()
        chart_df = chart_df[chart_df[total_col] > 0].copy()
        chart_df["portfolio"] = scope
        path = ["portfolio", "scheme"]
        title = f"Treemap of Scheme Structure in {scope}"

    fig = px.treemap(
        chart_df,
        path=path,
        values=total_col,
        color=total_col,
        color_continuous_scale=PLOTLY_SCALE,
        custom_data=[revenue_col, capital_col],
    )
    fig.update_traces(
        root_color="rgba(0,0,0,0)",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Total: Rs. %{value:,.2f} Cr<br>"
            "Revenue: Rs. %{customdata[0]:,.2f} Cr<br>"
            "Capital: Rs. %{customdata[1]:,.2f} Cr<extra></extra>"
        ),
    )
    fig.update_layout(
        title=f"{title}<br><sup>{year_label}</sup>",
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        margin={"l": 0, "r": 0, "t": 70, "b": 0},
        coloraxis_showscale=False,
        height=460,
    )
    return fig


def create_sunburst_chart(scope, year_key, top_n):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)

    if scope == ALL_SCOPES:
        top_scopes = DEPARTMENT_SUMMARY.nlargest(top_n, total_col)["ministry_department"]
        chart_df = BUDGET_DF[BUDGET_DF["ministry_department"].isin(top_scopes)].copy()
        chart_df = chart_df[chart_df[total_col] > 0].copy()
        path = ["ministry_department", "scheme"]
        title = f"Sunburst of Top {top_n} Portfolio Scopes"
    else:
        chart_df = BUDGET_DF[BUDGET_DF["ministry_department"].eq(scope)].copy()
        chart_df = chart_df[chart_df[total_col] > 0].copy()
        chart_df["portfolio"] = scope
        path = ["portfolio", "scheme"]
        title = f"Sunburst of Scheme Structure in {scope}"

    fig = px.sunburst(
        chart_df,
        path=path,
        values=total_col,
        color=total_col,
        color_continuous_scale=PLOTLY_SCALE,
        custom_data=[revenue_col, capital_col],
    )
    fig.update_traces(
        insidetextorientation="radial",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Total: Rs. %{value:,.2f} Cr<br>"
            "Revenue: Rs. %{customdata[0]:,.2f} Cr<br>"
            "Capital: Rs. %{customdata[1]:,.2f} Cr<extra></extra>"
        ),
    )
    fig.update_layout(
        title=f"{title}<br><sup>{year_label}</sup>",
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        margin={"l": 0, "r": 0, "t": 70, "b": 0},
        coloraxis_showscale=False,
        height=460,
    )
    return fig


def create_boxplot(scope):
    melt_df, _, unit_label = build_distribution_frame(scope)

    fig, ax = plt.subplots(figsize=(9.3, 6.1))
    fig.patch.set_facecolor("#fffaf4")
    sns.boxplot(
        data=melt_df,
        x="year_label",
        y="budget_total",
        hue="year_label",
        dodge=False,
        palette=["#8ecae6", "#219ebc", "#ffb703", "#fb8500"],
        ax=ax,
    )
    if ax.get_legend():
        ax.get_legend().remove()

    sample_df = melt_df.sample(min(120, len(melt_df)), random_state=42)
    sns.stripplot(
        data=sample_df,
        x="year_label",
        y="budget_total",
        color="#17324d",
        alpha=0.24,
        jitter=0.2,
        ax=ax,
    )

    ax.set_title(
        f"Seaborn Boxplot of Allocation Spread\nAcross Fiscal Views for {unit_label.title()}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("")
    ax.set_ylabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_violinplot(scope):
    melt_df, _, unit_label = build_distribution_frame(scope)
    melt_df = melt_df[melt_df["budget_total"] > 0].copy()

    fig, ax = plt.subplots(figsize=(9.3, 6.1))
    fig.patch.set_facecolor("#fffaf4")
    sns.violinplot(
        data=melt_df,
        x="year_label",
        y="budget_total",
        hue="year_label",
        dodge=False,
        palette=["#8ecae6", "#219ebc", "#ffb703", "#fb8500"],
        inner="quartile",
        ax=ax,
    )
    if ax.get_legend():
        ax.get_legend().remove()

    ax.set_title(
        f"Violin Plot of Fiscal Distribution\nAcross {unit_label.title()}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("")
    ax.set_ylabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_stripplot(scope):
    melt_df, _, unit_label = build_distribution_frame(scope)
    melt_df = melt_df[melt_df["budget_total"] > 0].copy()
    if len(melt_df) > 320:
        melt_df = melt_df.sample(320, random_state=42)

    fig, ax = plt.subplots(figsize=(9.3, 6.1))
    fig.patch.set_facecolor("#fffaf4")
    sns.stripplot(
        data=melt_df,
        x="year_label",
        y="budget_total",
        hue="year_label",
        dodge=False,
        jitter=0.24,
        alpha=0.58,
        size=5.5,
        palette=["#8ecae6", "#219ebc", "#ffb703", "#fb8500"],
        ax=ax,
    )
    if ax.get_legend():
        ax.get_legend().remove()

    ax.set_title(
        f"Strip Plot of Allocation Distribution\nAcross Fiscal Views for {unit_label.title()}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("")
    ax.set_ylabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_pointplot(scope):
    melt_df, _, unit_label = build_distribution_frame(scope)
    melt_df = melt_df[melt_df["budget_total"] > 0].copy()

    fig, ax = plt.subplots(figsize=(9.3, 6.1))
    fig.patch.set_facecolor("#fffaf4")
    sns.pointplot(
        data=melt_df,
        x="year_label",
        y="budget_total",
        estimator="median",
        errorbar=None,
        color="#17324d",
        markers="o",
        linestyles="-",
        ax=ax,
    )

    ax.set_title(
        f"Point Plot of Median Allocation\nAcross Fiscal Views for {unit_label.title()}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("")
    ax.set_ylabel("Median allocation (Rs. crore)", color="#17324d")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_swarmplot(scope, year_key):
    _, _, total_col, year_label = current_columns(year_key)
    chart_df, _, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy()
    if len(chart_df) > 180:
        chart_df = chart_df.sample(180, random_state=42)

    fig, ax = plt.subplots(figsize=(9.3, 6.1))
    fig.patch.set_facecolor("#fffaf4")
    sns.swarmplot(data=chart_df, x=total_col, color="#2a6f6a", size=5.4, alpha=0.8, ax=ax)

    ax.set_title(
        f"Swarm Plot of Allocations\n{year_label} for {unit_label.title()}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="x", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    return fig_to_uri(fig)


def create_ecdf_plot(scope):
    melt_df, _, unit_label = build_distribution_frame(scope)
    melt_df = melt_df[melt_df["budget_total"] > 0].copy()

    fig, ax = plt.subplots(figsize=(9.3, 6.1))
    fig.patch.set_facecolor("#fffaf4")
    sns.ecdfplot(
        data=melt_df,
        x="budget_total",
        hue="year_label",
        palette=["#8ecae6", "#219ebc", "#ffb703", "#fb8500"],
        linewidth=2.4,
        ax=ax,
    )

    ax.set_title(
        f"ECDF Curve of Allocation Distribution\nAcross Fiscal Views for {unit_label.title()}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.set_ylabel("Cumulative share of observations", color="#17324d")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(budget_tick_formatter))
    ax.grid(axis="both", linestyle="--", alpha=0.18)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_histplot(scope, year_key):
    _, _, total_col, year_label = current_columns(year_key)
    chart_df, _, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy()

    fig, ax = plt.subplots(figsize=(9.3, 6.1))
    fig.patch.set_facecolor("#fffaf4")
    sns.histplot(chart_df[total_col], bins=min(18, max(8, len(chart_df))), kde=True, color="#0f766e", ax=ax)

    mean_value = chart_df[total_col].mean()
    ax.axvline(mean_value, color="#b91c1c", linestyle="--", linewidth=2, label=f"Mean: {compact_budget(mean_value)}")
    ax.legend(frameon=False, loc="upper right")

    if scope == ALL_SCOPES:
        ax.set_xscale("log")

    ax.set_title(
        f"Distribution of Allocations\n{year_label} for {unit_label.title()}",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("Budget allocation (Rs. crore)", color="#17324d")
    ax.set_ylabel(f"Number of {unit_label}", color="#17324d")
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_heatmap(scope, top_n):
    matrix_df, unit_label = build_period_matrix(scope, top_n)

    fig, ax = plt.subplots(figsize=(9.3, 6.1))
    fig.patch.set_facecolor("#fffaf4")
    sns.heatmap(matrix_df, annot=True, fmt=".0f", cmap="YlGnBu", linewidths=0.4, ax=ax, cbar=False)
    ax.set_title(
        f"Heatmap of Top {len(matrix_df)} {unit_label.title()}\nAcross Fiscal Views",
        fontsize=16,
        fontweight="bold",
        color="#17324d",
        pad=16,
    )
    ax.set_xlabel("")
    ax.set_ylabel("")
    return fig_to_uri(fig)


def insight_panel(title, lines):
    return html.Div(
        className="insight-panel",
        children=[
            html.P("Quick read", className="insight-kicker"),
            html.H4(title, className="insight-title"),
            html.Ul([html.Li(line) for line in lines], className="insight-list"),
        ],
    )


def matplotlib_insights(view, scope, year_key, top_n):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)
    selected = resolve_scope_totals(scope)

    if view == "pie":
        total_value = selected[total_col]
        revenue_share = selected[revenue_col] / total_value if total_value else 0
        capital_share = selected[capital_col] / total_value if total_value else 0
        scope_name = "the full dataset" if scope == ALL_SCOPES else scope
        lines = [
            f"{scope_name} allocates {revenue_share:.1%} to revenue and {capital_share:.1%} to capital in {year_label}.",
            f"Total allocation in this scope is {format_budget(total_value)}.",
            "This view is useful for presentation slides because the split is easy to read at a glance.",
            "Use the fiscal filter to compare how the mix shifts from actuals to revised and budget estimates.",
        ]
        return insight_panel("Allocation Mix", lines)

    if view == "line":
        trend_df = build_year_summary(scope)
        change = trend_df.iloc[-1]["total"] - trend_df.iloc[0]["total"]
        lines = [
            f"The selected scope moves from {format_budget(trend_df.iloc[0]['total'])} to {format_budget(trend_df.iloc[-1]['total'])} across the displayed fiscal timeline.",
            f"The absolute change across the timeline is {format_budget(change)}.",
            "This line view is the cleanest way to show direction and momentum across years.",
            "Use it when you want a clear narrative arc instead of a dense tabular comparison.",
        ]
        return insight_panel("Trend Line Notes", lines)

    if view == "area":
        trend_df = build_year_summary(scope)
        latest = trend_df.iloc[-1]
        lines = [
            f"The latest fiscal view combines {format_budget(latest['revenue'])} in revenue with {format_budget(latest['capital'])} in capital allocation.",
            "The filled area emphasizes both growth in scale and shifts in composition across the four fiscal views.",
            "This is stronger than a simple line when you want to show cumulative weight as well as movement.",
            "Use it when the audience needs to see how the envelope builds from revenue and capital together.",
        ]
        return insight_panel("Area Chart Notes", lines)

    if view == "stacked":
        total_value = selected[total_col]
        revenue_share = selected[revenue_col] / total_value if total_value else 0
        capital_share = selected[capital_col] / total_value if total_value else 0
        lines = [
            f"In {year_label}, the selected scope splits into {revenue_share:.1%} revenue and {capital_share:.1%} capital.",
            "Stacked bars show how the spending mix evolves even when the total envelope changes.",
            "This is useful when composition matters just as much as scale.",
            "It is particularly effective for comparing fiscal style across the four budget views.",
        ]
        return insight_panel("Composition Across Years", lines)

    if view == "sharebar":
        trend_df = build_year_summary(scope)
        latest = trend_df.iloc[-1]
        latest_total = latest["total"] or 0
        latest_revenue_share = latest["revenue"] / latest_total if latest_total else 0
        latest_capital_share = latest["capital"] / latest_total if latest_total else 0
        lines = [
            f"In the latest view, revenue stands at {latest_revenue_share:.1%} and capital at {latest_capital_share:.1%}.",
            "The 100% stacked bars focus on spending style rather than raw amount.",
            "This makes it easier to compare fiscal composition across years even when total allocation changes sharply.",
            "Use it when you want to explain mix stability or mix shift in one glance.",
        ]
        return insight_panel("Share Comparison", lines)

    if view == "delta":
        trend_df = build_year_summary(scope).copy()
        delta_df = trend_df.assign(change=trend_df["total"].diff()).iloc[1:]
        strongest = delta_df.loc[delta_df["change"].abs().idxmax()]
        lines = [
            f"The biggest movement occurs at {strongest['year_label']} with a shift of {format_budget(abs(strongest['change']))}.",
            "Positive bars show expansion from the previous fiscal view, while negative bars show pullback.",
            "This chart is useful when the question is about change between periods, not just the final level.",
            "Use it to explain momentum in viva or presentation settings.",
        ]
        return insight_panel("Period Change Notes", lines)

    if view == "lollipop":
        chart_df, label_column, unit_label = get_scope_frame(scope)
        chart_df = chart_df[chart_df[total_col] > 0].copy()
        top_df = chart_df.nlargest(top_n, total_col)
        leader = top_df.iloc[0]
        concentration = top_df[total_col].sum() / chart_df[total_col].sum() if not chart_df.empty else 0
        lines = [
            f"{shorten_text(leader[label_column], 42)} anchors the ranking at {format_budget(leader[total_col])}.",
            f"The displayed lollipop marks cover {concentration:.1%} of the selected scope.",
            "This format reads like a premium leaderboard because it keeps the page light while preserving rank and scale.",
            "Use it when you want a cleaner alternative to dense bars or tables.",
        ]
        return insight_panel("Lollipop Ranking", lines)

    chart_df, label_column, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy()
    top_df = chart_df.nlargest(top_n, total_col)
    leader = top_df.iloc[0]
    concentration = top_df[total_col].sum() / chart_df[total_col].sum() if not chart_df.empty else 0
    lines = [
        f"{shorten_text(leader[label_column], 42)} is the largest entry in this stem plot at {format_budget(leader[total_col])}.",
        f"The top {len(top_df)} {unit_label} shown here account for {concentration:.1%} of the selected scope.",
        "Stem plots are helpful when you want to compare ranking and distance between values at the same time.",
        "Switching scope moves this view from department-level analysis to scheme-level drilldown.",
    ]
    return insight_panel("Stem Plot Notes", lines)


def plotly_insights(view, scope, year_key, top_n):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)
    chart_df, label_column, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy()

    if view == "funnel":
        top_df = chart_df.nlargest(top_n, total_col)
        leader = top_df.iloc[0]
        concentration = top_df[total_col].sum() / chart_df[total_col].sum() if not chart_df.empty else 0
        lines = [
            f"{shorten_text(leader[label_column], 42)} leads the funnel for {year_label} with {format_budget(leader[total_col])}.",
            f"The displayed rows represent {concentration:.1%} of the selected scope.",
            "Funnel charts make it easy to show how quickly allocations concentrate in a few major heads.",
            f"When scope is set to all, you compare departments; when narrowed, you compare schemes inside one department.",
        ]
        return insight_panel("Funnel Highlights", lines)

    if view == "bar":
        top_df = chart_df.nlargest(top_n, total_col)
        leader = top_df.iloc[0]
        concentration = top_df[total_col].sum() / chart_df[total_col].sum() if not chart_df.empty else 0
        lines = [
            f"{shorten_text(leader[label_column], 42)} stands at the top of the ranked comparison for {year_label}.",
            f"The displayed bars represent {concentration:.1%} of the selected scope.",
            "This is the most readable view for direct ranking and magnitude comparison.",
            "Use it when you want quick comparison without sacrificing interactivity.",
        ]
        return insight_panel("Ranking Highlights", lines)

    if view == "treemap":
        lines = [
            f"The treemap turns {unit_label} into an area-based structure, so larger blocks indicate heavier allocation weight.",
            "It is particularly useful for spotting concentration without reading a full table.",
            "Color and area both follow allocation magnitude, which makes dominant pockets stand out quickly.",
            "Use this when you want structural context rather than only rank order.",
        ]
        return insight_panel("Treemap Reading Guide", lines)

    if view == "sunburst":
        lines = [
            f"The sunburst shows how the selected fiscal view expands from larger {unit_label} into inner and outer structural layers.",
            "It is useful when you want hierarchy and proportionality in one chart.",
            "Compared with a treemap, this view feels more presentation-led and easier to narrate in circular form.",
            "Use it when you want to explain both dominance and hierarchy at the same time.",
        ]
        return insight_panel("Sunburst Reading Guide", lines)

    if view == "trend":
        trend_df = build_year_summary(scope)
        lines = [
            f"Total allocation peaks at {format_budget(trend_df['total'].max())} across the displayed fiscal views.",
            "The three lines separate total, revenue, and capital so you can compare direction without changing charts.",
            "This is the cleanest interactive view for explaining budget momentum across the full timeline.",
            "Use it when you want hoverable detail but a simpler narrative than scatter or treemap.",
        ]
        return insight_panel("Trend Highlights", lines)

    if view == "waterfall":
        trend_df = build_year_summary(scope)
        delta_df = trend_df.assign(change=trend_df["total"].diff()).iloc[1:]
        lines = [
            f"The waterfall starts at {format_budget(trend_df.iloc[0]['total'])} and steps through each fiscal transition.",
            f"The strongest period shift is {format_budget(abs(delta_df['change'].abs().max()))} across the displayed sequence.",
            "This is the clearest interactive chart for showing how the envelope changes one step at a time.",
            "Use it when you want to narrate progression rather than just compare endpoints.",
        ]
        return insight_panel("Waterfall Highlights", lines)

    if view == "polar":
        trend_df = build_year_summary(scope)
        latest = trend_df.iloc[-1]
        latest_total = latest["total"] or 0
        lines = [
            f"The polar shape compares revenue and capital share across all fiscal views for {scope_title(scope)}.",
            f"In the latest lens, revenue contributes {(latest['revenue'] / latest_total if latest_total else 0):.1%} of the total envelope.",
            "Circular comparison makes mix balance easy to discuss without reading a table or stacked bar labels.",
            "Use it when you want a more presentation-led view of composition patterns.",
        ]
        return insight_panel("Polar Balance Notes", lines)

    leader = chart_df.nlargest(1, total_col).iloc[0]
    capital_heavy_share = (chart_df[capital_col] > chart_df[revenue_col]).mean() if not chart_df.empty else 0
    lines = [
        f"{shorten_text(leader[label_column], 42)} appears as the largest bubble in this scatter view.",
        f"{capital_heavy_share:.1%} of the plotted {unit_label} have capital allocation above revenue allocation.",
        "Points above the notional diagonal are more capital-led, while points stretched right are more revenue-led.",
        "This chart is especially useful when you want to compare spending style instead of only total size.",
    ]
    return insight_panel("Scatter Reading Guide", lines)


def seaborn_insights(view, scope, year_key, top_n):
    _, _, total_col, year_label = current_columns(year_key)
    chart_df, label_column, unit_label = get_scope_frame(scope)
    chart_df = chart_df[chart_df[total_col] > 0].copy()

    if view == "box":
        latest_total_col = YEAR_CONFIG[LATEST_YEAR_KEY]["total"]
        latest_median = chart_df[latest_total_col].median()
        actual_median = chart_df[YEAR_CONFIG["actual"]["total"]].median()
        lines = [
            f"The median allocation moves from {format_budget(actual_median)} in Actual 2021-22 to {format_budget(latest_median)} in Budget 2023-24.",
            "The box shows the middle half of the distribution, while the dots reveal spread and outliers.",
            "This is a compact way to compare all fiscal views without switching charts.",
            f"With scope filtering, the same chart shifts from department spread to scheme spread inside {scope}." if scope != ALL_SCOPES else "With the all-scope view, you can compare how departmental allocations spread across fiscal views.",
        ]
        return insight_panel("Boxplot Notes", lines)

    if view == "violin":
        lines = [
            "The violin shape shows where allocations are densely concentrated across fiscal views.",
            "Wider sections indicate common allocation bands, while thinner sections indicate rarer values.",
            "This gives a richer picture of spread than a boxplot alone.",
            "Use it when distribution shape matters, not just median and outliers.",
        ]
        return insight_panel("Distribution Shape", lines)

    if view == "heatmap":
        lines = [
            f"The heatmap compares the top {top_n} {unit_label} side by side across all fiscal views.",
            "Darker cells indicate heavier allocation concentration, making pattern shifts easy to detect.",
            "This is one of the fastest ways to compare movement across years without scanning many rows.",
            "Use it when you want a compact matrix view of the strongest entries.",
        ]
        return insight_panel("Heatmap Notes", lines)

    if view == "strip":
        lines = [
            "Each dot represents one observed allocation, so you can see both spread and crowding across fiscal views.",
            "This keeps the raw observations visible instead of compressing them into summary statistics.",
            "It is especially helpful when you want to show clustering and variation at the same time.",
            "Use it when a median or quartile alone would hide too much of the data texture.",
        ]
        return insight_panel("Strip Plot Notes", lines)

    if view == "point":
        lines = [
            "The point plot tracks the median allocation across the four fiscal views.",
            "It is a very clear chart for showing whether the middle of the distribution is rising, flat, or softening.",
            "Compared with the line and area charts, this one focuses on the typical allocation instead of the total envelope.",
            "Use it when you want a compact statistical trend view for presentation or viva discussion.",
        ]
        return insight_panel("Point Plot Notes", lines)

    if view == "swarm":
        lines = [
            f"The swarm plot shows individual {unit_label} without overlap in {year_label}.",
            "Compared with a histogram, you can see exact crowding, gaps, and isolated high-value observations.",
            "This is useful when you want a raw-observation view but still want the chart to feel clean and organized.",
            "Use it when distribution texture matters more than summary lines.",
        ]
        return insight_panel("Swarm Plot Notes", lines)

    if view == "ecdf":
        lines = [
            "The ECDF curve shows how quickly the cumulative share of observations builds across each fiscal view.",
            "Steeper early curves indicate many entries packed into lower allocation bands, while flatter sections reveal long tails.",
            "This is one of the best charts for comparing distribution shape without relying only on quartiles.",
            "Use it when you want to explain concentration and spread in one statistical view.",
        ]
        return insight_panel("ECDF Reading Guide", lines)

    mean_value = chart_df[total_col].mean() if not chart_df.empty else 0
    lines = [
        f"The histogram summarizes how {unit_label} are distributed in {year_label}.",
        f"The dashed reference line marks the mean at {format_budget(mean_value)}.",
        "The overall view is strongly skewed, which is why a few large heads dominate the upper end of the distribution.",
        "Use this plot when you want to explain whether the budget is broadly spread or concentrated in a handful of entries.",
    ]
    return insight_panel("Distribution Context", lines)


def build_table(scope, year_key, top_n):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)

    if scope == ALL_SCOPES:
        table_df = DEPARTMENT_SUMMARY.sort_values(total_col, ascending=False).head(top_n).copy()
        table_df["capital_share"] = table_df[capital_col].div(table_df[total_col]).fillna(0.0)
        subtitle = f"Top {top_n} ministries / departments in {year_label}"
        display_df = pd.DataFrame(
            {
                "Ministry / Department": table_df["ministry_department"],
                "Schemes": table_df["scheme_count"],
                "Revenue (Rs. Cr)": table_df[revenue_col].map(lambda value: f"{value:,.2f}"),
                "Capital (Rs. Cr)": table_df[capital_col].map(lambda value: f"{value:,.2f}"),
                "Total (Rs. Cr)": table_df[total_col].map(lambda value: f"{value:,.2f}"),
                "Capital Share": table_df["capital_share"].map(lambda value: f"{value:.1%}"),
            }
        )
    else:
        scoped_df = BUDGET_DF[BUDGET_DF["ministry_department"].eq(scope)].copy()
        scoped_df = scoped_df.sort_values(total_col, ascending=False).head(top_n)
        scoped_df["capital_share"] = scoped_df[capital_col].div(scoped_df[total_col]).fillna(0.0)
        subtitle = f"Top {top_n} schemes inside {scope} for {year_label}"
        display_df = pd.DataFrame(
            {
                "Scheme": scoped_df["scheme"].map(lambda value: shorten_text(value, 58)),
                "Category": scoped_df["category"],
                "Revenue (Rs. Cr)": scoped_df[revenue_col].map(lambda value: f"{value:,.2f}"),
                "Capital (Rs. Cr)": scoped_df[capital_col].map(lambda value: f"{value:,.2f}"),
                "Total (Rs. Cr)": scoped_df[total_col].map(lambda value: f"{value:,.2f}"),
                "Capital Share": scoped_df["capital_share"].map(lambda value: f"{value:.1%}"),
            }
        )

    return html.Div(
        children=[
            html.P(subtitle, className="table-subtitle"),
            dash_table.DataTable(
                data=display_df.to_dict("records"),
                columns=[{"name": column, "id": column} for column in display_df.columns],
                page_size=min(10, len(display_df)),
                sort_action="native",
                style_table={"overflowX": "auto"},
                style_header={
                    "backgroundColor": "#17324d",
                    "color": "white",
                    "fontWeight": "700",
                    "border": "none",
                    "padding": "14px",
                },
                style_data={
                    "backgroundColor": "#fffdf8",
                    "color": "#17324d",
                    "borderBottom": "1px solid #eadfcf",
                    "padding": "12px",
                },
                style_cell={
                    "textAlign": "left",
                    "fontFamily": "DM Sans, sans-serif",
                    "fontSize": "14px",
                    "minWidth": "140px",
                    "width": "160px",
                    "maxWidth": "320px",
                    "whiteSpace": "normal",
                },
                style_data_conditional=[
                    {"if": {"row_index": "odd"}, "backgroundColor": "#f8f2e8"},
                ],
            ),
        ]
    )


def build_team_grid():
    return html.Div(
        className="team-grid",
        children=[
            html.Div(
                className="team-member",
                children=[
                    html.P(name, className="team-name"),
                    html.Span(roll_number, className="team-roll"),
                ],
            )
            for name, roll_number in TEAM_MEMBERS
        ],
    )


def build_project_guide_callout():
    return html.Div(
        className="mentor-card",
        children=[
            html.P("Guided by", className="mentor-label"),
            html.H4(PROJECT_GUIDE, className="mentor-name"),
            html.Span("Project mentor", className="mentor-note"),
        ],
    )


def build_spotlight_card(kicker, title, note, figure, tone):
    return html.Div(
        className=f"spotlight-card spotlight-{tone}",
        children=[
            html.Div(
                className="spotlight-copy",
                children=[
                    html.P(kicker, className="spotlight-kicker"),
                    html.H3(title, className="spotlight-title"),
                    html.P(note, className="spotlight-note"),
                ],
            ),
            dcc.Graph(figure=figure, config={"displayModeBar": False}, className="spotlight-graph"),
        ],
    )


def build_spotlight_cards(scope, year_key, top_n):
    revenue_col, capital_col, total_col, year_label = current_columns(year_key)
    selected = resolve_scope_totals(scope)
    total_value = selected[total_col]
    capital_share = selected[capital_col] / total_value if total_value else 0
    top_count = min(max(int(top_n), 3), 5)
    focus_label = "departments" if scope == ALL_SCOPES else "schemes"

    return [
        build_spotlight_card(
            "Fiscal trajectory",
            "Four-view movement",
            f"{scope_title(scope)} from Actual 2021-22 to {year_label}.",
            create_spotlight_trend_chart(scope),
            "navy",
        ),
        build_spotlight_card(
            "Balance split",
            f"{capital_share:.1%} capital share",
            f"Revenue-capital mix for {scope_title(scope)} in {year_label}.",
            create_spotlight_mix_chart(scope, year_key),
            "teal",
        ),
        build_spotlight_card(
            "Leadership board",
            f"Top {top_count} {focus_label}",
            f"Fast ranking view for the current fiscal lens: {year_label}.",
            create_spotlight_rank_chart(scope, year_key, top_count),
            "gold",
        ),
    ]


def build_welcome_layout():
    latest_total = OVERALL_TOTALS[YEAR_CONFIG[LATEST_YEAR_KEY]["total"]]
    latest_capital = OVERALL_TOTALS[YEAR_CONFIG[LATEST_YEAR_KEY]["capital"]]
    capital_share = latest_capital / latest_total if latest_total else 0
    latest_revenue = OVERALL_TOTALS[YEAR_CONFIG[LATEST_YEAR_KEY]["revenue"]]
    revenue_share = latest_revenue / latest_total if latest_total else 0
    actual_total = OVERALL_TOTALS[YEAR_CONFIG["actual"]["total"]]
    growth = ((latest_total - actual_total) / actual_total) if actual_total else 0
    actual_leader = DEPARTMENT_SUMMARY.nlargest(1, YEAR_CONFIG["actual"]["total"]).iloc[0]

    return html.Div(
        className="screen welcome-page",
        children=[
            html.Div(
                className="welcome-shell",
                children=[
                    html.Div(
                        className="hero-card",
                        children=[
                            html.Div("Premium Analytics Suite", className="eyebrow"),
                            html.H1("Indian Union Budget Analysis"),
                            html.P(
                                "Premium analytics for ministry allocations, scheme-level distribution, and fiscal movement from FY 2021-22 to FY 2023-24."
                            ),
                            build_meta_strip(
                                [
                                    "FY 2021-22 to FY 2023-24",
                                    f"{len(DEPARTMENT_SUMMARY)} portfolio scopes",
                                    f"{int(OVERALL_TOTALS['scheme_count'])} schemes mapped",
                                    f"{TOTAL_GRAPH_COUNT} chart views",
                                ]
                            ),
                            html.Div(
                                className="hero-actions",
                                children=[
                                    dcc.Link(
                                        html.Button("Open Dashboard", className="primary-button"),
                                        href="/login",
                                    ),
                                    html.Div(
                                        f"Latest budget envelope: {format_budget(latest_total)}",
                                        className="hero-note",
                                    ),
                                ],
                            ),
                            build_signal_band(
                                [
                                    ("Revenue mix", f"{revenue_share:.1%}"),
                                    ("Capital mix", f"{capital_share:.1%}"),
                                    ("Top 2023-24 scope", shorten_text(TOP_DEPARTMENT_ROW["ministry_department"], 26)),
                                ]
                            ),
                            html.Div(
                                className="hero-highlight-grid",
                                children=[
                                    html.Div(
                                        className="highlight-card",
                                        children=[
                                            html.P("Portfolio Coverage"),
                                            html.H3(f"{len(DEPARTMENT_SUMMARY)} scopes"),
                                            html.Span("Portfolio-level comparisons across ministries and departments"),
                                        ],
                                    ),
                                    html.Div(
                                        className="highlight-card",
                                        children=[
                                            html.P("Scheme Depth"),
                                            html.H3(f"{int(OVERALL_TOTALS['scheme_count'])} schemes"),
                                            html.Span("Scheme-level line items ready for drilldown"),
                                        ],
                                    ),
                                    html.Div(
                                        className="highlight-card",
                                        children=[
                                            html.P("Latest Budget View"),
                                            html.H3(compact_budget(latest_total)),
                                            html.Span("Budget Estimates 2023-24 across the full allocation map"),
                                        ],
                                    ),
                                    html.Div(
                                        className="highlight-card",
                                        children=[
                                            html.P("Capital Tilt"),
                                            html.H3(f"{capital_share:.1%}"),
                                            html.Span(f"Capital intensity with {growth:.1%} growth over actuals"),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    html.Div(
                        className="stats-card",
                        children=[
                            html.Div(
                                className="institution-banner",
                                children=[
                                    html.Div(
                                        className="institution-logo-shell",
                                        children=[
                                            html.Img(
                                                src="/assets/cutm-logo.jpeg",
                                                alt="Centurion University of Technology and Management logo",
                                                className="institution-logo",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="institution-copy",
                                        children=[
                                            html.P("Institution", className="institution-kicker"),
                                            html.H4("Centurion University", className="institution-name"),
                                            html.P(
                                                "Technology and Management",
                                                className="institution-subtitle",
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            html.Div("Project Team", className="eyebrow"),
                            html.H3("Core Contributors"),
                            build_team_grid(),
                            build_project_guide_callout(),
                            html.H3("Budget Signals"),
                            html.Div(
                                className="stats-list",
                                children=[
                                    html.Div(
                                        className="stats-item",
                                        children=[
                                            html.Span("01", className="stats-index"),
                                            html.Div(
                                                [
                                                    html.H4("Latest budget expands materially"),
                                                    html.P(
                                                        f"Total allocation grows by {growth:.1%} from Actual 2021-22 to Budget 2023-24."
                                                    ),
                                                ]
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="stats-item",
                                        children=[
                                            html.Span("02", className="stats-index"),
                                            html.Div(
                                                [
                                                    html.H4("Road transport leads the latest cycle"),
                                                    html.P(
                                                        f"{TOP_DEPARTMENT_ROW['ministry_department']} tops Budget 2023-24 at {format_budget(TOP_DEPARTMENT_ROW[YEAR_CONFIG[LATEST_YEAR_KEY]['total']])}."
                                                    ),
                                                ]
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="stats-item",
                                        children=[
                                            html.Span("03", className="stats-index"),
                                            html.Div(
                                                [
                                                    html.H4("Food distribution led actuals"),
                                                    html.P(
                                                        f"{actual_leader['ministry_department']} led Actual 2021-22 at {format_budget(actual_leader[YEAR_CONFIG['actual']['total']])}."
                                                    ),
                                                ]
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )


def build_login_layout():
    latest_total = OVERALL_TOTALS[YEAR_CONFIG[LATEST_YEAR_KEY]["total"]]
    latest_capital = OVERALL_TOTALS[YEAR_CONFIG[LATEST_YEAR_KEY]["capital"]]
    capital_share = latest_capital / latest_total if latest_total else 0
    latest_revenue = OVERALL_TOTALS[YEAR_CONFIG[LATEST_YEAR_KEY]["revenue"]]
    revenue_share = latest_revenue / latest_total if latest_total else 0

    return html.Div(
        className="screen login-page",
        children=[
            html.Div(
                className="login-shell",
                children=[
                    html.Div(
                        className="login-showcase",
                        children=[
                            html.Div("Secure Workspace", className="eyebrow"),
                            html.H2("Indian Union Budget Analysis"),
                            html.P(
                                "A premium dashboard for ministry, department, and scheme-level budget analysis."
                            ),
                            build_meta_strip(
                                [
                                    "4 fiscal lenses",
                                    f"{len(DEPARTMENT_SUMMARY)} scopes",
                                    f"{int(OVERALL_TOTALS['scheme_count'])} schemes",
                                    f"{TOTAL_GRAPH_COUNT} chart views",
                                ]
                            ),
                            html.Div(
                                className="showcase-points",
                                children=[
                                    html.Div("Actual, budget, revised, and latest fiscal views"),
                                    html.Div("Ministry and scheme-level allocation analysis"),
                                    html.Div(f"{TOTAL_GRAPH_COUNT} premium chart views in one workspace"),
                                ],
                            ),
                            build_signal_band(
                                [
                                    ("Latest envelope", compact_budget(latest_total)),
                                    ("Revenue share", f"{revenue_share:.1%}"),
                                    ("Capital share", f"{capital_share:.1%}"),
                                ],
                                class_name="signal-band signal-band-compact",
                            ),
                            html.Div(
                                className="showcase-metrics",
                                children=[
                                    html.Div(
                                        className="mini-stat",
                                        children=[
                                            html.P("Top allocation"),
                                            html.H4(shorten_text(TOP_DEPARTMENT_ROW["ministry_department"], 26)),
                                        ],
                                    ),
                                    html.Div(
                                        className="mini-stat",
                                        children=[
                                            html.P("Capital share"),
                                            html.H4(f"{capital_share:.1%}"),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    html.Div(
                        className="login-panel",
                        children=[
                            html.Div(
                                className="panel-header",
                                children=[
                                    html.Div(
                                        [
                                            html.Div("Admin Access", className="eyebrow"),
                                            html.H3("Sign in"),
                                            html.P(
                                                "Secure access to the dashboard.",
                                                className="panel-note",
                                            ),
                                        ]
                                    ),
                                    html.Div("Secure Session", className="security-pill"),
                                ],
                            ),
                            html.Div(
                                className="login-guidance",
                                children=[
                                    html.Div("Clear entry fields", className="guide-chip"),
                                    html.P(
                                        "Enter your full admin ID and password. Use Show whenever you want to verify the password before opening the dashboard."
                                    ),
                                ],
                            ),
                            html.Div(
                                className="input-block",
                                children=[
                                    html.Div(
                                        className="field-row",
                                        children=[
                                            html.Label("Username", htmlFor="uname", className="field-label"),
                                        ],
                                    ),
                                    html.Div(
                                        className="input-shell",
                                        children=[
                                            html.Span("ID", className="input-prefix"),
                                            dcc.Input(
                                                id="uname",
                                                type="text",
                                                placeholder="Enter your username",
                                                className="app-input app-input-inline",
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            html.Div(
                                className="input-block",
                                children=[
                                    html.Div(
                                        className="field-row",
                                        children=[
                                            html.Label("Password", htmlFor="pwd", className="field-label"),
                                            html.Button(
                                                "Show",
                                                id="toggle-password-btn",
                                                n_clicks=0,
                                                className="inline-action",
                                                type="button",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="input-shell",
                                        children=[
                                            html.Span("KEY", className="input-prefix"),
                                            dcc.Input(
                                                id="pwd",
                                                type="password",
                                                placeholder="Enter your password",
                                                className="app-input app-input-inline",
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            html.Button("Enter Dashboard", id="login-btn", n_clicks=0, className="primary-button full-width"),
                            html.Div(id="login-err", className="error-text"),
                            html.Div(
                                className="panel-footer",
                                children=[
                                    dcc.Link("Return to home", href="/", className="back-link"),
                                    html.Div("Protected analytics layer", className="footer-chip"),
                                ],
                            ),
                        ],
                    ),
                ],
            )
        ],
    )


def build_dashboard_layout():
    latest_total = OVERALL_TOTALS[YEAR_CONFIG[LATEST_YEAR_KEY]["total"]]
    actual_total = OVERALL_TOTALS[YEAR_CONFIG["actual"]["total"]]
    revised_total = OVERALL_TOTALS[YEAR_CONFIG["revised22"]["total"]]
    latest_capital = OVERALL_TOTALS[YEAR_CONFIG[LATEST_YEAR_KEY]["capital"]]
    latest_revenue = OVERALL_TOTALS[YEAR_CONFIG[LATEST_YEAR_KEY]["revenue"]]
    capital_share = latest_capital / latest_total if latest_total else 0
    revenue_share = latest_revenue / latest_total if latest_total else 0
    growth = ((latest_total - actual_total) / actual_total) if actual_total else 0
    latest_change = latest_total - revised_total

    return html.Div(
        className="screen dashboard-page",
        children=[
            html.Div(
                className="dashboard-shell",
                children=[
                    html.Div(
                        className="dashboard-header",
                        children=[
                            html.Div(
                                className="brand-block",
                                children=[
                                    html.Div("Premium Analytics Suite", className="eyebrow"),
                                    html.H1(
                                        "Indian Union Budget Analysis",
                                        style={
                                            "color": "#16283d",
                                            "opacity": 1,
                                            "textShadow": "0 1px 0 rgba(255, 255, 255, 0.35)",
                                        },
                                    ),
                                    html.P(
                                        "A premium dashboard for reading allocation concentration, capital-revenue balance, and multi-year movement across the Indian Union Budget."
                                    ),
                                    build_meta_strip(
                                        [
                                            "FY 2021-22 to FY 2023-24",
                                            f"Latest envelope {compact_budget(latest_total)}",
                                            f"Capital share {capital_share:.1%}",
                                            f"{TOTAL_GRAPH_COUNT} chart views",
                                        ]
                                    ),
                                    build_signal_band(
                                        [
                                            ("Latest lens", YEAR_CONFIG[LATEST_YEAR_KEY]["label"]),
                                            ("Revenue share", f"{revenue_share:.1%}"),
                                            ("Capital share", f"{capital_share:.1%}"),
                                            ("Lead scope", shorten_text(TOP_DEPARTMENT_ROW["ministry_department"], 24)),
                                        ],
                                        class_name="signal-band signal-band-compact",
                                    ),
                                    html.Div(
                                        "Use the controls to refresh cards, charts, and tables instantly.",
                                        className="dashboard-note",
                                    ),
                                ],
                            ),
                            html.Div(
                                className="header-actions",
                                children=[
                                    html.Div(
                                        className="showcase-metrics",
                                        children=[
                                            html.Div(
                                                className="mini-stat",
                                                children=[
                                                    html.P("Scopes"),
                                                    html.H4(str(len(DEPARTMENT_SUMMARY))),
                                                ],
                                            ),
                                            html.Div(
                                                className="mini-stat",
                                                children=[
                                                    html.P("Schemes"),
                                                    html.H4(str(int(OVERALL_TOTALS["scheme_count"]))),
                                                ],
                                            ),
                                            html.Div(
                                                className="mini-stat",
                                                children=[
                                                    html.P("Growth"),
                                                    html.H4(f"{growth:.1%}"),
                                                ],
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="header-story-card",
                                        children=[
                                            html.P("Command Deck", className="story-kicker"),
                                            html.H3("Budget pulse"),
                                            html.Div(
                                                className="story-row",
                                                children=[
                                                    html.Span("Latest 2023-24 envelope"),
                                                    html.Strong(compact_budget(latest_total)),
                                                ],
                                            ),
                                            html.Div(
                                                className="story-row",
                                                children=[
                                                    html.Span("Change vs revised 2022-23"),
                                                    html.Strong(
                                                        compact_budget(abs(latest_change))
                                                        if latest_change >= 0
                                                        else f"-{compact_budget(abs(latest_change))}"
                                                    ),
                                                ],
                                            ),
                                            html.Div(
                                                className="story-progress",
                                                children=[
                                                    html.Div(
                                                        className="story-progress-head",
                                                        children=[
                                                            html.Span("Revenue share"),
                                                            html.Strong(f"{revenue_share:.1%}"),
                                                        ],
                                                    ),
                                                    html.Div(
                                                        className="story-bar",
                                                        children=[
                                                            html.Span(
                                                                className="story-bar-fill story-bar-revenue",
                                                                style={"width": f"{revenue_share * 100:.1f}%"},
                                                            )
                                                        ],
                                                    ),
                                                ],
                                            ),
                                            html.Div(
                                                className="story-progress",
                                                children=[
                                                    html.Div(
                                                        className="story-progress-head",
                                                        children=[
                                                            html.Span("Capital share"),
                                                            html.Strong(f"{capital_share:.1%}"),
                                                        ],
                                                    ),
                                                    html.Div(
                                                        className="story-bar",
                                                        children=[
                                                            html.Span(
                                                                className="story-bar-fill story-bar-capital",
                                                                style={"width": f"{capital_share * 100:.1f}%"},
                                                            )
                                                        ],
                                                    ),
                                                ],
                                            ),
                                            html.Div(
                                                className="story-chip-row",
                                                children=[
                                                    html.Span(YEAR_CONFIG[LATEST_YEAR_KEY]["label"], className="story-chip"),
                                                    html.Span(shorten_text(TOP_DEPARTMENT_ROW["ministry_department"], 24), className="story-chip"),
                                                ],
                                            ),
                                        ],
                                    ),
                                    html.Button("Logout", id="logout-btn", className="ghost-button"),
                                ],
                            ),
                        ],
                    ),
                    html.Div(
                        className="filter-panel",
                        children=[
                            html.Div(
                                className="filter-card filter-card-wide",
                                children=[
                                    html.P("Portfolio", className="filter-label"),
                                    dcc.Dropdown(
                                        id="scope-filter",
                                        options=SCOPE_OPTIONS,
                                        value=ALL_SCOPES,
                                        clearable=False,
                                    ),
                                ],
                            ),
                            html.Div(
                                className="filter-card",
                                children=[
                                    html.P("Fiscal Lens", className="filter-label"),
                                    dcc.RadioItems(
                                        id="year-filter",
                                        options=[
                                            {"label": YEAR_CONFIG[key]["label"], "value": key}
                                            for key in YEAR_ORDER
                                        ],
                                        value=LATEST_YEAR_KEY,
                                        className="metric-radio",
                                        inputClassName="metric-radio-input",
                                        labelClassName="metric-radio-label",
                                    ),
                                ],
                            ),
                            html.Div(
                                className="filter-card",
                                children=[
                                    html.P("Focus Count", className="filter-label"),
                                    dcc.Slider(
                                        id="top-n-slider",
                                        min=5,
                                        max=15,
                                        step=1,
                                        value=8,
                                        marks={value: str(value) for value in [5, 8, 10, 12, 15]},
                                    ),
                                ],
                            ),
                        ],
                    ),
                    html.Div(
                        className="dashboard-section-head",
                        children=[
                            html.Div(
                                [
                                    html.P("Live Snapshot", className="section-kicker"),
                                    html.H2("Executive spotlight"),
                                    html.P(
                                        "Three always-on graphs update with every filter so the key budget story stays visible before you dive into the full chart studio.",
                                        className="section-note",
                                    ),
                                ]
                            ),
                            html.Div(f"{SPOTLIGHT_GRAPH_COUNT} quick graphs", className="section-chip"),
                        ],
                    ),
                    html.Div(id="dashboard-spotlight", className="spotlight-grid"),
                    html.Div(
                        className="dashboard-section-head dashboard-section-head-tight",
                        children=[
                            html.Div(
                                [
                                    html.P("Performance Cards", className="section-kicker"),
                                    html.H2("Scope and allocation summary"),
                                    html.P(
                                        "These KPI cards adapt to the selected ministry, fiscal lens, and focus count so the main story stays readable before you inspect individual charts.",
                                        className="section-note",
                                    ),
                                ]
                            ),
                            html.Div(f"{len(MATPLOTLIB_OPTIONS) + len(PLOTLY_OPTIONS) + len(SEABORN_OPTIONS)} selectable charts", className="section-chip"),
                        ],
                    ),
                    html.Div(id="kpi-grid", className="kpi-grid"),
                    html.Div(
                        className="viz-grid",
                        children=[
                            html.Div(
                                className="viz-card",
                                children=[
                                    html.Div(
                                        className="viz-head",
                                        children=[
                                            html.Div(
                                                [
                                                    html.H3("Allocation Studio"),
                                                    html.P("Composition and ranked allocation views"),
                                                ]
                                            ),
                                            dcc.Dropdown(
                                                id="mpl-view",
                                                options=MATPLOTLIB_OPTIONS,
                                                value="pie",
                                                clearable=False,
                                                className="view-dropdown",
                                            ),
                                        ],
                                    ),
                                    html.Div(id="matplotlib-output"),
                                ],
                            ),
                            html.Div(
                                className="viz-card",
                                children=[
                                    html.Div(
                                        className="viz-head",
                                        children=[
                                            html.Div(
                                                [
                                                    html.H3("Concentration Lens"),
                                                    html.P("Interactive concentration and balance views"),
                                                ]
                                            ),
                                            dcc.Dropdown(
                                                id="plotly-view",
                                                options=PLOTLY_OPTIONS,
                                                value="funnel",
                                                clearable=False,
                                                className="view-dropdown",
                                            ),
                                        ],
                                    ),
                                    html.Div(id="plotly-output"),
                                ],
                            ),
                            html.Div(
                                className="viz-card",
                                children=[
                                    html.Div(
                                        className="viz-head",
                                        children=[
                                            html.Div(
                                                [
                                                    html.H3("Distribution Lab"),
                                                    html.P("Spread and outlier analysis across fiscal views"),
                                                ]
                                            ),
                                            dcc.Dropdown(
                                                id="seaborn-view",
                                                options=SEABORN_OPTIONS,
                                                value="box",
                                                clearable=False,
                                                className="view-dropdown",
                                            ),
                                        ],
                                    ),
                                    html.Div(id="seaborn-output"),
                                ],
                            ),
                        ],
                    ),
                    html.Div(
                        className="table-card",
                        children=[
                            html.Div(
                                className="viz-head",
                                children=[
                                    html.Div(
                                        [
                                            html.H3("Data Snapshot"),
                                            html.P("Ranked table for the current portfolio selection"),
                                        ]
                                    )
                                ],
                            ),
                            html.Div(id="table-output"),
                        ],
                    ),
                ],
            )
        ],
    )


welcome_layout = build_welcome_layout()
login_layout = build_login_layout()
dashboard_layout = build_dashboard_layout()


app = Dash(
    "indian_union_budget_dash",
    suppress_callback_exceptions=True,
    assets_folder=str(BASE_DIR / "assets"),
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
app.title = "Indian Union Budget Analysis"

app.layout = html.Div(
    [
        dcc.Location(id="url", refresh=False),
        dcc.Store(id="auth-store", storage_type="session", data={"authenticated": False}),
        html.Div(id="page-content"),
    ]
)
app.validation_layout = html.Div([app.layout, welcome_layout, login_layout, dashboard_layout])


@app.callback(Output("page-content", "children"), Input("url", "pathname"), Input("auth-store", "data"))
def display_page(pathname, auth_data):
    is_authenticated = bool(auth_data and auth_data.get("authenticated"))

    if pathname == "/login":
        return login_layout

    if pathname in {"/home", "/dashboard"}:
        return dashboard_layout if is_authenticated else login_layout

    return welcome_layout


@app.callback(
    Output("auth-store", "data"),
    Output("url", "pathname"),
    Output("login-err", "children"),
    Input("login-btn", "n_clicks"),
    Input("uname", "n_submit"),
    Input("pwd", "n_submit"),
    State("uname", "value"),
    State("pwd", "value"),
    prevent_initial_call=True,
)
def login_auth(_, __, ___, username, password):
    entered_user = (username or "").strip()
    entered_password = (password or "").strip()

    if not entered_user or not entered_password:
        return no_update, no_update, "Enter both username and password."

    if entered_user == VALID_USERNAME and entered_password == VALID_PASSWORD:
        return {"authenticated": True, "username": entered_user}, "/home", ""

    return no_update, no_update, "Invalid username or password."


@app.callback(
    Output("login-err", "children", allow_duplicate=True),
    Input("uname", "value"),
    Input("pwd", "value"),
    prevent_initial_call=True,
)
def clear_login_error(_, __):
    return ""


@app.callback(
    Output("pwd", "type"),
    Output("toggle-password-btn", "children"),
    Input("toggle-password-btn", "n_clicks"),
)
def toggle_password_visibility(n_clicks):
    is_visible = bool(n_clicks and n_clicks % 2)
    if is_visible:
        return "text", "Hide"
    return "password", "Show"


@app.callback(
    Output("auth-store", "data", allow_duplicate=True),
    Output("url", "pathname", allow_duplicate=True),
    Input("logout-btn", "n_clicks"),
    prevent_initial_call=True,
)
def logout(_):
    return {"authenticated": False}, "/login"


@app.callback(
    Output("dashboard-spotlight", "children"),
    Input("scope-filter", "value"),
    Input("year-filter", "value"),
    Input("top-n-slider", "value"),
)
def update_dashboard_spotlight(scope, year_key, top_n):
    return build_spotlight_cards(scope, year_key, top_n)


@app.callback(
    Output("kpi-grid", "children"),
    Input("scope-filter", "value"),
    Input("year-filter", "value"),
)
def update_kpis(scope, year_key):
    return build_kpi_cards(scope, year_key)


@app.callback(
    Output("matplotlib-output", "children"),
    Input("mpl-view", "value"),
    Input("scope-filter", "value"),
    Input("year-filter", "value"),
    Input("top-n-slider", "value"),
)
def update_matplotlib_panel(view, scope, year_key, top_n):
    if view == "pie":
        image_src = create_allocation_mix_pie(scope, year_key)
    elif view == "stem":
        image_src = create_stem_plot(scope, year_key, top_n)
    elif view == "line":
        image_src = create_fiscal_trend_line(scope)
    elif view == "area":
        image_src = create_area_trend_chart(scope)
    elif view == "sharebar":
        image_src = create_share_comparison_chart(scope)
    elif view == "delta":
        image_src = create_growth_delta_chart(scope)
    elif view == "lollipop":
        image_src = create_lollipop_chart(scope, year_key, top_n)
    else:
        image_src = create_stacked_mix_bar(scope)
    return html.Div(
        className="viz-body",
        children=[
            html.Div(
                className="image-wrap",
                children=[html.Img(src=image_src, className="viz-image", alt="Matplotlib budget chart")],
            ),
            matplotlib_insights(view, scope, year_key, top_n),
        ],
    )


@app.callback(
    Output("plotly-output", "children"),
    Input("plotly-view", "value"),
    Input("scope-filter", "value"),
    Input("year-filter", "value"),
    Input("top-n-slider", "value"),
)
def update_plotly_panel(view, scope, year_key, top_n):
    if view == "funnel":
        figure = create_funnel_chart(scope, year_key, top_n)
    elif view == "scatter":
        figure = create_scatter_chart(scope, year_key)
    elif view == "bar":
        figure = create_plotly_rank_bar(scope, year_key, top_n)
    elif view == "sunburst":
        figure = create_sunburst_chart(scope, year_key, top_n)
    elif view == "trend":
        figure = create_plotly_trend_chart(scope)
    elif view == "waterfall":
        figure = create_waterfall_chart(scope)
    elif view == "polar":
        figure = create_share_polar_chart(scope)
    else:
        figure = create_treemap_chart(scope, year_key, top_n)
    return html.Div(
        className="viz-body",
        children=[
            html.Div(
                className="graph-wrap",
                children=[dcc.Graph(figure=figure, config={"displayModeBar": False})],
            ),
            plotly_insights(view, scope, year_key, top_n),
        ],
    )


@app.callback(
    Output("seaborn-output", "children"),
    Input("seaborn-view", "value"),
    Input("scope-filter", "value"),
    Input("year-filter", "value"),
    Input("top-n-slider", "value"),
)
def update_seaborn_panel(view, scope, year_key, top_n):
    if view == "box":
        image_src = create_boxplot(scope)
    elif view == "hist":
        image_src = create_histplot(scope, year_key)
    elif view == "heatmap":
        image_src = create_heatmap(scope, top_n)
    elif view == "strip":
        image_src = create_stripplot(scope)
    elif view == "point":
        image_src = create_pointplot(scope)
    elif view == "swarm":
        image_src = create_swarmplot(scope, year_key)
    elif view == "ecdf":
        image_src = create_ecdf_plot(scope)
    else:
        image_src = create_violinplot(scope)
    return html.Div(
        className="viz-body",
        children=[
            html.Div(
                className="image-wrap",
                children=[html.Img(src=image_src, className="viz-image", alt="Seaborn budget chart")],
            ),
            seaborn_insights(view, scope, year_key, top_n),
        ],
    )


@app.callback(
    Output("table-output", "children"),
    Input("scope-filter", "value"),
    Input("year-filter", "value"),
    Input("top-n-slider", "value"),
)
def update_table(scope, year_key, top_n):
    return build_table(scope, year_key, top_n)

if __name__ == "__main__":
    app.run(debug=True, port=get_available_port())
