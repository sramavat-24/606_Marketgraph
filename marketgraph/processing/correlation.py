# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

import pandas as pd
from itertools import permutations


def compute_lagged_correlations(returns: pd.DataFrame) -> dict[tuple[str, str], float]:
    """
    Compute 1-day lagged Pearson correlations for all ordered asset pairs.

    For each ordered pair (A, B):
        corr(returns_A[t], returns_B[t+1])

    This measures how well A today predicts B tomorrow.

    Returns:
        Dict mapping (source_symbol, target_symbol) -> correlation value.
    """
    symbols = returns.columns.tolist()
    lag_corrs = {}

    for source, target in permutations(symbols, 2):
        # Align: source at time t, target at time t+1
        source_today = returns[source].iloc[:-1].values
        target_tomorrow = returns[target].iloc[1:].values

        # Build a temporary aligned DataFrame for Pearson correlation
        aligned = pd.DataFrame({"source": source_today, "target": target_tomorrow})
        corr_val = aligned["source"].corr(aligned["target"])
        lag_corrs[(source, target)] = round(corr_val, 6)

    return lag_corrs
