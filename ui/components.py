"""Shared UI components for Hisaab."""

import html


def recent_transactions_html(rows):
    """Return a compact card of recent transaction rows as HTML."""
    if not rows:
        return (
            '<div class="dash-recent-card">'
            '<div class="dash-recent-empty">No transactions yet.</div>'
            "</div>"
        )

    items = []
    for row in rows:
        title = html.escape(row["description"])
        meta = html.escape(row["meta"])
        amount = html.escape(row["amount"])
        amount_class = "dash-recent-income"
        if row["kind"] == "expense":
            amount_class = "dash-recent-expense"
        items.append(
            '<div class="dash-recent-row">'
            '<div class="dash-recent-main">'
            f'<div class="dash-recent-desc">{title}</div>'
            f'<div class="dash-recent-meta">{meta}</div>'
            "</div>"
            f'<div class="dash-recent-amount {amount_class}">{amount}</div>'
            "</div>"
        )
    return '<div class="dash-recent-card">' + "".join(items) + "</div>"
