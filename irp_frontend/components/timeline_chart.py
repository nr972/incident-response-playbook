from datetime import datetime

import plotly.express as px
import plotly.graph_objects as go


ACTION_COLORS = {
    "notify_authority": "#e74c3c",
    "notify_individuals": "#3498db",
    "contract_review": "#f39c12",
    "internal_doc": "#2ecc71",
    "privilege_review": "#9b59b6",
    "risk_assessment": "#1abc9c",
    "exemption_noted": "#95a5a6",
}


def build_gantt_chart(steps: list[dict], discovery_date: str | None = None) -> go.Figure:
    """Build a Plotly Gantt chart from plan steps."""
    if not steps:
        return go.Figure()

    # Prepare data for timeline
    records = []
    for step in steps:
        deadline = step.get("deadline", "")
        if not deadline:
            continue

        # Parse deadline
        if isinstance(deadline, str):
            deadline_dt = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
        else:
            deadline_dt = deadline

        jurisdiction = step.get("jurisdiction_name") or "General"
        action = step.get("action_type", "unknown")
        status = step.get("status", "pending")

        records.append({
            "Task": f"Step {step['step_order']}: {step['title'][:50]}",
            "Start": deadline_dt.replace(hour=0, minute=0),
            "Finish": deadline_dt,
            "Jurisdiction": jurisdiction,
            "Action": action,
            "Status": status,
            "Deadline": deadline_dt.strftime("%Y-%m-%d %H:%M"),
            "Color": ACTION_COLORS.get(action, "#7f8c8d"),
        })

    if not records:
        return go.Figure()

    fig = px.timeline(
        records,
        x_start="Start",
        x_end="Finish",
        y="Task",
        color="Action",
        color_discrete_map=ACTION_COLORS,
        hover_data=["Jurisdiction", "Status", "Deadline"],
    )

    # Add today line
    now = datetime.now()
    fig.add_vline(
        x=now,
        line_dash="dash",
        line_color="red",
        line_width=2,
        annotation_text="Today",
        annotation_position="top",
    )

    fig.update_layout(
        height=max(400, len(records) * 45),
        xaxis_title="Timeline",
        yaxis_title="",
        showlegend=True,
        legend_title="Action Type",
    )

    return fig
