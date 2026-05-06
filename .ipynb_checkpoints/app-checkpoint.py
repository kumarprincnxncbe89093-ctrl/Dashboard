import base64
import io
import os
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
MPL_CACHE_DIR = BASE_DIR / ".cache" / "matplotlib"
MPL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE_DIR))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import plotly.express as px
import seaborn as sns
from dash import Dash, Input, Output, State, dash_table, dcc, html, no_update


DATA_PATH = BASE_DIR / "data" / "MRFS_1_Union_Budget.csv"
ALL_MINISTRIES = "__all__"
VALID_USERNAME = os.getenv("DASH_ADMIN_USER", "admin")
VALID_PASSWORD = os.getenv("DASH_ADMIN_PASSWORD", "budget2024")

METRIC_LABELS = {
    "total": "Total Budget",
    "revenue": "Revenue Budget",
    "capital": "Capital Budget",
}

PLOTLY_SCALE = ["#f4d58d", "#d98952", "#c04b37", "#0f4c5c"]
CARD_COLORS = {
    "revenue": "#0f766e",
    "capital": "#f59e0b",
    "highlight": "#b91c1c",
    "neutral": "#1d4ed8",
}


def clean_text(value):
    text = "" if pd.isna(value) else str(value)
    text = text.replace("\xa0", " ")
    return " ".join(text.split())


def load_budget_data(path):
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")

    df = pd.read_csv(path, encoding="latin1")
    df.columns = ["ministry", "demand", "revenue", "capital", "total"]

    for column in ["ministry", "demand"]:
        df[column] = df[column].map(clean_text)

    for column in ["revenue", "capital", "total"]:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0)

    df["record_type"] = "Detail"
    df.loc[df["demand"].eq("Total"), "record_type"] = "Ministry Total"
    df.loc[df["ministry"].eq("Grand Total"), "record_type"] = "Grand Total"
    df["capital_share"] = df["capital"].div(df["total"]).fillna(0.0)
    df["revenue_share"] = df["revenue"].div(df["total"]).fillna(0.0)
    return df


def format_budget(amount):
    if amount >= 100000:
        return f"Rs. {amount / 100000:,.2f} lakh crore"
    return f"Rs. {amount:,.2f} crore"


def metric_title(metric):
    return METRIC_LABELS.get(metric, "Budget")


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


BUDGET_DF = load_budget_data(DATA_PATH)
MINISTRY_TOTALS = BUDGET_DF[
    (BUDGET_DF["record_type"].eq("Ministry Total")) & (~BUDGET_DF["ministry"].eq("Grand Total"))
].copy()
DEPARTMENT_DF = BUDGET_DF[BUDGET_DF["record_type"].eq("Detail")].copy()
GRAND_TOTAL_ROW = BUDGET_DF[BUDGET_DF["record_type"].eq("Grand Total")].iloc[0]
TOP_MINISTRY_ROW = MINISTRY_TOTALS.nlargest(1, "total").iloc[0]
DEFAULT_MINISTRY = TOP_MINISTRY_ROW["ministry"]
MINISTRY_OPTIONS = [{"label": "All Ministries", "value": ALL_MINISTRIES}] + [
    {"label": ministry, "value": ministry}
    for ministry in sorted(MINISTRY_TOTALS["ministry"].unique())
]


def resolve_ministry_row(ministry):
    if ministry and ministry != ALL_MINISTRIES:
        match = MINISTRY_TOTALS[MINISTRY_TOTALS["ministry"].eq(ministry)]
        if not match.empty:
            return match.iloc[0]
    return GRAND_TOTAL_ROW


def create_stat_card(label, value, note, accent):
    return html.Div(
        className=f"kpi-card accent-{accent}",
        children=[
            html.P(label, className="kpi-label"),
            html.H3(value, className="kpi-value"),
            html.P(note, className="kpi-note"),
        ],
    )


def build_kpi_cards(ministry):
    if ministry == ALL_MINISTRIES:
        return [
            create_stat_card(
                "Total Budget Envelope",
                format_budget(GRAND_TOTAL_ROW["total"]),
                "Combined allocation across all ministries",
                "neutral",
            ),
            create_stat_card(
                "Revenue Allocation",
                format_budget(GRAND_TOTAL_ROW["revenue"]),
                f"{GRAND_TOTAL_ROW['revenue_share']:.1%} of the union budget",
                "revenue",
            ),
            create_stat_card(
                "Capital Allocation",
                format_budget(GRAND_TOTAL_ROW["capital"]),
                f"{GRAND_TOTAL_ROW['capital_share']:.1%} of the union budget",
                "capital",
            ),
            create_stat_card(
                "Largest Ministry",
                TOP_MINISTRY_ROW["ministry"],
                f"{format_budget(TOP_MINISTRY_ROW['total'])} allocated",
                "highlight",
            ),
        ]

    selected = resolve_ministry_row(ministry)
    department_count = DEPARTMENT_DF[DEPARTMENT_DF["ministry"].eq(ministry)].shape[0]

    return [
        create_stat_card(
            "Selected Ministry",
            ministry,
            f"{department_count} department rows available",
            "neutral",
        ),
        create_stat_card(
            "Total Budget",
            format_budget(selected["total"]),
            "Budget Estimates 2023-2024",
            "highlight",
        ),
        create_stat_card(
            "Revenue Budget",
            format_budget(selected["revenue"]),
            f"{selected['revenue_share']:.1%} of ministry allocation",
            "revenue",
        ),
        create_stat_card(
            "Capital Budget",
            format_budget(selected["capital"]),
            f"{selected['capital_share']:.1%} of ministry allocation",
            "capital",
        ),
    ]


def create_ranking_figure(ministry, metric, top_n):
    if ministry == ALL_MINISTRIES:
        chart_df = MINISTRY_TOTALS.nlargest(top_n, metric).sort_values(metric)
        label_column = "ministry"
        title = f"Top {top_n} Ministries by {metric_title(metric)}"
    else:
        scoped_df = DEPARTMENT_DF[DEPARTMENT_DF["ministry"].eq(ministry)]
        chart_df = scoped_df.nlargest(top_n, metric).sort_values(metric)
        label_column = "demand"
        title = f"Top Departments in {ministry}"

    fig = px.bar(
        chart_df,
        x=metric,
        y=label_column,
        orientation="h",
        color=metric,
        color_continuous_scale=PLOTLY_SCALE,
        text=chart_df[metric].map(lambda value: f"Rs. {value:,.0f} Cr"),
    )
    fig.update_traces(
        textposition="outside",
        marker_line_width=1,
        marker_line_color="rgba(255,255,255,0.6)",
        hovertemplate="<b>%{y}</b><br>Amount: Rs. %{x:,.2f} Cr<extra></extra>",
    )
    fig.update_layout(
        title=title,
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False,
        margin={"l": 10, "r": 30, "t": 65, "b": 20},
        xaxis_title="Budget estimate (Rs. crore)",
        yaxis_title="",
        height=440,
    )
    return fig


def create_treemap_figure(ministry, metric):
    if ministry == ALL_MINISTRIES:
        chart_df = DEPARTMENT_DF.copy()
        chart_df["portfolio"] = "Union Budget"
        path = ["portfolio", "ministry", "demand"]
        title = f"Department Allocation Map by {metric_title(metric)}"
    else:
        chart_df = DEPARTMENT_DF[DEPARTMENT_DF["ministry"].eq(ministry)].copy()
        chart_df["portfolio"] = ministry
        path = ["portfolio", "demand"]
        title = f"Demand Structure for {ministry}"

    fig = px.treemap(
        chart_df,
        path=path,
        values=metric,
        color=metric,
        color_continuous_scale=PLOTLY_SCALE,
        custom_data=["revenue", "capital", "total"],
    )
    fig.update_traces(
        root_color="rgba(0,0,0,0)",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Revenue: Rs. %{customdata[0]:,.2f} Cr<br>"
            "Capital: Rs. %{customdata[1]:,.2f} Cr<br>"
            "Total: Rs. %{customdata[2]:,.2f} Cr<extra></extra>"
        ),
    )
    fig.update_layout(
        title=title,
        title_font={"family": "Space Grotesk", "size": 21},
        font={"family": "DM Sans", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        margin={"l": 0, "r": 0, "t": 65, "b": 0},
        coloraxis_showscale=False,
        height=440,
    )
    return fig


def create_budget_donut(ministry):
    selected = resolve_ministry_row(ministry)
    title_scope = "All Ministries" if ministry == ALL_MINISTRIES else ministry

    fig, ax = plt.subplots(figsize=(7, 5.8))
    fig.patch.set_facecolor("#fffdf8")

    wedges, _, autotexts = ax.pie(
        [selected["revenue"], selected["capital"]],
        labels=["Revenue", "Capital"],
        autopct="%1.1f%%",
        startangle=90,
        colors=[CARD_COLORS["revenue"], CARD_COLORS["capital"]],
        wedgeprops={"width": 0.34, "edgecolor": "#fffdf8", "linewidth": 3},
        textprops={"color": "#17324d", "fontweight": "bold", "fontsize": 11},
    )
    for auto_text in autotexts:
        auto_text.set_color("#17324d")
        auto_text.set_fontsize(11)

    ax.text(
        0,
        0,
        format_budget(selected["total"]),
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#17324d",
    )
    ax.set_title(
        f"Revenue vs Capital Mix: {title_scope}",
        fontsize=17,
        fontweight="bold",
        color="#17324d",
        pad=18,
    )
    return fig_to_uri(fig)


def create_capital_share_chart(ministry, top_n):
    peer_df = MINISTRY_TOTALS.nlargest(max(top_n, 8), "total")[["ministry", "capital_share"]].copy()
    if ministry != ALL_MINISTRIES:
        selected = MINISTRY_TOTALS[MINISTRY_TOTALS["ministry"].eq(ministry)][["ministry", "capital_share"]]
        peer_df = pd.concat([peer_df, selected], ignore_index=True)
    peer_df = peer_df.drop_duplicates("ministry").sort_values("capital_share")

    highlight_target = ministry if ministry != ALL_MINISTRIES else peer_df.iloc[-1]["ministry"]
    colors = ["#d9cfc2"] * len(peer_df)
    highlight_index = peer_df.index[peer_df["ministry"].eq(highlight_target)]
    if len(highlight_index):
        colors[peer_df.index.get_loc(highlight_index[0])] = "#b74818"

    fig, ax = plt.subplots(figsize=(8.2, 6.2))
    fig.patch.set_facecolor("#fffdf8")
    ax.barh(peer_df["ministry"], peer_df["capital_share"] * 100, color=colors)
    ax.set_title(
        "Capital Share Comparison",
        fontsize=17,
        fontweight="bold",
        color="#17324d",
        pad=18,
    )
    ax.set_xlabel("Capital share (%)", color="#17324d")
    ax.set_ylabel("")
    ax.grid(axis="x", linestyle="--", alpha=0.25)
    ax.set_axisbelow(True)

    for index, value in enumerate(peer_df["capital_share"] * 100):
        ax.text(value + 0.8, index, f"{value:.1f}%", va="center", fontsize=10, color="#17324d")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#d9cfc2")
    ax.spines["bottom"].set_color("#d9cfc2")
    return fig_to_uri(fig)


def create_distribution_histplot(metric, ministry):
    fig, ax = plt.subplots(figsize=(8.2, 5.8))
    fig.patch.set_facecolor("#fffdf8")
    sns.histplot(MINISTRY_TOTALS[metric], bins=16, kde=True, color="#0f4c5c", ax=ax)

    if ministry != ALL_MINISTRIES:
        selected_value = resolve_ministry_row(ministry)[metric]
        ax.axvline(selected_value, color="#b74818", linestyle="--", linewidth=2.5, label=ministry)
        ax.legend(frameon=False, loc="upper right")

    ax.set_xscale("log")
    ax.set_title(
        f"Distribution of {metric_title(metric)} Across Ministries",
        fontsize=17,
        fontweight="bold",
        color="#17324d",
        pad=18,
    )
    ax.set_xlabel(f"{metric_title(metric)} (log scale, Rs. crore)", color="#17324d")
    ax.set_ylabel("Number of ministries", color="#17324d")
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig_to_uri(fig)


def create_share_boxplot(ministry):
    share_df = MINISTRY_TOTALS.melt(
        id_vars=["ministry"],
        value_vars=["revenue_share", "capital_share"],
        var_name="component",
        value_name="share",
    )
    share_df["component"] = share_df["component"].map(
        {"revenue_share": "Revenue Share", "capital_share": "Capital Share"}
    )

    fig, ax = plt.subplots(figsize=(7.5, 5.8))
    fig.patch.set_facecolor("#fffdf8")
    sns.boxplot(
        data=share_df,
        x="component",
        y="share",
        palette=["#0f766e", "#f59e0b"],
        width=0.55,
        ax=ax,
    )
    sns.stripplot(
        data=share_df.sample(min(24, len(share_df)), random_state=42),
        x="component",
        y="share",
        color="#17324d",
        alpha=0.25,
        jitter=0.18,
        ax=ax,
    )

    if ministry != ALL_MINISTRIES:
        highlight_df = share_df[share_df["ministry"].eq(ministry)]
        sns.stripplot(
            data=highlight_df,
            x="component",
            y="share",
            color="#b74818",
            marker="D",
            size=9,
            ax=ax,
        )

    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
    ax.set_title(
        "How Ministries Split Revenue and Capital",
        fontsize=17,
        fontweight="bold",
        color="#17324d",
        pad=18,
    )
    ax.set_xlabel("")
    ax.set_ylabel("Share of ministry budget", color="#17324d")
    ax.grid(axis="y", linestyle="--", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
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


def plotly_insights(view, ministry, metric, top_n):
    if view == "ranking":
        if ministry == ALL_MINISTRIES:
            chart_df = MINISTRY_TOTALS.nlargest(top_n, metric)
            leader = chart_df.iloc[0]
            share = chart_df[metric].sum() / GRAND_TOTAL_ROW[metric]
            lines = [
                f"{leader['ministry']} leads this view with {format_budget(leader[metric])}.",
                f"The top {top_n} ministries shown here account for {share:.1%} of the selected metric.",
                f"Use the ministry filter to switch from ministry-level ranking to department-level drilldown.",
                f"Metric mode is set to {metric_title(metric)}, so every bar updates instantly with the same scale.",
            ]
            return insight_panel("Ranking Highlights", lines)

        chart_df = DEPARTMENT_DF[DEPARTMENT_DF["ministry"].eq(ministry)].nlargest(top_n, metric)
        leader = chart_df.iloc[0]
        lines = [
            f"{leader['demand']} is the largest line item inside {ministry}, at {format_budget(leader[metric])}.",
            f"{len(chart_df)} department rows are shown in this ranking view.",
            f"Switch the metric to compare whether the ministry leans more toward revenue or capital spending.",
            "This drilldown is useful for identifying which demand heads drive the ministry's budget profile.",
        ]
        return insight_panel("Department Highlights", lines)

    if ministry == ALL_MINISTRIES:
        leader = DEPARTMENT_DF.nlargest(1, metric).iloc[0]
        lines = [
            f"The largest department tile is {leader['demand']} under {leader['ministry']}.",
            "Each rectangle represents a department, so larger blocks indicate heavier allocation concentration.",
            "Use the ministry dropdown to isolate one ministry and inspect its internal demand structure.",
            f"Color intensity also follows {metric_title(metric).lower()}, making high-value areas easier to spot.",
        ]
        return insight_panel("Treemap Reading Guide", lines)

    scoped_df = DEPARTMENT_DF[DEPARTMENT_DF["ministry"].eq(ministry)].nlargest(1, metric)
    leader = scoped_df.iloc[0]
    lines = [
        f"{leader['demand']} is the most prominent block in {ministry}.",
        "Treemap size shows relative share of the ministry's total demand allocation.",
        f"Use {metric_title(metric).lower()} mode to see how the ministry's composition changes between revenue and capital.",
        "This view is especially helpful for spotting whether the budget is concentrated or broadly distributed.",
    ]
    return insight_panel("Treemap Reading Guide", lines)


def matplotlib_insights(view, ministry):
    selected = resolve_ministry_row(ministry)
    scope_name = "the full union budget" if ministry == ALL_MINISTRIES else ministry

    if view == "composition":
        lines = [
            f"{scope_name} allocates {selected['revenue_share']:.1%} to revenue and {selected['capital_share']:.1%} to capital spending.",
            "The donut view makes the broad spending split easy to compare at a glance.",
            "Use the ministry filter to see which ministries are heavily operations-driven versus investment-driven.",
            f"Total allocation for this scope is {format_budget(selected['total'])}.",
        ]
        return insight_panel("Budget Mix", lines)

    highlighted = resolve_ministry_row(ministry if ministry != ALL_MINISTRIES else DEFAULT_MINISTRY)
    lines = [
        f"{highlighted['ministry']} is highlighted so you can compare its capital intensity with major peers.",
        "Higher percentages indicate a stronger tilt toward infrastructure and long-term asset creation.",
        "Railways and transport-heavy ministries usually stand out in this comparison.",
        "This chart is useful for comparing spending style, not just spending size.",
    ]
    return insight_panel("Capital Share", lines)


def seaborn_insights(view, ministry, metric):
    if view == "distribution":
        lines = [
            f"This chart uses log scale to show the spread of {metric_title(metric).lower()} across ministries without letting one outlier dominate.",
            f"{TOP_MINISTRY_ROW['ministry']} sits far above most other ministries, which is why the distribution is highly skewed.",
            "A dashed line appears when you choose one ministry, making it easier to see where it sits in the national spread.",
            "Use this when you want context on whether a ministry is unusually large, mid-range, or small.",
        ]
        return insight_panel("Distribution Context", lines)

    scope_line = (
        f"{ministry} is overlaid as a highlighted marker."
        if ministry != ALL_MINISTRIES
        else "All ministries are summarized together in the boxplot."
    )
    lines = [
        "The boxplot summarizes how ministries typically divide revenue and capital shares.",
        scope_line,
        "The box shows the middle 50 percent of ministries, while the dots reveal spread and outliers.",
        "This is a clean way to compare spending behavior without total size overwhelming the picture.",
    ]
    return insight_panel("Share Distribution", lines)


def build_table(ministry, metric):
    if ministry == ALL_MINISTRIES:
        table_df = MINISTRY_TOTALS.sort_values(metric, ascending=False).head(12).copy()
        table_df = table_df.rename(columns={"ministry": "Ministry"})
        label = "Ministry"
        subtitle = "Top ministries snapshot"
    else:
        table_df = DEPARTMENT_DF[DEPARTMENT_DF["ministry"].eq(ministry)].sort_values(metric, ascending=False).copy()
        table_df = table_df.rename(columns={"demand": "Demand"})
        label = "Demand"
        subtitle = f"Department lines inside {ministry}"

    share_series = table_df["capital_share"].map(lambda value: f"{value:.1%}")
    display_df = pd.DataFrame(
        {
            label: table_df[label],
            "Revenue (Rs. Cr)": table_df["revenue"].map(lambda value: f"{value:,.2f}"),
            "Capital (Rs. Cr)": table_df["capital"].map(lambda value: f"{value:,.2f}"),
            "Total (Rs. Cr)": table_df["total"].map(lambda value: f"{value:,.2f}"),
            "Capital Share": share_series,
        }
    )

    return html.Div(
        children=[
            html.P(subtitle, className="table-subtitle"),
            dash_table.DataTable(
                data=display_df.to_dict("records"),
                columns=[{"name": column, "id": column} for column in display_df.columns],
                page_size=10,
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
                    "width": "140px",
                    "maxWidth": "260px",
                    "whiteSpace": "normal",
                },
                style_data_conditional=[
                    {
                        "if": {"row_index": "odd"},
                        "backgroundColor": "#f8f2e8",
                    }
                ],
            ),
        ]
    )


def get_demo_credentials_text():
    default_user = VALID_USERNAME == "admin"
    default_password = VALID_PASSWORD == "budget2024"
    if default_user and default_password:
        return "Demo sign in: admin / budget2024"
    return "Sign in with the configured admin credentials."


def build_welcome_layout():
    return html.Div(
        className="screen welcome-page",
        children=[
            html.Div(
                className="welcome-shell",
                children=[
                    html.Div(
                        className="hero-card",
                        children=[
                            html.Div("Union Budget Dashboard", className="eyebrow"),
                            html.H1("A polished Dash portal for ministry-wise budget analysis."),
                            html.P(
                                "Explore ministry totals, department-level allocations, and revenue-versus-capital splits from the MRFS union budget dataset."
                            ),
                            html.Div(
                                className="hero-actions",
                                children=[
                                    dcc.Link(
                                        html.Button("Proceed to Login", className="primary-button"),
                                        href="/login",
                                    ),
                                    html.Div(
                                        "Built with Dash, Plotly, Matplotlib, and Seaborn",
                                        className="hero-note",
                                    ),
                                ],
                            ),
                            html.Div(
                                className="hero-highlight-grid",
                                children=[
                                    html.Div(
                                        className="highlight-card",
                                        children=[
                                            html.P("Dataset Coverage"),
                                            html.H3(f"{MINISTRY_TOTALS['ministry'].nunique()} ministries"),
                                            html.Span(f"{len(BUDGET_DF)} total rows including grand total"),
                                        ],
                                    ),
                                    html.Div(
                                        className="highlight-card",
                                        children=[
                                            html.P("Budget Envelope"),
                                            html.H3(format_budget(GRAND_TOTAL_ROW["total"])),
                                            html.Span("Grand total from the provided CSV"),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    html.Div(
                        className="stats-card",
                        children=[
                            html.H3("What this enhanced version includes"),
                            html.Div(
                                className="stats-list",
                                children=[
                                    html.Div(
                                        className="stats-item",
                                        children=[
                                            html.Span("01", className="stats-index"),
                                            html.Div(
                                                [
                                                    html.H4("Modern landing and login flow"),
                                                    html.P("A cleaner first impression with a premium dashboard feel."),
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
                                                    html.H4("Budget visuals matched to your dataset"),
                                                    html.P("Ministry totals, demand treemaps, and budget composition now reflect the CSV structure."),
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
                                                    html.H4("Faster interpretation"),
                                                    html.P("Every chart panel includes quick-take insight notes for presentations and viva demos."),
                                                ]
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            html.Div(className="credentials-chip", children=get_demo_credentials_text()),
                        ],
                    ),
                ],
            )
        ],
    )


def build_login_layout():
    return html.Div(
        className="screen login-page",
        children=[
            html.Div(
                className="login-shell",
                children=[
                    html.Div(
                        className="login-showcase",
                        children=[
                            html.Div("Secure Access", className="eyebrow"),
                            html.H2("Sign in to open the Union Budget analytics workspace."),
                            html.P(
                                "This upgraded interface keeps the academic dashboard feel, but gives it a cleaner visual hierarchy and more polished controls."
                            ),
                            html.Div(
                                className="showcase-points",
                                children=[
                                    html.Div("Interactive KPI cards and chart panels"),
                                    html.Div("Ministry drilldowns with treemap and ranking views"),
                                    html.Div("Responsive layout for desktop and mobile"),
                                ],
                            ),
                            html.Div(
                                className="showcase-metrics",
                                children=[
                                    html.Div(
                                        className="mini-stat",
                                        children=[
                                            html.P("Top ministry"),
                                            html.H4(TOP_MINISTRY_ROW["ministry"]),
                                        ],
                                    ),
                                    html.Div(
                                        className="mini-stat",
                                        children=[
                                            html.P("Capital share"),
                                            html.H4(f"{GRAND_TOTAL_ROW['capital_share']:.1%}"),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    html.Div(
                        className="login-panel",
                        children=[
                            html.Div("Admin Login", className="eyebrow"),
                            html.H3("Welcome back"),
                            html.P(get_demo_credentials_text(), className="panel-note"),
                            dcc.Input(
                                id="uname",
                                type="text",
                                placeholder="Enter username",
                                className="app-input",
                            ),
                            dcc.Input(
                                id="pwd",
                                type="password",
                                placeholder="Enter password",
                                className="app-input",
                            ),
                            html.Button("Open Dashboard", id="login-btn", n_clicks=0, className="primary-button full-width"),
                            html.Div(id="login-err", className="error-text"),
                            dcc.Link("Back to project intro", href="/", className="back-link"),
                        ],
                    ),
                ],
            )
        ],
    )


def build_dashboard_layout():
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
                                    html.Div("Union Budget Analytics", className="eyebrow"),
                                    html.H1("MRFS 2023-2024 Budget Analysis Portal"),
                                    html.P(
                                        "Interactive dashboard for ministry-level and department-level allocation analysis."
                                    ),
                                ],
                            ),
                            dcc.Link(
                                html.Button("Logout", id="logout-btn", className="ghost-button"),
                                href="/login",
                            ),
                        ],
                    ),
                    html.Div(
                        className="filter-panel",
                        children=[
                            html.Div(
                                className="filter-card filter-card-wide",
                                children=[
                                    html.P("Ministry Scope", className="filter-label"),
                                    dcc.Dropdown(
                                        id="ministry-filter",
                                        options=MINISTRY_OPTIONS,
                                        value=ALL_MINISTRIES,
                                        clearable=False,
                                    ),
                                ],
                            ),
                            html.Div(
                                className="filter-card",
                                children=[
                                    html.P("Metric", className="filter-label"),
                                    dcc.RadioItems(
                                        id="metric-toggle",
                                        options=[
                                            {"label": "Total", "value": "total"},
                                            {"label": "Revenue", "value": "revenue"},
                                            {"label": "Capital", "value": "capital"},
                                        ],
                                        value="total",
                                        className="metric-radio",
                                        inputClassName="metric-radio-input",
                                        labelClassName="metric-radio-label",
                                    ),
                                ],
                            ),
                            html.Div(
                                className="filter-card",
                                children=[
                                    html.P("Top N", className="filter-label"),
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
                                                    html.H3("Plotly Explorer"),
                                                    html.P("Ranking and structural drilldown views"),
                                                ]
                                            ),
                                            dcc.Dropdown(
                                                id="plotly-view",
                                                options=[
                                                    {"label": "Ranking Bar Chart", "value": "ranking"},
                                                    {"label": "Department Treemap", "value": "treemap"},
                                                ],
                                                value="ranking",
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
                                                    html.H3("Matplotlib Studio"),
                                                    html.P("Composition and spending style comparison"),
                                                ]
                                            ),
                                            dcc.Dropdown(
                                                id="matplotlib-view",
                                                options=[
                                                    {"label": "Budget Composition Donut", "value": "composition"},
                                                    {"label": "Capital Share Comparison", "value": "capital_share"},
                                                ],
                                                value="composition",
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
                                                    html.H3("Seaborn Insight"),
                                                    html.P("Distribution and share-pattern views"),
                                                ]
                                            ),
                                            dcc.Dropdown(
                                                id="seaborn-view",
                                                options=[
                                                    {"label": "Distribution", "value": "distribution"},
                                                    {"label": "Share Boxplot", "value": "share_box"},
                                                ],
                                                value="distribution",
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
                                            html.P("Sorted summary table for your current scope"),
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
    __name__,
    suppress_callback_exceptions=True,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
app.title = "Union Budget Analysis Portal"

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

    if pathname in {"/dashboard", "/home"}:
        return dashboard_layout if is_authenticated else login_layout

    if pathname == "/login":
        return dashboard_layout if is_authenticated else login_layout

    return welcome_layout


@app.callback(
    Output("auth-store", "data"),
    Output("url", "pathname"),
    Output("login-err", "children"),
    Input("login-btn", "n_clicks"),
    State("uname", "value"),
    State("pwd", "value"),
    prevent_initial_call=True,
)
def login_auth(_, username, password):
    entered_user = (username or "").strip()
    entered_password = (password or "").strip()

    if entered_user == VALID_USERNAME and entered_password == VALID_PASSWORD:
        return {"authenticated": True, "username": entered_user}, "/dashboard", ""

    return no_update, no_update, "Invalid credentials. Please try the configured admin login."


@app.callback(
    Output("auth-store", "data", allow_duplicate=True),
    Input("logout-btn", "n_clicks"),
    prevent_initial_call=True,
)
def logout(_):
    return {"authenticated": False}


@app.callback(Output("kpi-grid", "children"), Input("ministry-filter", "value"))
def update_kpis(ministry):
    return build_kpi_cards(ministry)


@app.callback(
    Output("plotly-output", "children"),
    Input("plotly-view", "value"),
    Input("ministry-filter", "value"),
    Input("metric-toggle", "value"),
    Input("top-n-slider", "value"),
)
def update_plotly_panel(view, ministry, metric, top_n):
    figure = (
        create_ranking_figure(ministry, metric, top_n)
        if view == "ranking"
        else create_treemap_figure(ministry, metric)
    )
    return html.Div(
        className="viz-body",
        children=[
            html.Div(className="graph-wrap", children=[dcc.Graph(figure=figure, config={"displayModeBar": False})]),
            plotly_insights(view, ministry, metric, top_n),
        ],
    )


@app.callback(
    Output("matplotlib-output", "children"),
    Input("matplotlib-view", "value"),
    Input("ministry-filter", "value"),
    Input("top-n-slider", "value"),
)
def update_matplotlib_panel(view, ministry, top_n):
    image_src = create_budget_donut(ministry) if view == "composition" else create_capital_share_chart(ministry, top_n)
    return html.Div(
        className="viz-body",
        children=[
            html.Div(
                className="image-wrap",
                children=[html.Img(src=image_src, className="viz-image", alt="Matplotlib budget chart")],
            ),
            matplotlib_insights(view, ministry),
        ],
    )


@app.callback(
    Output("seaborn-output", "children"),
    Input("seaborn-view", "value"),
    Input("ministry-filter", "value"),
    Input("metric-toggle", "value"),
)
def update_seaborn_panel(view, ministry, metric):
    image_src = create_distribution_histplot(metric, ministry) if view == "distribution" else create_share_boxplot(ministry)
    return html.Div(
        className="viz-body",
        children=[
            html.Div(
                className="image-wrap",
                children=[html.Img(src=image_src, className="viz-image", alt="Seaborn budget chart")],
            ),
            seaborn_insights(view, ministry, metric),
        ],
    )


@app.callback(
    Output("table-output", "children"),
    Input("ministry-filter", "value"),
    Input("metric-toggle", "value"),
)
def update_table(ministry, metric):
    return build_table(ministry, metric)


if __name__ == "__main__":
    app.run(debug=True, port=8205)
