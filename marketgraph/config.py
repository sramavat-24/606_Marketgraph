# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

import os

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH: str = os.path.join(BASE_DIR, "global_financial_markets_2000_Now.csv")

# ---------------------------------------------------------------------------
# Target assets
# ---------------------------------------------------------------------------

TARGET_SYMBOLS: list[str] = ["^GSPC", "^IXIC", "BZ=F", "GC=F", "EURUSD=X"]

SYMBOL_LABELS: dict[str, str] = {
    "^GSPC":    "S&P500",
    "^IXIC":    "NASDAQ",
    "BZ=F":     "Brent Crude",
    "GC=F":     "Gold",
    "EURUSD=X": "EUR/USD",
}

# ---------------------------------------------------------------------------
# Data cleaning
# ---------------------------------------------------------------------------

# Maximum number of consecutive missing days to forward-fill
FFILL_LIMIT: int = 3

# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

# Minimum absolute lagged correlation required to create a directed edge
CORRELATION_THRESHOLD: float = 0.03
