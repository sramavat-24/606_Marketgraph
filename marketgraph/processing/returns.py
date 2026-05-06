# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

import pandas as pd


def compute_daily_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """
    Compute daily percentage returns from close prices.

    ret[t] = (price[t] - price[t-1]) / price[t-1]

    Returns a DataFrame of the same shape minus the first row.
    """
    returns = prices.pct_change().dropna()
    return returns
