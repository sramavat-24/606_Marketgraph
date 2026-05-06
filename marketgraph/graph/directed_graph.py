# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

from dataclasses import dataclass, field


@dataclass
class DirectedGraph:
    """
    Lightweight directed weighted graph.

    Keeps nodes, adjacency list, and edge weights in one place so callers
    never have to pass (adjacency, weights) as a paired tuple.
    """

    nodes: list[str]
    adjacency: dict[str, list[str]] = field(default_factory=dict)
    weights: dict[tuple[str, str], float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for node in self.nodes:
            self.adjacency.setdefault(node, [])

    # ------------------------------------------------------------------
    # Mutation helpers
    # ------------------------------------------------------------------

    def add_edge(self, source: str, target: str, weight: float) -> None:
        self.adjacency[source].append(target)
        self.weights[(source, target)] = weight

    def remove_edge(self, source: str, target: str) -> None:
        self.adjacency[source].remove(target)
        self.weights.pop((source, target), None)

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    @property
    def edges(self) -> list[tuple[str, str]]:
        return list(self.weights.keys())

    def edge_count(self) -> int:
        return len(self.weights)

    def in_degrees(self) -> dict[str, int]:
        result = {node: 0 for node in self.nodes}
        for neighbors in self.adjacency.values():
            for neighbor in neighbors:
                result[neighbor] += 1
        return result

    # ------------------------------------------------------------------
    # Copy
    # ------------------------------------------------------------------

    def copy(self) -> "DirectedGraph":
        return DirectedGraph(
            nodes=list(self.nodes),
            adjacency={n: list(nb) for n, nb in self.adjacency.items()},
            weights=dict(self.weights),
        )
