"""Score the saved backtest forecasts: data/results.json, data/results.md and figures/."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from .backtest import N_ORIGINS, STEP, origins_for
from .config import BACKTEST_DIR, CITIES, DATA, FIGURES, HORIZON, QUANTILES
from .data import city_frame, load_daily
from .models import ALL_MODELS, GBM, LABELS

COLORS = {
    "lightgbm": "#257de0", "chronos_bolt_small": "#f47230", "chronos_bolt_base": "#00b894",
    "timesfm_2p5": "#f2a600", "seasonal_naive": "#ee7fac", "persistence": "#008a17",
    "climatology": "#6a4ce2",
}
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
METRICS = ["MAE", "RMSE", "MASE", "CRPS", "coverage80"]
KEYS = ["origin", "city", "h"]


def load_forecasts() -> pd.DataFrame:
    frames = [pd.read_csv(BACKTEST_DIR / f"{m}.csv", parse_dates=["origin", "date"]).assign(model=m)
              for m in ALL_MODELS if (BACKTEST_DIR / f"{m}.csv").exists()]
    rows = pd.concat(frames).drop_duplicates(["model", *KEYS], keep="last")
    # The evaluated window is the latest set of origins that every model has finished.
    end = rows.groupby("model")["origin"].max().min() + pd.Timedelta(days=HORIZON)
    rows = rows[rows["origin"].isin(origins_for(end))].reset_index(drop=True)
    expected = N_ORIGINS * HORIZON * len(CITIES)
    counts = rows.groupby("model").size()
    if (counts != expected).any():
        raise SystemExit(f"Incomplete backtest, expected {expected} rows per model:\n{counts}")
    return rows


def add_losses(rows: pd.DataFrame) -> pd.DataFrame:
    error = rows["y"] - rows["point"]
    pinball = [np.maximum(q * d, (q - 1) * d)
               for q in QUANTILES for d in [rows["y"] - rows[f"q{int(q * 100)}"]]]
    return rows.assign(
        ae=error.abs(), se=error**2, ase=error.abs() / rows["scale"],
        crps=2 * np.mean(pinball, axis=0), covered=rows["y"].between(rows["q10"], rows["q90"]))


def summarise(rows: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    out = rows.groupby(by, sort=False)[["ae", "se", "ase", "crps", "covered"]].mean()
    out["se"] = np.sqrt(out["se"])
    out.columns = METRICS
    return out


def dm_test(loss_a: np.ndarray, loss_b: np.ndarray, h: int) -> tuple[float, float]:
    """Two-sided Diebold-Mariano test with the Harvey-Leybourne-Newbold correction.

    Negative statistics favour model a. Origins are STEP days apart, so forecasts
    overlap by k-1 origins with k = ceil(h / STEP); for h <= 7 that is no overlap.
    """
    d = loss_a - loss_b
    n, k = len(d), int(np.ceil(h / STEP))
    centred = d - d.mean()
    variance = np.mean(centred**2) + 2 * sum(np.sum(centred[j:] * centred[:-j]) / n for j in range(1, k))
    if variance <= 0:
        return float("nan"), float("nan")
    correction = np.sqrt((n + 1 - 2 * k + k * (k - 1) / n) / n)
    stat = correction * d.mean() / np.sqrt(variance / n)
    return float(stat), float(2 * stats.t.sf(abs(stat), df=n - 1))


def dm_table(rows: pd.DataFrame) -> pd.DataFrame:
    models = list(rows["model"].unique())
    pairs = [(m, "seasonal_naive") for m in models if m != "seasonal_naive"]
    pairs += [(m, GBM) for m in models if m.startswith("chronos")]
    out = []
    for h in (1, HORIZON):
        at_h = rows[rows["h"] == h]
        for city in [*CITIES, "Both"]:
            part = at_h if city == "Both" else at_h[at_h["city"] == city]
            # "Both" averages the two cities at each origin, giving one series of losses.
            loss = part.pivot_table(index="origin", columns="model", values="ae")
            for a, b in pairs:
                stat, p = dm_test(loss[a].to_numpy(), loss[b].to_numpy(), h)
                out.append(dict(h=h, city=city, model=a, versus=b, stat=stat, p=p,
                                mae_difference=float((loss[a] - loss[b]).mean())))
    return pd.DataFrame(out)


def md_table(header: list[str], body: list[list[str]]) -> str:
    align = ["---"] + ["---:"] * (len(header) - 1)
    return "\n".join("| " + " | ".join(r) + " |" for r in [header, align, *body])


def metric_table(table: pd.DataFrame) -> str:
    body = [[LABELS[m], f"{r.MAE:.2f}", f"{r.RMSE:.2f}", f"{r.MASE:.3f}", f"{r.CRPS:.2f}", f"{r.coverage80:.1%}"]
            for m, r in table.sort_values("MASE").iterrows()]
    return md_table(["Model", "MAE", "RMSE", "MASE", "CRPS", "80% coverage"], body)


def dm_cell(stat: float, p: float) -> str:
    if np.isnan(stat):
        return "identical"
    return f"{stat:.2f} (p<0.001)" if p < 0.001 else f"{stat:.2f} (p={p:.3f})"


def write_markdown(rows, overall, per_city, per_h, dm, meta) -> None:
    lines = [
        "# Backtest results", "",
        f"{meta['n_origins']} weekly origins from {meta['first_origin']} to {meta['last_origin']}, horizons 1-7 days, "
        f"{meta['rows_per_model']} forecasts per model. MAE, RMSE and CRPS are in µg/m³; lower is better.", "",
        "MASE divides each error by the in-sample seasonal-naive MAE before that origin. CRPS is approximated as "
        "twice the mean pinball loss at the 0.1, 0.5 and 0.9 quantiles, the same grid for every model. "
        "Coverage should be close to 80%. Tables are sorted by MASE.", "",
        "## Both cities, all horizons", "", metric_table(overall), "",
    ]
    for city in CITIES:
        lines += [f"## {city}, all horizons", "", metric_table(per_city.loc[city]), ""]
    for city in CITIES:
        wide = per_h.loc[city]["MAE"].unstack("h")
        wide = wide.loc[overall.sort_values("MASE").index]
        lines += [f"## {city}, MAE by horizon (days)", "",
                  md_table(["Model", *map(str, wide.columns)],
                           [[LABELS[m], *(f"{v:.2f}" for v in r)] for m, r in wide.iterrows()]), ""]
    lines += [
        "## Diebold-Mariano tests", "",
        "Absolute-error loss, Harvey-Leybourne-Newbold correction, two-sided p-values from t(n-1), "
        f"n = {meta['n_origins']} origins. A negative statistic means the first model has the lower error. "
        "\"Both\" averages the two cities' losses at each origin. P-values are not adjusted for multiple comparisons. "
        "At horizon 7, persistence and seasonal naive copy the same day, so they are identical.", ""]
    for h in (1, HORIZON):
        body = []
        part = dm[dm["h"] == h]
        for (a, b), group in part.groupby(["model", "versus"], sort=False):
            cells = group.set_index("city")
            body.append([f"{LABELS[a]} vs {LABELS[b]}",
                         *(dm_cell(cells.loc[c, "stat"], cells.loc[c, "p"]) for c in [*CITIES, "Both"])])
        lines += [f"### Horizon {h}", "", md_table(["Comparison", *CITIES, "Both"], body), ""]
    (DATA / "results.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def style(ax) -> None:
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=0)


def spread(values: dict[str, float], gap: float) -> dict[str, float]:
    """Move end labels apart until neighbours are at least gap away from each other."""
    names = sorted(values, key=values.get)
    spots = np.array([values[n] for n in names], float)
    for _ in range(500):
        for i in range(len(spots) - 1):
            short = gap - (spots[i + 1] - spots[i])
            if short > 0:
                spots[i] -= short / 2
                spots[i + 1] += short / 2
    return dict(zip(names, spots))


def plot_mae(per_h: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, len(CITIES), figsize=(12, 5.2))
    models = [m for m in COLORS if m in per_h.index.get_level_values("model")]
    for ax, city in zip(axes, CITIES):
        wide = per_h.loc[city]["MAE"].unstack("h")
        ends = {m: wide.loc[m].iloc[-1] for m in models}
        low, high = wide.min().min(), wide.max().max()
        spots = spread(ends, (high - low) * 0.055)
        for m in models:
            ax.plot(wide.columns, wide.loc[m], color=COLORS[m], linewidth=2, marker="o", markersize=5)
            ax.annotate(LABELS[m], (HORIZON, ends[m]), xytext=(HORIZON + 0.5, spots[m]), textcoords="data",
                        fontsize=8.5, color=INK, va="center",
                        arrowprops=dict(arrowstyle="-", color=COLORS[m], linewidth=1, relpos=(0, 0.5), shrinkA=1, shrinkB=3))
        style(ax)
        ax.set_title(city, loc="left", color=INK, fontsize=12)
        ax.set_xlabel("Days ahead", color=MUTED)
        ax.set_xticks(range(1, HORIZON + 1))
        ax.set_xlim(0.8, HORIZON + 2.7)
    axes[0].set_ylabel("MAE (µg/m³)", color=MUTED)
    fig.suptitle("Forecast error by horizon", x=0.01, ha="left", color=INK, fontsize=14)
    fig.tight_layout()
    fig.savefig(FIGURES / "mae_by_horizon.png", dpi=150)
    plt.close(fig)


def plot_fans(rows: pd.DataFrame, model: str) -> None:
    """Origins at fixed positions in the test year, chosen without looking at the errors."""
    daily = load_daily()
    origins = sorted(rows["origin"].unique())
    picks = [origins[i] for i in (4, 21, 38)]
    fig, axes = plt.subplots(len(CITIES), len(picks), figsize=(13, 6.4))
    for row, city in zip(axes, CITIES):
        history = city_frame(daily, city)["pm25"]
        for ax, origin in zip(row, picks):
            f = rows[(rows.model == model) & (rows.city == city) & (rows.origin == origin)].sort_values("h")
            past = history.loc[origin - pd.Timedelta(days=28):origin]
            ax.plot(past.index, past, color=INK, linewidth=1.8, label="CAMS PM2.5")
            ax.plot(f["date"], f["y"], color=INK, linewidth=1.8, linestyle=":", label="CAMS PM2.5 after the origin")
            ax.fill_between(f["date"], f["q10"], f["q90"], color=COLORS[model], alpha=0.22, linewidth=0, label="80% interval")
            ax.plot(f["date"], f["point"], color=COLORS[model], linewidth=2, label=f"{LABELS[model]} forecast")
            ax.axvline(origin, color="#c2c2c2", linewidth=1)
            style(ax)
            ax.set_ylim(bottom=0)
            ax.set_title(f"{city}, origin {origin:%d %b %Y}", loc="left", fontsize=10, color=INK)
            ax.xaxis.set_major_locator(matplotlib.dates.DayLocator(interval=10))
            ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
        row[0].set_ylabel("PM2.5 (µg/m³)", color=MUTED)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, labelcolor=INK)
    fig.suptitle("Example seven-day forecasts", x=0.01, ha="left", color=INK, fontsize=14)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(FIGURES / "fan_charts.png", dpi=150)
    plt.close(fig)


def records(table: pd.DataFrame) -> list[dict]:
    return json.loads(table.reset_index().to_json(orient="records", double_precision=6))


def main() -> None:
    rows = add_losses(load_forecasts())
    overall = summarise(rows, ["model"])
    per_city = summarise(rows, ["city", "model"])
    per_h = summarise(rows, ["city", "model", "h"])
    dm = dm_table(rows)
    best = overall["MASE"].idxmin()
    origins = sorted(rows["origin"].unique())
    meta = {
        "n_origins": len(origins), "first_origin": f"{origins[0]:%Y-%m-%d}", "last_origin": f"{origins[-1]:%Y-%m-%d}",
        "rows_per_model": int(len(rows) / rows["model"].nunique()),
        "best_model": best, "best_model_rule": "lowest mean MASE over both cities and all horizons",
    }
    results = {**meta, "overall": records(overall), "by_city": records(per_city),
               "by_city_horizon": records(per_h), "diebold_mariano": records(dm.set_index("h"))}
    (DATA / "results.json").write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n")
    write_markdown(rows, overall, per_city, per_h, dm, meta)
    FIGURES.mkdir(exist_ok=True)
    plot_mae(per_h)
    plot_fans(rows, best)
    print((DATA / "results.md").read_text(encoding="utf-8"))
    print("Best model:", best)


if __name__ == "__main__":
    main()
