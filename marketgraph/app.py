# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import networkx as nx
import plotly.graph_objects as go
from flask import Flask, render_template, jsonify

from config import TARGET_SYMBOLS, CORRELATION_THRESHOLD, SYMBOL_LABELS
from data.data_loader import load_prices
from processing.returns import compute_daily_returns
from processing.correlation import compute_lagged_correlations
from graph.graph_builder import build_graph
from graph.dag_enforcer import enforce_dag
from algorithms.kahns_algorithm import topological_sort

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Run the pipeline once at startup and cache results
# ---------------------------------------------------------------------------

def _run_pipeline() -> dict:
    prices = load_prices()
    returns = compute_daily_returns(prices)
    lag_corrs = compute_lagged_correlations(returns)
    graph = build_graph(lag_corrs, TARGET_SYMBOLS)
    dag = enforce_dag(graph, verbose=False)
    order = topological_sort(dag, verbose=False)

    return {
        "prices": prices,
        "lag_corrs": lag_corrs,
        "dag": dag,
        "order": order,
        "date_range": (str(prices.index[0].date()), str(prices.index[-1].date())),
        "trading_days": len(prices),
    }


_PIPELINE = _run_pipeline()


# ---------------------------------------------------------------------------
# Graph layout and figure helpers
# ---------------------------------------------------------------------------

def _build_nx_graph(dag) -> nx.DiGraph:
    G = nx.DiGraph()
    G.add_nodes_from(dag.nodes)
    for (src, tgt), w in dag.weights.items():
        G.add_edge(src, tgt, weight=w)
    return G


def _node_positions(dag) -> dict[str, tuple[float, float]]:
    """
    Layered DAG layout via BFS level assignment.

    Each node's x = its longest distance from any root (critical-path level),
    ensuring edges always point left-to-right. Nodes in the same level are
    spread vertically with even spacing.
    """
    from collections import deque

    # Longest-path level: use reverse BFS from roots to assign levels
    in_deg = dag.in_degrees()
    level: dict[str, int] = {n: 0 for n in dag.nodes}

    queue: deque[str] = deque(n for n in dag.nodes if in_deg[n] == 0)
    visited: set[str] = set()

    while queue:
        node = queue.popleft()
        if node in visited:
            continue
        visited.add(node)
        for neighbor in dag.adjacency[node]:
            level[neighbor] = max(level[neighbor], level[node] + 1)
            queue.append(neighbor)

    # Group nodes by level
    groups: dict[int, list[str]] = {}
    for node, lv in level.items():
        groups.setdefault(lv, []).append(node)

    # Assign (x, y) — scale x by 3.0 and y by 2.5 for readable spacing
    pos: dict[str, tuple[float, float]] = {}
    for lv, nodes in groups.items():
        n = len(nodes)
        for i, node in enumerate(nodes):
            x = lv * 3.0
            y = (i - (n - 1) / 2) * 2.5
            pos[node] = (x, y)
    return pos


def _bezier(x0: float, y0: float, x1: float, y1: float,
             curve: float = 0.35, n: int = 60) -> tuple[list, list]:
    """Quadratic bezier curve with a perpendicular control-point offset."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    length = (dx ** 2 + dy ** 2) ** 0.5 or 1e-9
    # Perpendicular unit vector (rotated 90°)
    px, py = -dy / length, dx / length
    cx, cy = mx + curve * px * length, my + curve * py * length

    t_vals = [i / (n - 1) for i in range(n)]
    xs = [(1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1 for t in t_vals]
    ys = [(1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1 for t in t_vals]
    return xs, ys


def _pull_back(xs: list, ys: list, margin: float = 0.18) -> tuple[float, float, float, float]:
    """Return arrow ax,ay (near end) and x,y (pulled back from node centre)."""
    ax, ay = xs[-10], ys[-10]          # direction reference point
    x1, y1 = xs[-1], ys[-1]           # curve endpoint
    dx, dy = x1 - ax, y1 - ay
    length = (dx ** 2 + dy ** 2) ** 0.5 or 1e-9
    x = x1 - margin * dx / length
    y = y1 - margin * dy / length
    return ax, ay, x, y


# ---------------------------------------------------------------------------
# Build the Plotly figure
# ---------------------------------------------------------------------------

def _build_figure(dag, order: list[str]) -> go.Figure:
    G = _build_nx_graph(dag)
    pos = _node_positions(dag)
    rank_map = {node: i for i, node in enumerate(order)}
    n = len(order)

    traces: list = []
    annotations: list = []

    # Colour palette: deep navy → sky blue across influence ranks
    node_palette = ["#1a3a6b", "#1d5fa8", "#2980b9", "#5dade2", "#aed6f1"]
    pos_edge_color = "#27ae60"
    neg_edge_color = "#c0392b"

    # -- Edges --
    for (src, tgt), w in dag.weights.items():
        x0, y0 = pos[src]
        x1, y1 = pos[tgt]
        color = pos_edge_color if w >= 0 else neg_edge_color
        width = 2 + abs(w) * 14

        xs, ys = _bezier(x0, y0, x1, y1)
        ax, ay, tip_x, tip_y = _pull_back(xs, ys)

        # Bezier line trace
        traces.append(go.Scatter(
            x=xs + [None], y=ys + [None],
            mode="lines",
            line=dict(color=color, width=width, shape="spline"),
            hoverinfo="skip",
            showlegend=False,
            opacity=0.75,
        ))

        # Arrow at curve tip
        annotations.append(dict(
            x=tip_x, y=tip_y,
            ax=ax, ay=ay,
            xref="x", yref="y", axref="x", ayref="y",
            showarrow=True,
            arrowhead=4, arrowsize=1.2,
            arrowwidth=max(width * 0.55, 1.5),
            arrowcolor=color,
        ))

        # Correlation label at bezier midpoint
        mx, my = xs[len(xs) // 2], ys[len(ys) // 2]
        sign = "+" if w >= 0 else ""
        annotations.append(dict(
            x=mx, y=my,
            xref="x", yref="y",
            text=f"<b>{sign}{w:.3f}</b>",
            showarrow=False,
            font=dict(size=10, color=color, family="monospace"),
            bgcolor="rgba(255,255,255,0.82)",
            bordercolor=color,
            borderwidth=1,
            borderpad=3,
        ))

    # -- Nodes --
    node_x, node_y, node_text, node_hover, node_size, node_color = [], [], [], [], [], []

    for node in dag.nodes:
        x, y = pos[node]
        r = rank_map[node]
        lbl = SYMBOL_LABELS.get(node, node)
        in_deg = dag.in_degrees()[node]
        out_deg = len(dag.adjacency[node])

        node_x.append(x)
        node_y.append(y)
        node_text.append(f"<b>{lbl}</b>")
        node_hover.append(
            f"<b>{lbl}</b><br>"
            f"Symbol: {node}<br>"
            f"Influence rank: {r + 1} / {n}<br>"
            f"Drives {out_deg} asset(s) | Driven by {in_deg}"
        )
        # Root nodes are larger; terminal nodes smaller
        node_size.append(52 - r * 6)
        node_color.append(node_palette[r % len(node_palette)])

    traces.append(go.Scatter(
        x=node_x, y=node_y,
        mode="markers+text",
        marker=dict(
            size=node_size,
            color=node_color,
            line=dict(color="white", width=3),
            opacity=1.0,
        ),
        text=node_text,
        textposition="top center",
        textfont=dict(size=13, color="#1a1a2e"),
        hovertext=node_hover,
        hoverinfo="text",
        showlegend=False,
    ))

    fig = go.Figure(
        data=traces,
        layout=go.Layout(
            title=dict(
                text="MarketGraph — Financial Asset Influence Network",
                font=dict(size=17, color="#1a1a2e", family="Segoe UI, sans-serif"),
                x=0.5,
            ),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                       scaleanchor="y", scaleratio=1),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor="#f4f6f9",
            paper_bgcolor="#ffffff",
            annotations=annotations,
            margin=dict(l=30, r=30, t=55, b=30),
            hovermode="closest",
        ),
    )
    return fig


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    dag = _PIPELINE["dag"]
    order = _PIPELINE["order"]
    fig = _build_figure(dag, order)
    graph_json = fig.to_json()

    corr_table = _build_corr_table(_PIPELINE["lag_corrs"])
    edge_rows = _build_edge_rows(dag)
    rank_rows = [
        {"rank": i + 1, "label": SYMBOL_LABELS.get(s, s), "symbol": s}
        for i, s in enumerate(order)
    ]

    return render_template(
        "index.html",
        graph_json=graph_json,
        corr_table=corr_table,
        edge_rows=edge_rows,
        rank_rows=rank_rows,
        date_range=_PIPELINE["date_range"],
        trading_days=_PIPELINE["trading_days"],
        threshold=CORRELATION_THRESHOLD,
        symbols=TARGET_SYMBOLS,
        labels={s: SYMBOL_LABELS.get(s, s) for s in TARGET_SYMBOLS},
    )


@app.route("/api/graph")
def api_graph():
    dag = _PIPELINE["dag"]
    return jsonify({
        "nodes": [{"id": s, "label": SYMBOL_LABELS.get(s, s)} for s in dag.nodes],
        "edges": [
            {"source": src, "target": tgt, "weight": round(w, 4)}
            for (src, tgt), w in dag.weights.items()
        ],
        "order": _PIPELINE["order"],
        "date_range": _PIPELINE["date_range"],
    })


# ---------------------------------------------------------------------------
# Template data helpers
# ---------------------------------------------------------------------------

def _build_corr_table(lag_corrs: dict) -> dict:
    return {
        "symbols": TARGET_SYMBOLS,
        "rows": {
            src: {
                tgt: round(lag_corrs.get((src, tgt), float("nan")), 4)
                for tgt in TARGET_SYMBOLS
            }
            for src in TARGET_SYMBOLS
        },
    }


def _build_edge_rows(dag) -> list[dict]:
    rows = []
    for (src, tgt), w in dag.weights.items():
        rows.append({
            "source": SYMBOL_LABELS.get(src, src),
            "target": SYMBOL_LABELS.get(tgt, tgt),
            "weight": round(w, 4),
            "sign": "positive" if w >= 0 else "negative",
        })
    rows.sort(key=lambda r: abs(r["weight"]), reverse=True)
    return rows


if __name__ == "__main__":
    app.run(debug=True, port=5000)
