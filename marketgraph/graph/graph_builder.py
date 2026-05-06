# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

from config import CORRELATION_THRESHOLD
from graph.directed_graph import DirectedGraph


def build_graph(
    lag_corrs: dict[tuple[str, str], float],
    symbols: list[str],
    threshold: float = CORRELATION_THRESHOLD,
) -> DirectedGraph:
    """
    Build a directed graph from lagged correlations.

    An edge A -> B is added when |corr(A[t], B[t+1])| >= threshold,
    meaning A's returns today carry meaningful predictive signal for B tomorrow.
    """
    graph = DirectedGraph(nodes=symbols)

    for (source, target), corr_val in lag_corrs.items():
        if abs(corr_val) >= threshold:
            graph.add_edge(source, target, corr_val)

    return graph
