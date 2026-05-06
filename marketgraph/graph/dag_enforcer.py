# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

from graph.directed_graph import DirectedGraph


def enforce_dag(graph: DirectedGraph, verbose: bool = True) -> DirectedGraph:
    """
    Return a copy of the graph guaranteed to be a DAG.

    Repeatedly detects cycles via DFS and removes the weakest edge
    (lowest |weight|) in each cycle until no cycles remain.
    """
    dag = graph.copy()
    iteration = 1

    while True:
        cycle = _find_cycle(dag)
        if cycle is None:
            break

        if verbose:
            print(f"\n  [Cycle #{iteration} detected] Path: {' -> '.join(cycle)}")

        _remove_weakest_edge(dag, cycle, verbose)
        iteration += 1

    if verbose:
        cycles_resolved = iteration - 1
        print(f"\n  Graph is now a valid DAG ({cycles_resolved} cycle(s) resolved)")

    return dag


# ------------------------------------------------------------------
# Internal helpers
# ------------------------------------------------------------------

def _find_cycle(graph: DirectedGraph) -> list[str] | None:
    """
    DFS cycle detection using white/gray/black node coloring.

    Returns the node sequence of the first cycle found, or None.
      0 = unvisited (white)
      1 = in current DFS path (gray)
      2 = fully processed (black)
    """
    color: dict[str, int] = {node: 0 for node in graph.nodes}
    parent: dict[str, str | None] = {node: None for node in graph.nodes}

    def dfs(node: str) -> list[str] | None:
        color[node] = 1
        for neighbor in graph.adjacency[node]:
            if color[neighbor] == 1:
                return _reconstruct_cycle(parent, node, neighbor)
            if color[neighbor] == 0:
                parent[neighbor] = node
                result = dfs(neighbor)
                if result is not None:
                    return result
        color[node] = 2
        return None

    for node in graph.nodes:
        if color[node] == 0:
            result = dfs(node)
            if result is not None:
                return result
    return None


def _reconstruct_cycle(
    parent: dict[str, str | None],
    cycle_start: str,
    cycle_end: str,
) -> list[str]:
    """Trace back through parent pointers to extract the cycle node sequence."""
    cycle = [cycle_end, cycle_start]
    node = cycle_start
    while node != cycle_end:
        node = parent[node]  # type: ignore[assignment]
        cycle.append(node)
    cycle.reverse()
    return cycle


def _remove_weakest_edge(
    graph: DirectedGraph,
    cycle: list[str],
    verbose: bool,
) -> None:
    """Remove the cycle edge with the smallest |weight| from the graph."""
    cycle_edges = [
        (cycle[i], cycle[i + 1])
        for i in range(len(cycle) - 1)
        if cycle[i + 1] in graph.adjacency.get(cycle[i], [])
    ]

    if not cycle_edges:
        return

    weakest = min(cycle_edges, key=lambda e: abs(graph.weights.get(e, 0.0)))
    src, tgt = weakest

    if verbose:
        w = abs(graph.weights.get(weakest, 0.0))
        print(f"  [Removing edge]  {src} -> {tgt}  (|corr|: {w:.4f})")

    graph.remove_edge(src, tgt)
