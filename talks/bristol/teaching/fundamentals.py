"""Build the introductory charts from the same passenger history as the demos."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from neuralforecast.utils import AirPassengersDF


def draw_feature_reveals(past, out):
    """Annotate the same observed line, keeping the axes fixed on each click."""
    view = past.tail(60).reset_index(drop=True)
    navy, blue, amber = "#212B49", "#2A6083", "#a15a06"
    fig, ax = plt.subplots(figsize=(10.8, 3.75))
    fig.subplots_adjust(left=.105, right=.985, top=.96, bottom=.19)
    ax.plot(view.ds, view.y, color=navy, lw=2.2)
    horizon_start = past.ds.iloc[-1] + pd.offsets.MonthBegin()
    horizon_end = horizon_start + pd.DateOffset(months=12)
    ax.set(xlim=(pd.Timestamp("1954-12-01"), horizon_end), ylim=(160, 660))
    ticks = pd.date_range(view.ds.iloc[0], horizon_start, freq="YS")
    ax.set_xticks(ticks, [str(date.year) for date in ticks])
    ax.set_xlabel("Month", fontsize=13)
    ax.set_ylabel("Passengers (thousands)", fontsize=13)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#d9dfe5", lw=.8)
    ax.spines[["left", "right", "top"]].set_visible(False)
    ax.tick_params(length=0, labelsize=13, pad=6)

    def label(words, point, position):
        ax.annotate(words, xy=point, xytext=position, fontsize=12, color=navy,
                    bbox=dict(boxstyle="round,pad=.18", fc="white", ec="none"),
                    arrowprops=dict(arrowstyle="-", color=blue, lw=1.2))

    fig.savefig(out / "feature-base.svg")
    jan = view.iloc[0]
    ax.scatter(jan.ds, jan.y, color=blue, s=55, zorder=4)
    label("Index: January 1955", (jan.ds, jan.y), (pd.Timestamp("1955-01-01"), 178))
    fig.savefig(out / "feature-index.svg")

    quarter = view.iloc[12:15]
    ax.scatter(quarter.ds, quarter.y, color=blue, s=40, zorder=4)
    feb = quarter.iloc[1]
    label("Target: monthly airline passengers\nFrequency: one count per month", (feb.ds, feb.y),
          (pd.Timestamp("1955-03-01"), 495))
    fig.savefig(out / "feature-frequency.svg")

    annual = view.groupby(view.ds.dt.year).y.mean()
    midyear = pd.to_datetime([f"{year}-07-01" for year in annual.index])
    ax.plot(midyear, annual.values, ls="--", lw=2.3, color=blue)
    label("Trend: the annual average rises", (midyear[-2], annual.iloc[-2]),
          (pd.Timestamp("1957-08-01"), 209))
    fig.savefig(out / "feature-trend.svg")

    peaks = view.loc[view.groupby(view.ds.dt.year).y.idxmax()]
    ax.scatter(peaks.ds, peaks.y, color=amber, s=48, zorder=4)
    peak = peaks.iloc[-2]
    label("Seasonality: summer peaks recur", (peak.ds, peak.y),
          (pd.Timestamp("1957-02-01"), 618))
    fig.savefig(out / "feature-seasonality.svg")

    ax.axvspan(horizon_start, horizon_end, color="#f4e3be", zorder=0)
    ax.axvline(horizon_start, color=amber, lw=1.4, ls="--")
    ax.text(horizon_start + (horizon_end - horizon_start) / 2, 455,
            "Forecast horizon\n12 months\nJan–Dec 1960", ha="center", va="center",
            fontsize=11.5, fontweight="semibold", color=navy, linespacing=1.45)
    fig.savefig(out / "feature-horizon.svg")
    plt.close(fig)


def draw_intro():
    out = Path(__file__).resolve().parent / "assets"
    air = AirPassengersDF.copy()
    air["ds"] = air.ds.dt.to_period("M").dt.to_timestamp()
    past, future = air.iloc[:-12], air.iloc[-12:]
    draw_feature_reveals(past, out)
    month = np.arange(len(past))
    slope, intercept = np.polyfit(month, past.y, 1)
    timeline = np.arange(len(air))
    fitted = intercept + slope * timeline
    print(f"Intercept {intercept:.3f}, slope {slope:.3f}, July trend {fitted[-6]:.3f}")
    navy, blue, amber = "#212B49", "#2A6083", "#a15a06"
    # A seasonal random walk with drift on the log scale. Resample centred
    # year-over-year innovations estimated only from the observed history.
    annual_change = np.log(past.y.to_numpy()[12:] / past.y.to_numpy()[:-12])
    drift = annual_change.mean()
    rng = np.random.default_rng(42)
    noise = rng.choice(annual_change - drift, size=(4000, 12))
    paths = past.y.tail(12).to_numpy() * np.exp(drift + noise)
    q025, q10, median, q90, q975 = np.quantile(paths, [.025, .10, .50, .90, .975], axis=0)
    top = max(660, paths[:20].max() + 35, q975.max() + 35)
    for name in ("history", "one", "many", "ribbons", "features", "trend-history", "trend"):
        fig, ax = plt.subplots(figsize=(10.8, 3.75))
        fig.subplots_adjust(left=.105, right=.985, top=.96, bottom=.19)
        view = past if name.startswith("trend") else past.tail(60)
        ax.plot(view.ds, view.y, color=navy, lw=2.4)
        ax.grid(axis="y", color="#d9dfe5", lw=.8)
        ax.set_axisbelow(True)
        ax.spines[["left", "right", "top"]].set_visible(False)
        ax.tick_params(length=0, pad=6, labelsize=13)
        ax.set_xlabel("Month", fontsize=13)
        ax.set_ylabel("Passengers (thousands)", fontsize=13)
        ax.set_ylim(70 if name.startswith("trend") else 180, 660 if name.startswith("trend") else top)
        ax.set_xlim(view.ds.iloc[0], future.ds.iloc[-1])
        ax.axvspan(future.ds.iloc[0], future.ds.iloc[-1], color="#f5efe3", zorder=0)
        ax.axvline(view.ds.iloc[-1], color="#737c83", ls=":", lw=1.3)
        if name in ("one", "many"):
            for path in paths[:1 if name == "one" else 20]:
                ax.plot(future.ds, path, color=amber, lw=1.7, alpha=1 if name == "one" else .28)
        if name == "ribbons":
            ax.fill_between(future.ds, q025, q975, color="#c6dae3")
            ax.fill_between(future.ds, q10, q90, color="#78a8bd")
            ax.plot(future.ds, median, color=navy, lw=2)
        if name == "features":
            for year in (1955, 1956, 1957, 1958, 1959):
                group = view[view.ds.dt.year == year]
                high = group.loc[group.y.idxmax()]
                ax.scatter(high.ds, high.y, s=55, color=amber, zorder=3)
        if name == "trend":
            ax.plot(past.ds, fitted[:len(past)], lw=2.4, color=blue)
            ax.plot(future.ds, fitted[len(past):], lw=2.4, color=blue, ls="--")
        fig.savefig(out / f"intro-{name}.svg")
        plt.close(fig)


if __name__ == "__main__":
    draw_intro()
