# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

from collections import deque
from graph.directed_graph import DirectedGraph


def topological_sort(graph: DirectedGraph, verbose: bool = True) -> list[str]:
    """
    Kahn's Algorithm — BFS-based topological sort on a DAG.

    Algorithm:
      1. Compute in-degree for every node.
      2. Enqueue all nodes with in-degree 0 (no predecessors = root influencers).
      3. While queue is non-empty:
           - Dequeue node u, append to result.
           - For each neighbor v: decrement in-degree[v].
           - If in-degree[v] reaches 0, enqueue v.
      4. Guard: if |result| < |nodes|, a cycle remains (should never happen
         after enforce_dag, but raises RuntimeError if it does).

    Returns:
        Ordered list of node IDs, root influencers first.
    """
    in_degree = graph.in_degrees()

    if verbose:
        print("\n  [Kahn's] Initial in-degrees:")
        for node, deg in in_degree.items():
            print(f"           {node:<12} : {deg}")

    queue: deque[str] = deque(
        node for node in graph.nodes if in_degree[node] == 0
    )
    order: list[str] = []
    step = 1

    while queue:
        node = queue.popleft()
        order.append(node)

        if verbose:
            print(f"\n  [Step {step}] Dequeue: {node}")

        for neighbor in graph.adjacency[node]:
            in_degree[neighbor] -= 1

            if verbose:
                print(
                    f"           {node} -> {neighbor}"
                    f"  |  in-degree[{neighbor}] now = {in_degree[neighbor]}"
                )

            if in_degree[neighbor] == 0:
                queue.append(neighbor)
                if verbose:
                    print(f"           >> {neighbor} added to queue")

        step += 1

    if len(order) < len(graph.nodes):
        raise RuntimeError(
            "Cycle still present after topological sort — "
            "DAG enforcement did not fully resolve all cycles."
        )

    return order
