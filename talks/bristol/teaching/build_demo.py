"""Rebuild the figures from the original monthly M4 split and AirPassengers."""
import argparse
import csv
from pathlib import Path
from urllib.request import urlretrieve

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from chronos import BaseChronosPipeline
from neuralforecast import NeuralForecast
from neuralforecast.models import NHITS
from neuralforecast.utils import AirPassengersDF
from fundamentals import draw_intro

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
HORIZON = 12
LOOKBACK = 60
CHECKPOINT = "amazon/chronos-2"
REVISION = "29ec3766d36d6f73f0696f85560a422f50e8498c"


def m4_split(cache, split):
    name = f"Monthly-{split.lower()}.csv"
    path = cache / name
    if not path.is_file():
        url = "https://raw.githubusercontent.com/Mcompetitions/M4-methods/master/Dataset"
        partial = path.with_suffix(".part")
        urlretrieve(f"{url}/{split}/{name}", partial)
        partial.replace(path)
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle)
        next(reader)
        for series, *row in reader:
            # The organisers pad shorter histories with empty trailing fields.
            while row and row[-1] == "":
                row.pop()
            yield series, np.asarray(row, dtype=np.float32)


def read_training(cache):
    names, lengths, observations = [], [], []
    for series, values in m4_split(cache, "Train"):
        if len(values) >= LOOKBACK + HORIZON:
            assert np.isfinite(values).all()
            names.append(series)
            lengths.append(len(values))
            observations.append(values)
    calendar = pd.date_range("1970-01-01", periods=max(lengths) + 18, freq="MS")
    index = np.concatenate([np.arange(n, dtype=np.int32) for n in lengths])
    frame = pd.DataFrame({
        "unique_id": pd.Categorical.from_codes(np.repeat(np.arange(len(names)), lengths), names),
        "ds": calendar.take(index),
        "y": np.concatenate(observations),
    })
    history = frame.loc[frame["unique_id"].eq("M1")].copy()
    history["unique_id"] = "M1"
    assert len(history) >= LOOKBACK + HORIZON
    return frame, history


def checked_result(stem, predictions, actual):
    predictions = predictions.sort_values("ds").reset_index(drop=True)
    assert len(predictions) == HORIZON and predictions.ds.is_unique, stem
    assert predictions.ds.tolist() == actual.ds.tolist(), stem
    assert np.isfinite(predictions.forecast).all(), stem
    predictions["actual"] = actual.y.to_numpy()
    predictions.to_csv(ASSETS / f"{stem}.csv", index=False)
    return predictions


def draw(name, history, next_dates, forecast=None, *, actual=None, series="AirPassengers", limits=None):
    passenger = series == "AirPassengers"
    shown = history.tail(60)
    past = shown.ds if passenger else np.arange(len(history)-len(shown)+1, len(history)+1)
    future = next_dates if passenger else np.arange(len(history)+1, len(history)+13)
    paired = name.startswith("chronos") or name in ("air_history", "m4_history")
    size = (6.4, 3.35) if paired else (10.8, 3.75)
    fig, ax = plt.subplots(figsize=size)
    # Fixed margins keep the axes aligned across datasets and actuals reveals.
    fig.subplots_adjust(left=.19 if paired else .105, right=.98, bottom=.21, top=.96)
    ax.axvspan(future[0], future[-1], color="#f2eee7", zorder=0)
    ax.axvline(past.iloc[-1] if passenger else past[-1], color="#62676c", ls=":", lw=1.6)
    ax.plot(past, shown.y, color="#263743", lw=2.5)
    if forecast is not None:
        ax.plot(future, forecast, color="#ac471d", lw=2.8, marker="o", ms=3)
    if actual is not None:
        ax.plot(future, actual, color="#00796a", lw=2.5, ls="--")
    ax.set(xlim=(past.iloc[0] if passenger else past[0], future[-1]), ylim=limits)
    if passenger:
        ticks = pd.date_range("1955-01-01", "1960-01-01", freq="YS")
        ax.set_xticks(ticks, [str(t.year) for t in ticks])
    ax.set_xlabel("Month" if passenger else "Month index", fontsize=13)
    ax.set_ylabel("Passengers (thousands)" if passenger else "M1 value (series units)", fontsize=13)
    ax.tick_params(labelsize=12, length=0, pad=4)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="y", color="#d9dfe0", lw=0.8)
    ax.set_axisbelow(True)
    fig.savefig(ASSETS / f"{name}.svg")
    plt.close(fig)


def main(cache):
    ASSETS.mkdir(exist_ok=True)
    draw_intro()
    cache.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(3)
    air = AirPassengersDF.copy()
    air["unique_id"] = "AirPassengers"
    air["ds"] = air.ds.dt.to_period("M").dt.to_timestamp()
    assert air.ds.tolist() == list(pd.date_range("1949-01-01", periods=144, freq="MS"))
    air_history, air_test = air.iloc[:-12].copy(), air.iloc[-12:].copy()
    m4_train, m4_history = read_training(cache)
    print("M4 eligible series:", m4_train.unique_id.nunique(), "training rows:", len(m4_train), flush=True)

    # All optimisation windows come from the organisers' training file.
    net = NHITS(
        h=12, input_size=60, max_steps=2000, batch_size=32,
        stack_types=["identity"] * 3, n_blocks=[1, 1, 1],
        mlp_units=[[256, 256]] * 3, n_pool_kernel_size=[1, 1, 1],
        n_freq_downsample=[12, 4, 1], scaler_type="standard",
        random_seed=42, accelerator="cpu", logger=False,
        enable_progress_bar=False, enable_checkpointing=False,
    )
    model = NeuralForecast(models=[net], freq="MS")
    model.fit(df=m4_train)
    transferred = model.predict(df=air_history).rename(columns={"NHITS": "forecast"})
    transfer_air = checked_result("nhits_air", transferred[["ds", "forecast"]], air_test)
    print("Completed 2,000 NHITS optimisation steps", flush=True)

    chronos = BaseChronosPipeline.from_pretrained(CHECKPOINT, revision=REVISION, device_map="cpu")

    def forecast(history):
        raw = chronos.predict_df(history, prediction_length=12, quantile_levels=[0.5],
                                 id_column="unique_id", timestamp_column="ds", target="y")
        return raw[["ds", "0.5"]].rename(columns={"0.5": "forecast"})

    m4_forecast = forecast(m4_history)
    air_forecast = forecast(air_history)
    test_values = next(values for series, values in m4_split(cache, "Test") if series == "M1")
    assert len(test_values) == 18
    next_dates = pd.date_range(m4_history.ds.iloc[-1], periods=13, freq="MS")[1:]
    m4_test = pd.DataFrame({"ds": next_dates, "y": test_values[:12]})
    m4_output = checked_result("chronos_m4", m4_forecast, m4_test)
    air_output = checked_result("chronos_air", air_forecast, air_test)
    draw_results(air_history, air_test, m4_history, m4_test, transfer_air, air_output, m4_output)
    print("Verified all 36 forecasts and their dates.", flush=True)


def draw_results(air_history, air_test, m4_history, m4_test, transfer_air, air_output, m4_output):
    bounds = np.concatenate([air_history.tail(60).y, air_test.y, transfer_air.forecast, air_output.forecast])
    pad = np.ptp(bounds) * 0.08
    limits = (min(bounds) - pad, max(bounds) + pad)
    air_dates = air_test.ds.to_numpy()
    draw("air_history", air_history, air_dates, limits=limits)
    draw("nhits_air", air_history, air_dates, transfer_air.forecast, limits=limits)
    draw("chronos_air", air_history, air_dates, air_output.forecast, limits=limits)
    m4_values = np.concatenate([m4_history.tail(60).y, m4_output.forecast, m4_test.y])
    margin = np.ptp(m4_values) * .08
    m4_limits = (m4_values.min()-margin, m4_values.max()+margin)
    for name, output in (("nhits_air", transfer_air), ("chronos_air", air_output)):
        draw(name + "_actual", air_history, air_dates, output.forecast, actual=air_test.y, limits=limits)
    for suffix, actual in (("", None), ("_actual", m4_test.y)):
        draw("chronos_m4" + suffix, m4_history, m4_test.ds.to_numpy(), m4_output.forecast,
             actual=actual, series="M1", limits=m4_limits)
    draw("m4_history", m4_history, m4_test.ds.to_numpy(), series="M1", limits=m4_limits)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "africast-m4")
    main(parser.parse_args().cache.resolve())

