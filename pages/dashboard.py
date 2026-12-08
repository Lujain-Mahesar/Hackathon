"""Dashboard page: monthly summary, charts, budgets and CSV export."""

import calendar
import datetime
import html

import altair as alt
import pandas as pd
import streamlit as st

from pages._auth_guard import require_login
from services import analytics_service, budget_service

INK = "#1F2A24"
MUTED = "#6E766F"
BORDER = "#DDD5C4"
INCOME = "#3C7A5A"
EXPENSE = "#B4533A"
WARNING = "#C79A3B"
STATUS_COLORS = {"ok": INCOME, "warning": WARNING, "over": EXPENSE}
MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]

user = require_login()
token = st.session_state["token"]


def group_indian(rupees):
    """Format a whole number with Indian digit grouping."""
    text = str(abs(int(rupees)))
    if len(text) <= 3:
        return text
    last_three = text[-3:]
    rest = text[:-3]
    groups = []
    while len(rest) > 2:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.insert(0, rest)
    return ",".join(groups + [last_three])


def format_money(paisa):
    """Format integer paisa as Rs 12,500 or Rs 12,500.50."""
    paisa = abs(int(paisa))
    rupees, paise = divmod(paisa, 100)
    grouped = group_indian(rupees)
    if paise:
        return f"Rs {grouped}.{paise:02d}"
    return f"Rs {grouped}"


def format_net(paisa):
    """Format a signed paisa amount as Rs, with a minus when negative."""
    if paisa < 0:
        return f"-{format_money(-paisa)}"
    return format_money(paisa)


def signed_money(transaction):
    """Show a transaction amount with a plus or minus sign."""
    sign = "+" if transaction["kind"] == "income" else "-"
    return f"{sign} {format_money(transaction['amount_paisa'])}"


def format_change(value):
    """Format a percent change for the muted 'vs last month' line."""
    sign = "+" if value > 0 else ""
    return f"vs last month {sign}{value:.1f}%"


def style_chart(chart):
    """Apply the palette, transparent background and DM Sans to a chart."""
    return (
        chart.configure_view(stroke=None)
        .configure(background="transparent")
        .configure_axis(
            labelFont="DM Sans",
            titleFont="DM Sans",
            labelColor=MUTED,
            titleColor=MUTED,
            grid=False,
            domainColor=BORDER,
            tickColor=BORDER,
        )
        .configure_legend(
            labelFont="DM Sans",
            titleFont="DM Sans",
            labelColor=INK,
            titleColor=MUTED,
            orient="top",
            direction="horizontal",
        )
    )


def category_chart(rows):
    """Build a sorted horizontal bar chart of spending by category."""
    data = pd.DataFrame(
        [
            {
                "category": row["category_name"],
                "spent": row["total_paisa"] / 100,
                "label": f"Rs {row['total_paisa'] / 100:,.0f}",
            }
            for row in rows
        ]
    )
    highest = max(data["spent"]) if not data.empty else 1
    bars = (
        alt.Chart(data)
        .mark_bar(color=EXPENSE, cornerRadiusEnd=5)
        .encode(
            x=alt.X(
                "spent:Q",
                title=None,
                scale=alt.Scale(domain=[0, highest * 1.22]),
                axis=alt.Axis(grid=False, labels=False, ticks=False),
            ),
            y=alt.Y(
                "category:N",
                sort="-x",
                title=None,
                axis=alt.Axis(
                    labelFontSize=12,
                    labelLimit=160,
                    ticks=False,
                    domain=False,
                ),
            ),
            tooltip=[
                alt.Tooltip("category:N", title="Category"),
                alt.Tooltip("spent:Q", title="Spent (Rs)", format=",.0f"),
            ],
        )
    )
    labels = (
        alt.Chart(data)
        .mark_text(
            align="left",
            baseline="middle",
            dx=4,
            color=INK,
            font="DM Sans",
            fontSize=11,
        )
        .encode(
            x="spent:Q",
            y=alt.Y("category:N", sort="-x"),
            text="label:N",
        )
    )
    return style_chart((bars + labels).properties(height=170))


def trend_chart(rows):
    """Build an income and expense line chart for the last six months."""
    month_order = [
        datetime.datetime.strptime(row["month"], "%Y-%m").strftime("%b")
        for row in rows
    ]
    data_rows = []
    for row in rows:
        label = datetime.datetime.strptime(row["month"], "%Y-%m").strftime("%b")
        data_rows.append(
            {
                "month": label,
                "series": "Income",
                "amount": row["income_paisa"] / 100,
            }
        )
        data_rows.append(
            {
                "month": label,
                "series": "Expenses",
                "amount": row["expense_paisa"] / 100,
            }
        )
    data = pd.DataFrame(data_rows)
    chart = (
        alt.Chart(data)
        .mark_line(point=True, strokeWidth=2.5)
        .encode(
            x=alt.X(
                "month:N",
                sort=month_order,
                title=None,
                axis=alt.Axis(labelAngle=0, ticks=False),
            ),
            y=alt.Y(
                "amount:Q",
                title=None,
                axis=alt.Axis(format="~s", ticks=False),
            ),
            color=alt.Color(
                "series:N",
                scale=alt.Scale(
                    domain=["Income", "Expenses"],
                    range=[INCOME, EXPENSE],
                ),
                legend=alt.Legend(title=None),
            ),
            tooltip=[
                alt.Tooltip("month:N", title="Month"),
                alt.Tooltip("series:N", title="Type"),
                alt.Tooltip("amount:Q", title="Amount (Rs)", format=",.0f"),
            ],
        )
        .properties(height=170)
    )
    return style_chart(chart)


def budget_rows_html(budgets):
    """Build compact HTML rows for the budget status mini list."""
    rows = []
    for budget in budgets:
        color = STATUS_COLORS[budget["status"]]
        percent = min(max(budget["percent_used"], 0), 100)
        rows.append(
            '<div class="dash-budget-row">'
            f'<div class="dash-budget-name">{html.escape(budget["category_name"])}</div>'
            '<div class="dash-budget-bar">'
            f'<div class="dash-budget-fill" style="width:{percent}%;'
            f'background:{color};"></div>'
            "</div>"
            f'<div class="dash-budget-pct" style="color:{color}">'
            f'{budget["percent_used"]:.0f}%</div>'
            "</div>"
        )
    return "".join(rows)


def summary_html(summary):
    """Build the typographic summary strip with thin divider lines."""
    net_color = INCOME if summary["net_paisa"] >= 0 else EXPENSE
    return (
        '<div class="dash-summary">'
        '<div class="dash-net">'
        '<div class="dash-label">Net balance this month</div>'
        f'<div class="dash-net-value" style="color:{net_color}">'
        f'{format_net(summary["net_paisa"])}</div>'
        f'<div class="dash-change">{format_change(summary["net_change"])}</div>'
        "</div>"
        '<div class="dash-stat">'
        '<div class="dash-label">Income</div>'
        f'<div class="dash-stat-value" style="color:{INCOME}">'
        f'{format_money(summary["income_paisa"])}</div>'
        f'<div class="dash-change">{format_change(summary["income_change"])}</div>'
        "</div>"
        '<div class="dash-stat">'
        '<div class="dash-label">Expenses</div>'
        f'<div class="dash-stat-value" style="color:{EXPENSE}">'
        f'{format_money(summary["expense_paisa"])}</div>'
        f'<div class="dash-change">{format_change(summary["expense_change"])}</div>'
        "</div>"
        '<div class="dash-stat">'
        '<div class="dash-label">Savings rate</div>'
        f'<div class="dash-stat-value">{summary["savings_rate"]:.1f}%</div>'
        '<div class="dash-change">'
        f'{format_change(summary["savings_rate_change"])}</div>'
        "</div>"
        "</div>"
    )


today = datetime.date.today()
years = list(range(today.year - 5, today.year + 2))
header_left, header_right = st.columns([1.6, 2.4], vertical_alignment="bottom")
with header_left:
    st.title("Dashboard")
    month_row = st.columns([1, 1], vertical_alignment="bottom")
    month_name = month_row[0].selectbox("Month", MONTHS, index=today.month - 1)
    year = month_row[1].selectbox("Year", years, index=years.index(today.year))

month_number = MONTHS.index(month_name) + 1
month = f"{year}-{month_number:02d}"
last_day = calendar.monthrange(year, month_number)[1]

with header_right:
    export_row = st.columns([1, 1, 1.1], vertical_alignment="bottom")
    csv_from = export_row[0].date_input(
        "CSV from",
        value=datetime.date(year, month_number, 1),
        key=f"csv_from_{month}",
    )
    csv_to = export_row[1].date_input(
        "CSV to",
        value=datetime.date(year, month_number, last_day),
        key=f"csv_to_{month}",
    )
    try:
        csv_text = analytics_service.export_csv(
            token, csv_from.isoformat(), csv_to.isoformat()
        )
        csv_error = None
    except ValueError as error:
        csv_text = ""
        csv_error = str(error)
    with export_row[2]:
        st.download_button(
            "Download CSV",
            data=csv_text,
            file_name=f"hisaab_{csv_from.isoformat()}_{csv_to.isoformat()}.csv",
            mime="text/csv",
            width="stretch",
            disabled=csv_error is not None,
        )
if csv_error:
    st.error(csv_error)

with st.spinner("Loading dashboard..."):
    summary = analytics_service.get_summary(token, month)
    breakdown = analytics_service.get_category_breakdown(token, month)
    trend = analytics_service.get_monthly_trend(token)
    budgets = budget_service.get_budget_status(token, month)
    alerts = analytics_service.get_budget_alerts(token, month)
    recent = analytics_service.get_recent_transactions(token)

has_data = bool(recent) or bool(summary["income_paisa"]) or bool(
    summary["expense_paisa"]
)
has_data = has_data or any(
    row["income_paisa"] or row["expense_paisa"] for row in trend
)
if not has_data:
    st.info("Nothing to show yet. Add a transaction to see your dashboard.")
    st.stop()

st.markdown(summary_html(summary), unsafe_allow_html=True)

chart_left, chart_right = st.columns([1.1, 1], gap="large")
with chart_left:
    st.markdown(
        '<div class="dash-section-title">Spending by category</div>',
        unsafe_allow_html=True,
    )
    if breakdown:
        st.altair_chart(
            category_chart(breakdown), width="stretch", theme=None
        )
    else:
        st.caption("No spending in this month.")

with chart_right:
    st.markdown(
        '<div class="dash-section-title">Income vs expenses, last 6 months</div>',
        unsafe_allow_html=True,
    )
    st.altair_chart(trend_chart(trend), width="stretch", theme=None)

lower_left, lower_right = st.columns([1.1, 1], gap="large")
with lower_left:
    st.markdown(
        '<div class="dash-section-title">Budget status</div>',
        unsafe_allow_html=True,
    )
    if alerts:
        messages = [
            f"{budget['category_name']} is at "
            f"{budget['percent_used']:.0f}% of its budget."
            for budget in alerts
        ]
        st.warning(" ".join(messages))
    if budgets:
        st.markdown(budget_rows_html(budgets), unsafe_allow_html=True)
    else:
        st.caption("No budgets set for this month.")

with lower_right:
    st.markdown(
        '<div class="dash-section-title">Recent transactions</div>',
        unsafe_allow_html=True,
    )
    if recent:
        recent_rows = [
            {
                "Date": transaction["tx_date"],
                "Description": transaction["description"] or "-",
                "Category": transaction["category_name"],
                "Amount": signed_money(transaction),
            }
            for transaction in recent
        ]
        frame = pd.DataFrame(recent_rows)
        styled = frame.style.apply(
            lambda series: [
                f"color: {INCOME}; font-weight: 600"
                if str(value).startswith("+")
                else f"color: {EXPENSE}; font-weight: 600"
                for value in series
            ],
            subset=["Amount"],
        )
        st.dataframe(
            styled,
            hide_index=True,
            width="stretch",
            height=170,
            column_config={
                "Date": st.column_config.TextColumn("Date"),
                "Description": st.column_config.TextColumn(
                    "Description", width="large"
                ),
                "Category": st.column_config.TextColumn("Category"),
                "Amount": st.column_config.TextColumn("Amount"),
            },
        )
    else:
        st.caption("No recent transactions.")
