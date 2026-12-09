#!/usr/bin/env python3
"""Charts and calculations for a house heated by a wood-gasification boiler.

Reads data/*.csv and data/params.json, writes charts/*.png and prints the numbers.
Usage: python analysis/charts.py [--test]
"""
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
_RAW = json.loads((ROOT / "data/params.json").read_text(encoding="utf-8"))
P = {k: v["value"] for k, v in _RAW.items()}
BAND = {k: v["band"] for k, v in _RAW.items() if "band" in v}

RHO, CP = 0.99, 4.18  # water: kg/l, kJ/(kg K)
C_TANK = P["dhw_l"] * RHO * CP / 3600  # tank heat capacity, kWh/K
KWH_KG = P["heat_kwh_kg"] * P["efficiency"]  # heat delivered per kg of wood
W_T = np.arange(0, 100, 10)  # water density table, degC -> kg/m3
W_RHO = np.array([999.84, 999.70, 998.21, 995.65, 992.22, 988.04, 983.20, 977.76, 971.79, 965.30])
BURN_END = pd.Timestamp("2026-12-08 17:23:45")  # chamber photo: the afternoon loads are burnt out

INK, MUTED = "#191919", "#666666"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"  # fixed order, validated


def tank_kwh(t):
    """Heat stored in the hot-water tank above the cold-water temperature."""
    return C_TANK * (np.asarray(t, float) - P["cold_c"])


def litres_at_use(t):
    """Litres of water at use temperature the tank gives, with the layer-mixing factor."""
    t = np.asarray(t, float)
    full = P["layer_factor"] * P["dhw_l"] * (t - P["cold_c"]) / (P["use_c"] - P["cold_c"])
    return np.where(t > P["use_c"], full, 0.0)


def dhw_kw():
    """Mean power the hot water takes: daily draw plus standing loss of the tank."""
    draw = P["dhw_daily_l"] * RHO * CP * (P["use_c"] - P["cold_c"]) / (3600 * 24)
    return draw + C_TANK * (P["dhw_set_c"] - P["dhw_room_c"]) / P["dhw_tau_h"]


def hdd(t_out):
    """Heating degree-days of one day (or an array of days)."""
    return np.maximum(0.0, P["base_c"] - np.asarray(t_out, float))


def wood_kg_day(t_out, h=None):
    """Wood a day needs at a mean outdoor temperature: house loss plus hot water."""
    h = P["h_kw_k"] if h is None else h
    return (24 * h * hdd(t_out) + 24 * dhw_kw()) / KWH_KG


def expansion_l(t):
    """Litres by which the water of a full tank grows when heated from cold to t."""
    return P["dhw_l"] * (np.interp(P["cold_c"], W_T, W_RHO) / np.interp(t, W_T, W_RHO) - 1)


def season(temps, start="2026-10-01", end="2027-04-30"):
    """Wood per month. A measured day counts once; any other day takes the same date
    from each of the 5 years before, which gives 5 degree-day sums and so a band."""
    days = pd.date_range(start, end)
    dd = pd.DataFrame(index=days, columns=range(5), dtype=float)
    for d in days:
        past = [temps[d]] * 5 if d in temps.index else [temps[d - pd.DateOffset(years=k)] for k in range(1, 6)]
        dd.loc[d] = hdd(past)
    by = dd.groupby(dd.index.to_period("M"))
    sums, e_dhw = by.sum(), 24 * by.size() * dhw_kw()
    lo, hi = BAND["h_kw_k"]
    return pd.DataFrame({
        "kg": (24 * P["h_kw_k"] * sums.mean(axis=1) + e_dhw) / KWH_KG,
        "kg_low": (24 * lo * sums.min(axis=1) + e_dhw) / KWH_KG,
        "kg_high": (24 * hi * sums.max(axis=1) + e_dhw) / KWH_KG,
    })


def test():
    assert abs(C_TANK - 0.339) < 0.001, C_TANK
    assert abs(float(tank_kwh(50)) - 13.56) < 0.05
    assert round(float(litres_at_use(50))) == 315 and float(litres_at_use(40)) == 0
    assert list(hdd([20, 15.5, 5.5])) == [0, 0, 10]
    assert abs(float(wood_kg_day(0)) - 30.6) < 0.3, wood_kg_day(0)
    assert float(wood_kg_day(20)) == 24 * dhw_kw() / KWH_KG  # warm day: hot water only
    assert abs(expansion_l(57) - 4.5) < 0.1 and expansion_l(P["cold_c"]) == 0
    t = pd.Series(5.5, index=pd.date_range("2021-01-01", "2026-12-08"))
    s = season(t, "2026-12-01", "2026-12-31")  # 10 K below base every day, measured or not
    want = (24 * P["h_kw_k"] * 310 + 24 * 31 * dhw_kw()) / KWH_KG
    assert abs(s["kg"].iloc[0] - want) < 1e-6 and s["kg_low"].iloc[0] < want < s["kg_high"].iloc[0]
    # README check: it shows every chart this script writes and states their count
    names = set(re.findall(r'"(\d\d-[a-z-]+\.png)"', Path(__file__).read_text(encoding="utf-8")))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert all(f"charts/{n}" in readme for n in names) and f"{len(names)} charts" in readme, names
    print("OK")


def new_ax(size=(9, 5)):
    fig, ax = plt.subplots(figsize=size)
    ax.grid(axis="x", visible=False)
    return fig, ax


def finish(fig, ax, title, sub, name):
    ax.set_title(title, loc="left", fontsize=12.5, fontweight="bold", color=INK, pad=24)
    ax.text(0, 1.025, sub, transform=ax.transAxes, fontsize=9.5, color=MUTED)
    sns.despine(ax=ax, left=True)
    fig.savefig(ROOT / "charts" / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


def label(ax, text, xy, dx=6, dy=0, **kw):
    ax.annotate(text, xy, xytext=(dx, dy), textcoords="offset points", color=INK, fontsize=9, va="center", **kw)


def main():
    sns.set_theme(style="whitegrid", rc={
        "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
        "grid.color": "#e6e6e6", "axes.edgecolor": "#cccccc", "lines.linewidth": 2, "lines.markersize": 7})
    (ROOT / "charts").mkdir(exist_ok=True)
    r = pd.read_csv(ROOT / "data/readings.csv", parse_dates=["time"])
    loads = pd.read_csv(ROOT / "data/loads.csv", parse_dates=["time"])
    temps = pd.read_csv(ROOT / "data/daily_temps.csv", parse_dates=["date"]).set_index("date")["mean_c"]
    sensor = {s: g.set_index("time")["value"] for s, g in r.groupby("sensor")}
    out = {}

    # 1. One day of firing
    burn = loads[loads.time < BURN_END]
    burn_h = (BURN_END - burn.time.iloc[0]).total_seconds() / 3600
    burn_kw = burn.kg_est.sum() * KWH_KG / burn_h
    dhw = sensor["cs08_dhw"]
    fig, ax = new_ax((10, 5))
    series = [("cs08_boiler", "Boiler water (controller)", BLUE, "o"), ("atmos_boiler", "Boiler water (dial)", YELLOW, "D"),
              ("cs08_dhw", "Hot-water tank (controller)", ORANGE, "s"), ("pipe_supply", "Radiator pipe (dial)", AQUA, "^")]
    for key, name, color, marker in series:
        s = sensor[key]
        gap = (s.index.to_series().diff() > pd.Timedelta("3h")).cumsum()  # no line across hours without a reading
        for i, seg in s.groupby(gap.values):
            ax.plot(seg.index, seg.values, color=color, marker=marker, label=name if i == 0 else None)
        label(ax, name.split(" (")[0] if key != "atmos_boiler" else "Boiler dial", (s.index[-1], s.values[-1]), dx=8)
    for i, l in loads.iterrows():
        ax.axvline(l.time, color=MUTED, lw=1, ls=":")
        ax.text(l.time, 81.5 - 3 * (i % 3), f" +{l.kg_est:g} kg", color=INK, fontsize=9, va="top")
    ax.set_ylim(28, 82)
    ax.set_xlim(r.time.min() - pd.Timedelta("20min"), r.time.max() + pd.Timedelta("150min"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.set_ylabel("Temperature [°C]")
    ax.set_xlabel("8–9 December 2026. Dotted lines: wood loaded, mass estimated from photos")
    ax.legend(loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.3), fontsize=9)
    finish(fig, ax, f"{burn.kg_est.sum():g} kg of wood ran the boiler at 64–68 °C for {burn_h:.1f} h "
           f"and took the tank from {dhw.iloc[0]:g} to {dhw.max():g} °C",
           f"Mean heat output while burning: {burn_kw:.0f} kW of the boiler's {P['boiler_kw']} kW. "
           "When the fire died the boiler fell to 45 °C within half an hour.", "01-firing-day.png")
    out["afternoon burn"] = f"{burn.kg_est.sum():g} kg in {burn_h:.1f} h = {burn_kw:.1f} kW mean output"

    # 2. Charging the hot-water tank
    d = dhw[dhw.index < pd.Timestamp("2026-12-08 18:00")]
    e = pd.Series(tank_kwh(d.values), index=d.index)
    fig, ax = new_ax()
    ax.plot(e.index, e.values, color=ORANGE, marker="s")
    rates = []
    for (t0, e0), (t1, e1) in zip(list(e.items())[:-1], list(e.items())[1:]):
        h = (t1 - t0).total_seconds() / 3600
        if h > 0.3 and e1 > e0:
            rates.append((e1 - e0) / h)
            label(ax, f"{(e1 - e0) / h:.1f} kW", (t0 + (t1 - t0) / 2, (e0 + e1) / 2), dx=8, dy=-10)
    for t, v, dy in ((d.index[0], d.iloc[0], -22), (d.idxmax(), d.max(), 22)):
        label(ax, f"{v:g} °C\n{float(litres_at_use(v)):.0f} l at {P['use_c']} °C", (t, float(tank_kwh(v))), dx=0, dy=dy, ha="center")
    ax.set_ylim(5, 19)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.set_ylabel(f"Heat stored above {P['cold_c']} °C cold water [kWh]")
    ax.set_xlabel("8 December 2026")
    gain = float(tank_kwh(d.max()) - tank_kwh(d.iloc[0]))
    finish(fig, ax, f"The {P['dhw_l']} l tank took {gain:.1f} kWh in {(d.idxmax() - d.index[0]).total_seconds() / 3600:.1f} h; "
           f"charging slowed from {rates[0]:.1f} to {rates[-1]:.1f} kW",
           "Charging power between readings. Stored heat = volume × density × specific heat × (tank − cold).", "02-tank-charging.png")
    out["tank charge"] = f"{d.iloc[0]:g} -> {d.max():g} degC = {gain:.1f} kWh, {float(litres_at_use(d.max())):.0f} l at use temperature"

    # 3. Controller sensors against the analog dials
    def pair(a, b):
        m = pd.merge_asof(sensor[a].rename("x").reset_index(), sensor[b].rename("y").reset_index(),
                          on="time", direction="nearest", tolerance=pd.Timedelta("3min"))
        return m.dropna()
    fig, ax = new_ax((6.5, 6))
    ax.plot([30, 72], [30, 72], color="#bbbbbb", lw=1, ls="--")
    label(ax, "equal readings", (36, 36), dx=10, dy=-4)
    diffs = {}
    for a, b, name, color, marker in (("cs08_boiler", "atmos_boiler", "Boiler: controller vs dial on the boiler", BLUE, "o"),
                                      ("cs08_dhw", "tank_gauge_temp", "Tank: controller vs gauge on the tank pipe", ORANGE, "s")):
        m = pair(a, b)
        diffs[a] = (m.y - m.x).mean()
        ax.scatter(m.x, m.y, color=color, marker=marker, s=60, label=name, edgecolor="white", linewidth=1.5, zorder=3)
        label(ax, f"dial reads {abs(diffs[a]):.0f} K lower", (m.x.max(), m.y[m.x.idxmax()]), dx=10)
    ax.set_xlim(30, 80), ax.set_ylim(30, 72)
    ax.set_xlabel("Controller sensor [°C]"), ax.set_ylabel("Analog dial [°C]")
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    finish(fig, ax, f"The boiler dial reads {abs(diffs['cs08_boiler']):.0f} K below the controller; "
           f"the tank gauge {abs(diffs['cs08_dhw']):.0f} K",
           "Readings taken within 3 minutes of each other. The tank gauge sits on a side pipe, not in the water.",
           "03-instruments.png")
    out["dial offsets"] = f"boiler {diffs['cs08_boiler']:.1f} K, tank gauge {diffs['cs08_dhw']:.1f} K"

    # 4. Degree-days per month, last 5 years
    full = temps[: "2026-11-30"]
    m = pd.Series(hdd(full), index=full.index, name="hdd").groupby(full.index.to_period("M")).sum().reset_index()
    m["month"] = m["date"].dt.strftime("%b")
    order = ["Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr"]
    m = m[m.month.isin(order)]
    fig, ax = new_ax()
    sns.barplot(m, x="month", y="hdd", order=order, color=BLUE, errorbar=None, width=0.55, ax=ax)
    sns.stripplot(m, x="month", y="hdd", order=order, color=INK, size=5, jitter=0.12, ax=ax)
    means = m.groupby("month")["hdd"].mean()
    for i, mo in enumerate(order):
        ax.text(i, 12, f"{means[mo]:.0f}", ha="center", color="white", fontsize=9.5, fontweight="bold")
    ax.set_ylabel(f"Heating degree-days, base {P['base_c']} °C [K·d]"), ax.set_xlabel("Bars: mean. Dots: single years, 2021–2026")
    finish(fig, ax, f"January needs {means['Jan'] / means['Oct']:.1f}× the heat of October; single years stray far from the mean",
           "Degree-days = sum over days of (base temperature − daily mean), only for days below the base.", "04-degree-days.png")

    # 5. Wood per month of the season
    s = season(temps)
    total, lo, hi = s.kg.sum(), s.kg_low.sum(), s.kg_high.sum()
    fig, ax = new_ax()
    x = np.arange(len(s))
    ax.bar(x, s.kg, color=BLUE, width=0.7)
    ax.errorbar(x, s.kg, yerr=[s.kg - s.kg_low, s.kg_high - s.kg], fmt="none", ecolor=INK, elinewidth=1, capsize=3)
    for i, kg in enumerate(s.kg):
        ax.text(i, 30, f"{kg:.0f} kg\n{kg / P['kg_per_mp']:.1f} m³", ha="center", color="white", fontsize=8.5, fontweight="bold")
    ax.set_xticks(x, [p.strftime("%b %Y") for p in s.index])
    ax.set_ylabel("Wood [kg]")
    ax.set_xlabel("Whiskers: house-loss band with the mildest and the coldest of 5 years")
    finish(fig, ax, f"Season 2026/27 needs about {total / 1000:.1f} t of wood ({total / P['kg_per_mp']:.0f} stacked m³); "
           f"{s.kg.idxmax().strftime('%B')} peaks",
           f"Model: (24 · H · degree-days + hot water) / ({P['heat_kwh_kg']} kWh/kg · {P['efficiency']}). "
           f"Band of the season: {lo / 1000:.1f}–{hi / 1000:.1f} t.", "05-wood-per-month.png")
    out["season Oct-Apr"] = f"{total:.0f} kg ({lo:.0f}-{hi:.0f}), {total / P['kg_per_mp']:.1f} stacked m3"
    win = s.loc["2026-12":"2027-02"]
    out["winter Dec-Feb"] = (f"{win.kg.sum():.0f} kg ({win.kg_low.sum():.0f}-{win.kg_high.sum():.0f}), "
                             f"{win.kg.sum() / P['kg_per_mp']:.1f} stacked m3, {win.kg.sum() / 90:.0f} kg/day")
    out["per month"] = ", ".join(f"{p.strftime('%b')} {kg:.0f}" for p, kg in s.kg.items())

    # 6. Wood per day against the outdoor temperature
    t = np.linspace(-20, 16, 200)
    fig, ax = new_ax()
    ax.fill_between(t, wood_kg_day(t, BAND["h_kw_k"][0]), wood_kg_day(t, BAND["h_kw_k"][1]), color=BLUE, alpha=0.15, lw=0)
    ax.plot(t, wood_kg_day(t), color=BLUE)
    winter_days = temps[temps.index.month.isin([12, 1, 2])]
    sns.rugplot(x=winter_days.values, ax=ax, color=MUTED, height=0.03, lw=0.6, alpha=0.5)
    for tt in (-10, 0, 10):
        ax.plot(tt, wood_kg_day(tt), "o", color=BLUE, markeredgecolor="white", markeredgewidth=1.5, markersize=9)
        label(ax, f"{tt} °C: {float(wood_kg_day(tt)):.0f} kg/day", (tt, float(wood_kg_day(tt))), dx=10, dy=8)
    ax.set_ylim(0, None), ax.set_xlim(-20, 16)
    ax.set_xlabel("Mean outdoor temperature of the day [°C]")
    ax.set_ylabel("Wood [kg/day]")
    slope = 24 * P["h_kw_k"] / KWH_KG
    finish(fig, ax, f"About {float(wood_kg_day(0)):.0f} kg of wood a day at 0 °C; each degree colder adds {slope:.1f} kg",
           f"Shaded: house-loss coefficient {BAND['h_kw_k'][0]}–{BAND['h_kw_k'][1]} kW/K (assumed). Bottom ticks: winter days 2021–2026.",
           "06-wood-per-day.png")
    last = temps.index[-1]
    out[f"wood on {last.date()} ({temps.iloc[-1]:g} degC)"] = (
        f"{float(wood_kg_day(temps.iloc[-1])):.0f} kg/day "
        f"({float(wood_kg_day(temps.iloc[-1], BAND['h_kw_k'][0])):.0f}-{float(wood_kg_day(temps.iloc[-1], BAND['h_kw_k'][1])):.0f})")
    out["wood at 0 / -10 degC"] = f"{float(wood_kg_day(0)):.0f} / {float(wood_kg_day(-10)):.0f} kg/day"
    out["logged loads"] = f"{loads.kg_est.sum():g} kg between {loads.time.iloc[0]:%H:%M} and {loads.time.iloc[-1]:%H:%M}"

    # 7. Thermal expansion of the water in the tank
    t = np.linspace(P["cold_c"], 90, 100)
    peak = sensor["cs08_dhw"].max()
    fig, ax = new_ax()
    ax.plot(t, expansion_l(t), color=BLUE)
    ax.plot(peak, expansion_l(peak), "o", color=BLUE, markeredgecolor="white", markeredgewidth=1.5, markersize=9)
    label(ax, f"{peak:g} °C: +{expansion_l(peak):.1f} l", (peak, expansion_l(peak)), dx=10, dy=-8)
    ax.set_ylim(0, None)
    ax.set_xlabel("Tank temperature [°C]"), ax.set_ylabel(f"Extra volume of {P['dhw_l']} l of water [l]")
    g = sensor["tank_gauge_pressure"]
    finish(fig, ax, f"Heated from {P['cold_c']} to {peak:g} °C, the tank water grows by {expansion_l(peak):.1f} l",
           f"The gauge showed {g.max():g} bar, the end of its scale, in all {len(g)} photos. "
           "An expansion vessel takes this volume.", "07-water-expansion.png")
    out["water expansion"] = f"+{expansion_l(peak):.1f} l at {peak:g} degC; gauge {g.max():g} bar (end of scale) in {len(g)} photos"

    # 8. Cost of 1 kWh of heat
    price = np.linspace(100, 1200, 100)
    k_lo, k_hi = BAND["kg_per_mp"]
    even = P["el_night_zl_kwh"] * P["kg_per_mp"] * KWH_KG
    fig, ax = new_ax()
    ax.fill_between(price, price / (k_hi * KWH_KG), price / (k_lo * KWH_KG), color=BLUE, alpha=0.15, lw=0)
    ax.plot(price, price / (P["kg_per_mp"] * KWH_KG), color=BLUE, label="Wood in the boiler")
    for key, name, color in (("el_night_zl_kwh", "Electric heater, night rate", ORANGE), ("el_day_zl_kwh", "Electric heater, day rate", AQUA)):
        ax.axhline(P[key], color=color, label=name)
        label(ax, f"{name}: {P[key]:.2f} zł", (110, P[key]), dx=0, dy=9)
    label(ax, "Wood", (1100, 1100 / (P["kg_per_mp"] * KWH_KG)), dx=-4, dy=-14, ha="right")
    ax.plot(even, P["el_night_zl_kwh"], "o", color=BLUE, markeredgecolor="white", markeredgewidth=1.5, markersize=9)
    label(ax, f"break-even {even:.0f} zł", (even, P["el_night_zl_kwh"]), dx=8, dy=-12)
    ax.set_ylim(0, 1.5), ax.set_xlim(100, 1200)
    ax.set_xlabel("Price of wood [zł per stacked m³]"), ax.set_ylabel("Cost of heat [zł/kWh]")
    ax.legend(loc="upper left", frameon=False, fontsize=9, bbox_to_anchor=(0, 0.8))
    finish(fig, ax, f"Wood beats night-rate electricity up to about {even:.0f} zł per stacked m³",
           f"Cost = price / (kg per m³ · {P['heat_kwh_kg']} kWh/kg · {P['efficiency']}). "
           f"Shaded: {k_lo}–{k_hi} kg per stacked m³ (softwood to hardwood).", "08-heat-cost.png")
    out["break-even wood price"] = f"{even:.0f} zl per stacked m3 ({P['el_night_zl_kwh'] * k_lo * KWH_KG:.0f}-{P['el_night_zl_kwh'] * k_hi * KWH_KG:.0f})"
    out["boiler-room electricity"] = f"{(P['pump_w'] + P['fan_w'] + P['controller_w']) * 24 / 1000:.2f} kWh per day of firing"

    for k, v in out.items():
        print(f"{k:28s} {v}")


if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
