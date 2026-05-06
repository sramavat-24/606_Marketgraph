# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

from config import SYMBOL_LABELS
from graph.directed_graph import DirectedGraph


def label(symbol: str) -> str:
    """Return a human-readable label for a symbol, falling back to the symbol itself."""
    return SYMBOL_LABELS.get(symbol, symbol)


def print_edges(graph: DirectedGraph) -> None:
    """Print all directed edges with their correlation weights."""
    print("\n=== Directed Edges (A predicts B next day) ===")

    for source, target in graph.edges:
        w = graph.weights[(source, target)]
        sign = "+" if w >= 0 else "-"
        print(f"  {label(source):<15} ->  {label(target):<15}  (corr: {sign}{abs(w):.4f})")

    if graph.edge_count() == 0:
        print("  No edges found. Consider lowering CORRELATION_THRESHOLD in config.py.")

    print(f"\n  Total edges: {graph.edge_count()}")


def print_correlation_matrix(
    lag_corrs: dict[tuple[str, str], float],
    symbols: list[str],
) -> None:
    """Print a matrix of all lagged correlations (row -> column, next day)."""
    print("\n=== Lagged Correlation Matrix (row predicts column next day) ===")
    col_width = 12
    header = f"{'':15}" + "".join(f"{label(s):>{col_width}}" for s in symbols)
    print(header)

    for source in symbols:
        row = f"{label(source):<15}"
        for target in symbols:
            if source == target:
                row += f"{'---':>{col_width}}"
            else:
                val = lag_corrs.get((source, target), float("nan"))
                row += f"{val:>{col_width}.4f}"
        print(row)


def print_topological_order(order: list[str]) -> None:
    """Print the Kahn's topological ranking with a visual influence bar."""
    n = len(order)
    print("\n=== Influence Ranking (Kahn's Topological Order) ===")
    print("  (Root influencers first, terminal nodes last)\n")

    for rank, symbol in enumerate(order, start=1):
        bar = "#" * (n - rank + 1)
        print(f"  {rank}. {label(symbol):<15}  {bar}")

    print()
    print("  Rank 1 = root influencer (no predecessors in the DAG).")
    print("  Last rank = most influenced (no successors in the DAG).")
