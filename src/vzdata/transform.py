"""Turn the raw downloads into tidy tables (written to data/processed/)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

# FRED already expresses pre-2008 rates in "bolivares fuertes" (the 2008 currency),
# so its year-2000 value is 0.65 instead of about 650. Multiplying by 1,000 puts
# the whole series back in the original, pre-2008 bolivares.
FRED_2008_REBASE = 1_000

# Venezuela removed zeros from its currency three times.
REDENOMINATIONS = (
    (pd.Timestamp("2008-01-01"), 3),
    (pd.Timestamp("2018-08-20"), 5),
    (pd.Timestamp("2021-10-01"), 6),
)


def inflation_monthly(raw: Path) -> pd.DataFrame:
    """Central bank (BCV) vs. independent (OVF) monthly inflation, one row per month."""
    df = pd.read_csv(raw)
    df["month"] = pd.PeriodIndex(df["periodo"], freq="M").to_timestamp()
    wide = df.pivot(index="month", columns="serie", values="variacion_mensual_pct")
    wide = wide.rename(columns={"BCV": "bcv_pct", "OVF": "ovf_pct"})
    flags = df[df["serie"] == "BCV"].set_index("month")["marca_bcv"].rename("bcv_flag")
    out = wide.join(flags).sort_index()
    out["gap_pts"] = out["ovf_pct"] - out["bcv_pct"]
    return out.reset_index()


def detect_redenominations(rates: pd.Series, threshold: float = 1e-3) -> list[tuple[pd.Timestamp, int]]:
    """Find day-over-day drops so large they can only be zeros being removed.

    Returns (date, zeros_removed) pairs. Real devaluations push the rate *up*,
    so only a collapse below `threshold` of the previous value counts.
    """
    ratio = rates / rates.shift()
    jumps = ratio[ratio < threshold]
    return [(date, round(-math.log10(r))) for date, r in jumps.items()]


def bolivar_per_dollar(raw: Path) -> pd.DataFrame:
    """Daily official rate, restated in pre-2008 bolivares so the whole history is comparable."""
    df = pd.read_csv(raw, na_values=[".", ""])
    df.columns = ["date", "rate_reported"]
    df["date"] = pd.to_datetime(df["date"])
    df = df.dropna().set_index("date").sort_index()

    jumps = detect_redenominations(df["rate_reported"])
    factor = pd.Series(float(FRED_2008_REBASE), index=df.index)
    for date, zeros in jumps:
        factor[factor.index >= date] *= 10**zeros
    df["rate_old_bolivares"] = df["rate_reported"] * factor
    return df.reset_index()


def imf_inflation(raw: Path, first_projection_year: int) -> pd.DataFrame:
    values = json.loads(raw.read_text())["values"]["PCPIPCH"]["VEN"]
    df = pd.DataFrame({"year": [int(y) for y in values], "inflation_pct": list(values.values())})
    df["is_projection"] = df["year"] >= first_projection_year
    return df.sort_values("year").reset_index(drop=True)


def world_bank(raw: Path, name: str) -> pd.DataFrame:
    rows = json.loads(raw.read_text())[1]
    df = pd.DataFrame({"year": [int(r["date"]) for r in rows], name: [r["value"] for r in rows]})
    return df.dropna().sort_values("year").reset_index(drop=True)


def eia_oil_production(raw: Path) -> pd.DataFrame:
    """Annual crude oil production, thousand barrels per day (one EIA bulk series)."""
    series = json.loads(raw.read_text())
    rows = [(int(year), value) for year, value in series["data"] if isinstance(value, (int, float))]
    df = pd.DataFrame(rows, columns=["year", "crude_oil_kbd"])
    return df.sort_values("year").reset_index(drop=True)


def unhcr_displacement(raw: Path) -> pd.DataFrame:
    items = json.loads(raw.read_text())["items"]
    df = pd.DataFrame(items)[["year", "refugees", "asylum_seekers", "oip"]]
    df = df.rename(columns={"oip": "other_in_need_of_protection"})
    for col in ["refugees", "asylum_seekers", "other_in_need_of_protection"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")  # "-" = category not reported yet
    df["total"] = df[["refugees", "asylum_seekers", "other_in_need_of_protection"]].sum(axis=1)
    return df.sort_values("year").reset_index(drop=True)


def build_all(raw_dir: Path, out_dir: Path, first_projection_year: int) -> dict[str, pd.DataFrame]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tables = {
        "oil_production": eia_oil_production(raw_dir / "eia_INTL.57-1-VEN-TBPD.A.json"),
        "inflation_monthly_bcv_vs_ovf": inflation_monthly(raw_dir / "ovf_inflation.csv"),
        "bolivar_per_dollar_daily": bolivar_per_dollar(raw_dir / "fred_DEXVZUS.csv"),
        "inflation_annual_imf": imf_inflation(raw_dir / "imf_PCPIPCH_VEN.json", first_projection_year),
        "gdp_per_capita": world_bank(raw_dir / "wb_NY.GDP.PCAP.KD.json", "gdp_per_capita_2015usd"),
        "homicides_per_100k": world_bank(raw_dir / "wb_VC.IHR.PSRC.P5.json", "homicides_per_100k"),
        "remittances": world_bank(raw_dir / "wb_BX.TRF.PWKR.CD.DT.json", "remittances_usd"),
        "displaced_abroad_unhcr": unhcr_displacement(raw_dir / "unhcr_population_VEN.json"),
    }
    for name, df in tables.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)
    return tables
