# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import TARGET_SYMBOLS, CORRELATION_THRESHOLD
from data.data_loader import load_prices
from processing.returns import compute_daily_returns
from processing.correlation import compute_lagged_correlations
from graph.graph_builder import build_graph
from graph.dag_enforcer import enforce_dag
from algorithms.kahns_algorithm import topological_sort
from utils.display import print_edges, print_correlation_matrix, print_topological_order


def main() -> None:
    print("=" * 55)
    print("  MarketGraph - Financial Influence Mapper")
    print("=" * 55)

    # 1. Load
    print("\n[1/6] Loading price data...")
    prices = load_prices()
    print(f"      {len(prices)} trading days  |  {len(prices.columns)} assets")
    print(f"      Date range: {prices.index[0].date()} to {prices.index[-1].date()}")

    # 2. Returns
    print("\n[2/6] Computing daily returns...")
    returns = compute_daily_returns(prices)
    print(f"      {returns.shape[0]} return observations x {returns.shape[1]} assets")

    # 3. Lagged correlations
    print("\n[3/6] Computing 1-day lagged correlations...")
    lag_corrs = compute_lagged_correlations(returns)
    print(f"      {len(lag_corrs)} directional pair correlations computed")
    print_correlation_matrix(lag_corrs, TARGET_SYMBOLS)

    # 4. Build graph
    print(f"\n[4/6] Building directed graph (threshold = {CORRELATION_THRESHOLD})...")
    graph = build_graph(lag_corrs, TARGET_SYMBOLS)
    print("\n  --- Initial graph (may contain cycles) ---")
    print_edges(graph)

    # 5. Enforce DAG
    print("\n[5/6] Enforcing DAG (cycle detection + resolution)...")
    dag = enforce_dag(graph, verbose=True)
    print("\n  --- Final DAG ---")
    print_edges(dag)

    # 6. Topological sort
    print("\n[6/6] Running Kahn's Algorithm...")
    order = topological_sort(dag, verbose=True)
    print_topological_order(order)


if __name__ == "__main__":
    main()
