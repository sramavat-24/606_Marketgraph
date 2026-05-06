# AI Disclosure Statement
# I used Claude as a technical assistant specifically for debugging and refining existing code segments. All core logic, architectural design, and the initial approach were developed and implemented entirely by the author. Furthermore, all source code, inline comments, and documentation (README) were manually authored without generative assistance.

import pandas as pd
from config import DATA_PATH, TARGET_SYMBOLS, FFILL_LIMIT


def load_prices() -> pd.DataFrame:
    """
    Load close prices for target symbols from the CSV.

    Returns a wide DataFrame: index=date, columns=symbols, values=close price.
    Dates with no data for any target symbol after cleaning are dropped.
    """
    df = _read_raw()
    df = _filter_targets(df)
    df = _pivot_to_wide(df)
    df = _clean(df)
    return df


def _read_raw() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["date"], usecols=["date", "close", "symbol"])
    return df


def _filter_targets(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["symbol"].isin(TARGET_SYMBOLS)].copy()


def _pivot_to_wide(df: pd.DataFrame) -> pd.DataFrame:
    wide = df.pivot_table(index="date", columns="symbol", values="close", aggfunc="last")
    wide.sort_index(inplace=True)
    return wide


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    # Forward-fill short gaps (weekends, holidays) up to FFILL_LIMIT days
    df = df.ffill(limit=FFILL_LIMIT)
    # Drop rows where any target symbol still has NaN (early data gaps)
    df = df.dropna()
    return df
