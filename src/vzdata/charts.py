"""One function per chart. Each is drawn twice, for light and dark backgrounds."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

from .style import THEMES, Theme, end_dot, end_label, new_figure, themed
from .transform import REDENOMINATIONS

WORDS = [
    (1e18, "quintillion"),
    (1e15, "quadrillion"),
    (1e12, "trillion"),
    (1e9, "billion"),
    (1e6, "million"),
    (1e3, "thousand"),
]


def big_number(x: float) -> str:
    for size, word in WORDS:
        if x >= size:
            value = x / size
            return f"{value:,.0f} {word}" if value >= 10 else f"{value:,.1f} {word}".replace(".0 ", " ")
    return f"{x:,.0f}" if x >= 1 else f"{x:g}"


def log_axis_words(x: float, _pos=None) -> str:
    for size, word in WORDS:
        if x >= size:
            return f"{x / size:,.0f} {word}"
    return f"{x:,.0f}"


def percent_log(x: float, _pos=None) -> str:
    return f"{x:,.0f}%" if x >= 1 else f"{x:g}%"


# --- Oil production ------------------------------------------------------------------


def oil_production(df: pd.DataFrame, t: Theme):
    fig, ax = new_figure(
        "From 3 million barrels of oil a day to half a million",
        "Crude oil production, millions of barrels per day",
        "U.S. Energy Information Administration, International Energy Statistics (INTL.57-1-VEN-TBPD.A)",
        t,
    )
    col = "crude_oil_kbd"
    y = df[col] / 1000
    ax.plot(df["year"], y, color=t.series[0])
    ax.fill_between(df["year"], y, color=t.series[0], alpha=0.10, linewidth=0)
    recent = df[df["year"] >= 1990]
    peak = recent.loc[recent[col].idxmax()]
    trough = df[df["year"] > peak["year"]].nsmallest(1, col).iloc[0]
    drop = 1 - trough[col] / peak[col]
    for row in (peak, trough):
        end_dot(ax, row["year"], row[col] / 1000, t.series[0], t)
    ax.annotate(f"{int(peak['year'])}: {peak[col] / 1000:.1f} million", xy=(peak["year"], peak[col] / 1000),
                xytext=(0, 12), textcoords="offset points", ha="center", fontsize=10, color=t.text)
    ax.annotate(f"{int(trough['year'])}: {trough[col] / 1000:.2f} million\n{drop:.0%} below {int(peak['year'])}",
                xy=(trough["year"], trough[col] / 1000), xytext=(0, -30), textcoords="offset points",
                ha="center", fontsize=10, color=t.text)
    last = df.iloc[-1]
    end_label(ax, last["year"], last[col] / 1000, f"{int(last['year'])}: {last[col] / 1000:.2f} million", t)
    ax.set_ylim(0, y.max() * 1.15)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:g}M" if v else "0"))
    return fig


# --- 1. Official vs. independent monthly inflation -------------------------------


def inflation_bcv_vs_ovf(df: pd.DataFrame, t: Theme):
    fig, ax = new_figure(
        "Two answers to one question: how fast are prices rising?",
        "Monthly inflation, %: the central bank (BCV) vs. the independent Observatorio Venezolano de Finanzas (OVF)",
        "BCV and OVF, via observatoriodefinanzas.org",
        t,
    )
    # Shade the months where both estimates exist: the only span where they can be compared.
    both = df.dropna(subset=["bcv_pct", "ovf_pct"])
    if not both.empty:
        half_month = pd.Timedelta(days=15)
        ax.axvspan(both["month"].min() - half_month, both["month"].max() + half_month,
                   color=t.grid, alpha=0.6, linewidth=0, zorder=0)
        ax.text(both["month"].min() - half_month, 1.0, f" {len(both)} months with both estimates",
                transform=ax.get_xaxis_transform(), va="top", fontsize=9, color=t.text_secondary)
    series = [("bcv_pct", "Central bank (BCV)", t.series[0]), ("ovf_pct", "Independent (OVF)", t.series[1])]
    for col, label, color in series:
        s = df.dropna(subset=[col])
        ax.plot(s["month"], s[col], color=color, label=label)
        last = s.iloc[-1]
        end_dot(ax, last["month"], last[col], color, t)
        text = f"{label.split(' (')[0]}\n{last[col]:.1f}% ({last['month']:%b %Y})"
        if last["month"] == df["month"].max():
            end_label(ax, last["month"], last[col], text, t)
        else:
            # A series that ends early is labelled above its last point, clear of the other line.
            ax.annotate(text, xy=(last["month"], last[col]), xytext=(0, 12), textcoords="offset points",
                        ha="center", va="bottom", fontsize=10, color=t.text)
    # Never clip a month of falling prices: the floor goes below zero when the data does.
    low = min(0.0, df[["bcv_pct", "ovf_pct"]].min().min())
    ax.set_ylim(bottom=low - 2 if low < 0 else 0)
    ax.axhline(0, color=t.axis, linewidth=1)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:.0f}%"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=2)
    return fig


def inflation_gap(df: pd.DataFrame, t: Theme):
    s = df.dropna(subset=["gap_pts"])
    fig, ax = new_figure(
        "Where the two estimates disagree",
        "Independent (OVF) minus central bank (BCV) monthly inflation, percentage points",
        "BCV and OVF, via observatoriodefinanzas.org",
        t,
    )
    colors = [t.diverging_pos if g > 0 else t.diverging_neg for g in s["gap_pts"]]
    ax.bar(s["month"], s["gap_pts"], width=20, color=colors, edgecolor=t.surface, linewidth=2)
    ax.axhline(0, color=t.axis, linewidth=1)
    worst = s.loc[s["gap_pts"].abs().idxmax()]
    ax.annotate(
        f"{worst['month']:%b %Y}: OVF {worst['ovf_pct']:.1f}% vs. BCV {worst['bcv_pct']:.1f}%",
        xy=(worst["month"], worst["gap_pts"]),
        xytext=(0, 8 if worst["gap_pts"] > 0 else -14),
        textcoords="offset points",
        ha="center",
        fontsize=10,
        color=t.text,
    )
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:+.0f}" if v else "0"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax.legend(
        handles=[Patch(color=t.diverging_pos, label="Independent (OVF) higher"),
                 Patch(color=t.diverging_neg, label="Central bank (BCV) higher")],
        loc="lower left", bbox_to_anchor=(0, 1.0), ncols=2,
    )
    return fig


# --- 2. The bolivar against the dollar ------------------------------------------


def bolivar_per_dollar(df: pd.DataFrame, t: Theme):
    fig, ax = new_figure(
        "14 zeros: what one US dollar cost in bolivares",
        "Official rate, restated in pre-2008 bolivares (log scale: each gridline is 1,000× the one below)",
        "FRED series DEXVZUS (Federal Reserve Bank of St. Louis); redenomination dates from Venezuelan law",
        t,
    )
    fig.subplots_adjust(left=0.17)
    ax.plot(df["date"], df["rate_old_bolivares"], color=t.series[0])
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(base=1000))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.yaxis.set_major_formatter(FuncFormatter(log_axis_words))
    top = df["rate_old_bolivares"].max() * 30
    ax.set_ylim(df["rate_old_bolivares"].min() / 3, top)
    for i, (date, zeros) in enumerate(REDENOMINATIONS):
        ax.axvline(date, color=t.axis, linewidth=1, zorder=0)
        ax.text(date, top / 2 / 1000**i, f" {date:%b %Y}:\n {zeros} zeros removed", fontsize=9,
                color=t.text_secondary, va="top", ha="right" if i == 1 else "left",
                bbox={"facecolor": t.surface, "edgecolor": "none", "pad": 1})
    # The biggest one-day rise is not a market move: in February 2018 the official
    # series stops quoting the fixed rate (DIPRO, 10 bolivares fuertes) and starts
    # quoting the DICOM auction rate.
    rise = (df["rate_reported"] / df["rate_reported"].shift()).idxmax()
    switch = df.loc[rise]
    ax.annotate(
        f"{switch['date']:%b %Y}: the official rate\nswitches from a fixed rate\nto an auction rate",
        xy=(switch["date"], switch["rate_old_bolivares"]),
        xytext=(-10, 0), textcoords="offset points", ha="right", va="center",
        fontsize=9, color=t.text_secondary,
        bbox={"facecolor": t.surface, "edgecolor": "none", "pad": 1},
    )
    first, last = df.iloc[0], df.iloc[-1]
    end_dot(ax, last["date"], last["rate_old_bolivares"], t.series[0], t)
    end_label(ax, last["date"], last["rate_old_bolivares"], f"{big_number(last['rate_old_bolivares'])}\n({last['date']:%b %Y})", t)
    ax.annotate(
        f"{first['date']:%Y}: {first['rate_old_bolivares']:,.0f}",
        xy=(first["date"], first["rate_old_bolivares"]),
        xytext=(4, 10),
        textcoords="offset points",
        fontsize=10,
        color=t.text,
    )
    return fig


# --- 3. Inflation over the long run ----------------------------------------------


def inflation_long_run(df: pd.DataFrame, t: Theme):
    fig, ax = new_figure(
        "From ordinary inflation to hyperinflation",
        "Average consumer price inflation per year, % (log scale). Dashed: IMF projection",
        "IMF World Economic Outlook (DataMapper, series PCPIPCH)",
        t,
    )
    actual = df[~df["is_projection"]]
    proj = df[df["year"] >= actual["year"].max()]
    ax.plot(actual["year"], actual["inflation_pct"], color=t.series[0])
    ax.plot(proj["year"], proj["inflation_pct"], color=t.series[0], linestyle=(0, (2, 2)))
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(base=10))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.yaxis.set_major_formatter(FuncFormatter(percent_log))
    peak = actual.loc[actual["inflation_pct"].idxmax()]
    end_dot(ax, peak["year"], peak["inflation_pct"], t.series[0], t)
    end_label(ax, peak["year"], peak["inflation_pct"], f"{int(peak['year'])}: {peak['inflation_pct']:,.0f}%", t)
    last = df.iloc[-1]
    end_label(ax, last["year"], last["inflation_pct"], f"{int(last['year'])}: {last['inflation_pct']:,.0f}%\n(projection)", t)
    return fig


# --- 4. Income per person ---------------------------------------------------------


def gdp_per_capita(df: pd.DataFrame, t: Theme):
    fig, ax = new_figure(
        "The collapse of income per person",
        "GDP per person, constant 2015 US dollars",
        "World Bank, World Development Indicators (NY.GDP.PCAP.KD)",
        t,
    )
    col = "gdp_per_capita_2015usd"
    ax.plot(df["year"], df[col], color=t.series[0])
    ax.fill_between(df["year"], df[col], color=t.series[0], alpha=0.10, linewidth=0)
    recent = df[df["year"] >= 2000]
    peak = recent.loc[recent[col].idxmax()]
    trough = df[df["year"] > peak["year"]].nsmallest(1, col).iloc[0]
    drop = 1 - trough[col] / peak[col]
    for row, dy in ((peak, 10), (trough, -18)):
        end_dot(ax, row["year"], row[col], t.series[0], t)
    ax.annotate(f"{int(peak['year'])}: ${peak[col]:,.0f}", xy=(peak["year"], peak[col]), xytext=(0, 12),
                textcoords="offset points", ha="center", fontsize=10, color=t.text)
    ax.annotate(f"{int(trough['year'])}: ${trough[col]:,.0f}\n{drop:.0%} below {int(peak['year'])}",
                xy=(trough["year"], trough[col]), xytext=(0, -30), textcoords="offset points",
                ha="center", fontsize=10, color=t.text)
    last = df.iloc[-1]
    end_label(ax, last["year"], last[col], f"{int(last['year'])}: ${last[col]:,.0f}", t)
    ax.set_ylim(0, df[col].max() * 1.12)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"${v:,.0f}"))
    return fig


# --- 5. People displaced abroad ---------------------------------------------------


def displaced_abroad(df: pd.DataFrame, t: Theme):
    s = df[df["year"] >= 2014].fillna(0)
    fig, ax = new_figure(
        "Venezuelans who left and need protection abroad",
        "People from Venezuela counted by UNHCR, millions. The latest year is UNHCR's most recent count",
        "UNHCR Refugee Data Finder (api.unhcr.org)",
        t,
    )
    layers = [
        ("other_in_need_of_protection", "Other people in need of\ninternational protection", t.series[0]),
        ("asylum_seekers", "Asylum seekers", t.series[1]),
        ("refugees", "Refugees", t.series[2]),
    ]
    bottom = pd.Series(0.0, index=s.index)
    for col, label, color in layers:
        ax.bar(s["year"], s[col] / 1e6, bottom=bottom / 1e6, width=0.62, color=color,
               edgecolor=t.surface, linewidth=2, label=label)
        bottom += s[col]
    last = s.iloc[-1]
    ax.annotate(f"{last['total'] / 1e6:.1f} million", xy=(last["year"], last["total"] / 1e6), xytext=(0, 6),
                textcoords="offset points", ha="center", fontsize=10, color=t.text)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:.0f}M" if v else "0"))
    ax.set_xticks(s["year"])
    ax.tick_params(axis="x", labelsize=9)
    ax.legend(loc="upper left", reverse=True)
    return fig


# --- 6. Money sent home -------------------------------------------------------------


def remittances(df: pd.DataFrame, t: Theme):
    s = df[df["year"] >= 2000]
    fig, ax = new_figure(
        "Money sent home by Venezuelans abroad",
        "Personal remittances received, US$ billions (current dollars)",
        "World Bank, World Development Indicators (BX.TRF.PWKR.CD.DT)",
        t,
    )
    y = s["remittances_usd"] / 1e9
    ax.plot(s["year"], y, color=t.series[0])
    ax.fill_between(s["year"], y, color=t.series[0], alpha=0.10, linewidth=0)
    last = s.iloc[-1]
    end_dot(ax, last["year"], last["remittances_usd"] / 1e9, t.series[0], t)
    end_label(ax, last["year"], last["remittances_usd"] / 1e9, f"{int(last['year'])}: ${last['remittances_usd'] / 1e9:.1f}B", t)
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"${v:.0f}B" if v else "0"))
    return fig


# --- 7. Homicides ---------------------------------------------------------------------


def homicides(df: pd.DataFrame, t: Theme):
    fig, ax = new_figure(
        "Homicides per 100,000 people",
        "Intentional homicides recorded per year. Gaps are years with no figure",
        "World Bank, World Development Indicators, from UNODC (VC.IHR.PSRC.P5)",
        t,
    )
    col = "homicides_per_100k"
    full = df.set_index("year").reindex(range(df["year"].min(), df["year"].max() + 1))
    ax.plot(full.index, full[col], color=t.series[0])  # NaN years break the line, never interpolated
    peak = df.loc[df[col].idxmax()]
    end_dot(ax, peak["year"], peak[col], t.series[0], t)
    ax.annotate(f"{int(peak['year'])}: {peak[col]:.0f}", xy=(peak["year"], peak[col]), xytext=(0, 12),
                textcoords="offset points", ha="center", fontsize=10, color=t.text)
    last = df.iloc[-1]
    end_dot(ax, last["year"], last[col], t.series[0], t)
    end_label(ax, last["year"], last[col], f"{int(last['year'])}: {last[col]:.0f}", t)
    ax.set_ylim(0, df[col].max() * 1.15)
    return fig


# Numbered in story order: the cause, the fall, prices, the currency, whose
# numbers to trust, the people who left, the money they send, and violence.
CHARTS = {
    "01-oil-production": (oil_production, "oil_production"),
    "02-gdp-per-capita": (gdp_per_capita, "gdp_per_capita"),
    "03-inflation-long-run": (inflation_long_run, "inflation_annual_imf"),
    "04-bolivar-per-dollar": (bolivar_per_dollar, "bolivar_per_dollar_daily"),
    "05-inflation-bcv-vs-ovf": (inflation_bcv_vs_ovf, "inflation_monthly_bcv_vs_ovf"),
    "06-inflation-gap": (inflation_gap, "inflation_monthly_bcv_vs_ovf"),
    "07-displaced-abroad": (displaced_abroad, "displaced_abroad_unhcr"),
    "08-remittances": (remittances, "remittances"),
    "09-homicides": (homicides, "homicides_per_100k"),
}


def render_all(tables: dict[str, pd.DataFrame], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, (draw, table) in CHARTS.items():
        for theme in THEMES:
            with themed(theme):
                fig = draw(tables[table], theme)
                path = out_dir / f"{name}-{theme.name}.png"
                fig.savefig(path, dpi=200)
                plt.close(fig)
                written.append(path)
    return written
