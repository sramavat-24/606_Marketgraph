# AI Disclosure Statement
I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

---

# MarketGraph — Who's Driving Who in Financial Markets?

So I've always been curious about whether there's actually a predictable order to how financial markets move. Like, does oil move first and then stocks react? Does gold lead the dollar? I built this project to find out — using lagged correlations, directed graphs, and topological sorting to map out which assets tend to *lead* and which tend to *follow*.

Everything here — the graph logic, the cycle detection, Kahn's algorithm — is implemented from scratch. No NetworkX for computation, no shortcuts.

---

## Table of Contents

1. [What This Does](#what-this-does)
2. [Assets I Looked At](#assets-i-looked-at)
3. [Setup](#setup)
4. [How to Run It](#how-to-run-it)
5. [Project Structure](#project-structure)
6. [How the Algorithm Works](#how-the-algorithm-works)
7. [Example Output](#example-output)
8. [Tweaking the Config](#tweaking-the-config)
9. [API Reference](#api-reference)

---

## What This Does

The core idea is pretty simple: financial assets don't move in isolation. Oil prices affect stock indices. Stock indices affect currency pairs. But who moves first?

Here's the pipeline I built to answer that:

1. **Compute 1-day lagged correlations** between daily returns — basically asking "how well does asset A today predict asset B tomorrow?"
2. **Build a directed graph** where an edge A → B means A is a statistically meaningful predictor of B (above a correlation threshold).
3. **Enforce a DAG** — real-world correlations create cycles (A predicts B, B predicts A), which don't make sense in a causal graph. So I iteratively remove the weakest edge in any detected cycle until the graph is a valid DAG.
4. **Run Kahn's Algorithm** (BFS topological sort) to rank assets from most influential to most influenced.
5. **Visualize everything** in a Flask web app with an interactive network graph and analytics panel.

---

## Assets I Looked At

| Asset           | Symbol     | Type        |
|----------------|------------|-------------|
| S&P 500         | `^GSPC`    | Stock Index |
| NASDAQ          | `^IXIC`    | Stock Index |
| Brent Crude Oil | `BZ=F`     | Commodity   |
| Gold            | `GC=F`     | Commodity   |
| EUR/USD         | `EURUSD=X` | Currency    |

The dataset is `global_financial_markets_2000_Now.csv` — daily OHLCV data for 34 global assets. These five have overlapping data from **2007-07-30 to 2026-05-04**, which gives us about 4,873 trading days after alignment. That's a solid sample size.

---

## Setup

You need Python 3.11+. Then just:

```bash
pip install pandas numpy flask plotly networkx
```

That's it. The actual graph algorithms (topological sort, cycle detection) are all written by hand — networkx is only used for rendering in the web UI.

---

## How to Run It

### CLI (just the pipeline, no browser needed)

```bash
cd marketgraph
python main.py
```

This prints out the correlation matrix, the edges that get created, any cycles found and resolved, the step-by-step Kahn's trace, and the final ranking. Good for quick checks.

### Web app (the interactive version)

```bash
cd marketgraph
python app.py
```

Then go to **http://127.0.0.1:5000** in your browser. Much nicer to look at.

---

## Project Structure

```
marketgraph/
├── main.py                      # CLI entry point
├── app.py                       # Flask web app
├── config.py                    # Thresholds, paths, asset symbols
│
├── data/
│   └── data_loader.py           # Load CSV, pivot, forward-fill, align dates
│
├── processing/
│   ├── returns.py               # Daily % return computation
│   └── correlation.py           # 1-day lagged Pearson correlations
│
├── graph/
│   ├── directed_graph.py        # DirectedGraph dataclass
│   ├── graph_builder.py         # Correlation threshold → directed graph
│   └── dag_enforcer.py          # DFS cycle detection + weakest-edge removal
│
├── algorithms/
│   └── kahns_algorithm.py       # Kahn's BFS topological sort (manual impl)
│
├── utils/
│   └── display.py               # CLI pretty-printing helpers
│
└── templates/
    └── index.html               # Single-page web UI (Plotly + Flask)
```

### Data flow (end to end)

```
CSV file
  └─► data_loader      → wide DataFrame (dates × assets, close prices)
        └─► returns    → daily % returns DataFrame
              └─► correlation → {(A, B): corr(A[t], B[t+1])} for all pairs
                    └─► graph_builder  → DirectedGraph (edges where |corr| >= threshold)
                          └─► dag_enforcer → DAG (cycles removed)
                                └─► kahns_algorithm → ordered asset list
```

---

## How the Algorithm Works

### Step 1 — Lagged Correlation

For every ordered pair (A, B), I compute:

```
corr_val = Pearson( returns_A[0 : N-1],  returns_B[1 : N] )
```

Shifting B forward by one day means we're measuring how much A's return *today* predicts B's return *tomorrow*. We do all 20 directed pairs (5 × 4 = 20).

### Step 2 — Building the Graph

An edge **A → B** is added if:

```
|corr(A, B)| >= CORRELATION_THRESHOLD   (default: 0.05)
```

The edge weight is the actual signed Pearson value. Both A→B and B→A might get added if they both pass the threshold, which naturally creates cycles.

### Step 3 — Turning It Into a DAG

Cycles don't make sense in an influence graph (can't have A influence B influence A), so I remove them iteratively:

1. Run DFS with **white / gray / black coloring**:
   - White: not yet visited
   - Gray: currently on the stack
   - Black: fully processed
2. A **back edge** (pointing to a gray node) means there's a cycle.
3. Trace back through parent pointers to find the full cycle.
4. Drop the edge with the **smallest |correlation|** — the weakest predictor in the cycle.
5. Repeat until the graph is clean.

This way we keep the strongest predictive relationships and end up with a valid DAG.

### Step 4 — Kahn's Algorithm

Standard BFS topological sort, implemented from scratch:

```
1. Compute in-degree for every node.
2. Enqueue all nodes with in-degree = 0  (no predecessors = root influencers).
3. While queue is not empty:
     u = dequeue()
     append u to result
     for each neighbor v of u:
         in_degree[v] -= 1
         if in_degree[v] == 0: enqueue(v)
4. If |result| < |nodes|: raise RuntimeError (cycle guard — shouldn't happen after Step 3).
```

Assets that appear earlier in the result have no predecessors in the DAG — meaning nothing in our asset set predicts them. They're the root drivers.

---

## Example Output

### CLI (`python main.py`)

```
=======================================================
  MarketGraph - Financial Influence Mapper
=======================================================

[3/6] Computing 1-day lagged correlations...

=== Lagged Correlation Matrix (row predicts column next day) ===
                     S&P500      NASDAQ Brent Crude        Gold     EUR/USD
S&P500                  ---     -0.1210      0.0369      0.0308      0.0930
NASDAQ              -0.0972         ---      0.0403      0.0285      0.0892
Brent Crude         -0.0642     -0.0591         ---      0.0162     -0.0044
Gold                 0.0015     -0.0062      0.0094         ---      0.1324
EUR/USD             -0.0111     -0.0007      0.0050      0.0197         ---

[5/6] Enforcing DAG...
  [Cycle #1 detected] Path: ^GSPC -> ^IXIC -> ^GSPC
  [Removing edge]  ^IXIC -> ^GSPC  (|corr|: 0.0972)
  Graph is now a valid DAG (1 cycle(s) resolved)

[6/6] Running Kahn's Algorithm...
  [Kahn's] Initial in-degrees:
           ^GSPC        : 1
           ^IXIC        : 2
           BZ=F         : 0
           GC=F         : 0
           EURUSD=X     : 3

=== Influence Ranking (Kahn's Topological Order) ===
  (Root influencers first, terminal nodes last)

  1. Brent Crude      #####
  2. Gold             ####
  3. S&P500           ###
  4. NASDAQ           ##
  5. EUR/USD          #

  Rank 1 = root influencer (no predecessors in the DAG).
  Last rank = most influenced (no successors in the DAG).
```

### What do these results actually mean?

| Finding | What's going on |
|---|---|
| **Brent Crude ranks 1st** | Oil is a root node — nothing in this asset set predicts it, but it predicts equities the next day. Makes intuitive sense (energy costs affect corporate margins). |
| **Gold ranks 2nd** | Gold independently leads EUR/USD. No asset here drives gold, which tracks with gold's reputation as a safe-haven with its own dynamics. |
| **S&P500 beats NASDAQ** | The S&P500 → NASDAQ edge (corr −0.121) is stronger than NASDAQ → S&P500 (corr −0.097), so S&P500 wins the cycle resolution and gets ranked higher. |
| **EUR/USD ranks last** | Three separate assets (Gold, S&P500, NASDAQ) all have edges pointing into EUR/USD, and EUR/USD leads none of them. Terminal node. |
| **Negative correlations everywhere** | This is a mean-reversion signal — a strong positive day in S&P500 is weakly associated with a slightly negative next day in NASDAQ, and vice versa. Short-term overcorrection. |

### Web UI (`python app.py`)

- **Network graph**: nodes laid out by topological rank (left = root drivers, right = terminal); edge thickness scales with |correlation|; green = positive correlation, red = negative
- **Side panel**: Kahn's ranking, DAG edge table sorted by correlation strength, color-coded heatmap of the full correlation matrix
- **API endpoint**: `GET /api/graph` returns everything as JSON if you want to build on top of it

---

## Tweaking the Config

Everything tunable is in `config.py`:

| Parameter | Default | What it does |
|---|---|---|
| `CORRELATION_THRESHOLD` | `0.05` | Minimum \|corr\| to add an edge. Lower = denser graph, higher = sparser. Play with this to see how the ranking shifts. |
| `FFILL_LIMIT` | `3` | Max consecutive missing days to forward-fill (weekends, holidays). |
| `DATA_PATH` | auto-resolved | Path to the CSV — auto-detected relative to the script. |
| `TARGET_SYMBOLS` | 5 assets | Add or remove symbols to change the asset universe entirely. |

---

## API Reference

### `GET /`
Returns the full interactive web page.

### `GET /api/graph`
Returns the DAG as JSON — useful if you want to pull the data into something else.

```json
{
  "nodes": [
    {"id": "BZ=F", "label": "Brent Crude"},
    ...
  ],
  "edges": [
    {"source": "BZ=F", "target": "^GSPC", "weight": -0.0642},
    ...
  ],
  "order": ["BZ=F", "GC=F", "^GSPC", "^IXIC", "EURUSD=X"],
  "date_range": ["2007-07-30", "2026-05-04"]
}
```
