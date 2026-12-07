# Do compound hot-dry summers show up in crop greenness?
# Compares summer (June-August) compound hot-dry days with July-August NDVI over
# cropland around each city, 2000-2025.
#
# Inputs:
#   data/{city}.csv        daily ERA5 data from 01_download_data.py
#   data/ndvi_summer.csv   exported from gee_summer_ndvi.js (Google Earth Engine)
# Outputs:
#   results/ndvi_vs_compound.csv, results/ndvi_correlations.csv, ndvi_compound.png
# Fatemeh Arab Sadeghabadi, 2026

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import spearmanr

CITIES = ["Milano", "Piacenza", "Mantova", "Bologna", "Padova", "Rovigo"]
COLORS = ["#4f6228", "#7a8f3a", "#c9a227", "#d9822b", "#8c4a1e", "#5b3a1e"]
YEARS = range(2000, 2026)
Path("results").mkdir(exist_ok=True)


def daily_flags(city):
    """Hot, dry and compound days, same definitions as 06_all_cities.py."""
    df = pd.read_csv(f"data/{city}.csv", parse_dates=["date"]).set_index("date")
    ref = df.loc["1961":"1990"]
    thr = ref["tmax"].groupby(ref.index.month).quantile(0.9)
    df["hot"] = df["tmax"] > df.index.month.map(thr)
    df["precip30"] = df["precip"].rolling(30).sum()
    ref = df.loc["1961":"1990"]
    pthr = ref["precip30"].groupby(ref.index.month).quantile(0.1)
    df["dry"] = df["precip30"] < df.index.month.map(pthr)
    df["compound"] = df["hot"] & df["dry"]
    return df


# summer (June-August) compound days per year
rows = []
for city in CITIES:
    df = daily_flags(city)
    summer = df[df.index.month.isin([6, 7, 8])]
    counts = summer["compound"].groupby(summer.index.year).sum()
    for year in YEARS:
        rows.append({"city": city, "year": year, "compound_jja": int(counts.get(year, 0))})
compound = pd.DataFrame(rows)

# NDVI anomaly: standardised within each city over 2000-2025
ndvi = pd.read_csv("data/ndvi_summer.csv")
ndvi["ndvi_anom"] = ndvi.groupby("city")["ndvi_jul_aug"].transform(lambda s: (s - s.mean()) / s.std())

data = compound.merge(ndvi[["city", "year", "ndvi_jul_aug", "ndvi_anom"]], on=["city", "year"])
data.to_csv("results/ndvi_vs_compound.csv", index=False)

# Spearman correlation per city and for all cities together
corr = []
for city in CITIES + ["All cities"]:
    d = data if city == "All cities" else data[data.city == city]
    rho, p = spearmanr(d["compound_jja"], d["ndvi_anom"])
    corr.append({"city": city, "n": len(d), "spearman_rho": round(rho, 2), "p_value": round(p, 3)})
corr = pd.DataFrame(corr)
corr.to_csv("results/ndvi_correlations.csv", index=False)
print(corr.to_string(index=False))

# years with the lowest mean NDVI anomaly
yearly = data.groupby("year")[["compound_jja", "ndvi_anom"]].mean()
print("\nYears with the lowest greenness (mean NDVI anomaly across cities):")
print(yearly.sort_values("ndvi_anom").head(5).round(2).to_string())

# figure
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.8))
MARKERS = ["o", "s", "^", "D", "v", "P"]
for city, color, m in zip(CITIES, COLORS, MARKERS):
    d = data[data.city == city]
    a.scatter(d["compound_jja"], d["ndvi_anom"], s=24, color=color, marker=m, label=city, alpha=0.85)
for year, text_xy in ((2003, (36, -0.6)), (2022, (15, -2.0))):
    d = data[data.year == year]
    xy = (d["compound_jja"].mean(), d["ndvi_anom"].mean())
    a.scatter(*xy, s=60, facecolors="none", edgecolors="black")
    a.annotate(f"{year} (mean)", xy, xytext=text_xy, fontsize=9, fontweight="bold",
               arrowprops=dict(arrowstyle="-", color="black", lw=0.8))
r_all = corr.loc[corr.city == "All cities"].iloc[0]
a.axhline(0, color="grey", lw=0.8)
a.set_xlabel("Compound hot-dry days in June-August")
a.set_ylabel("July-August cropland NDVI anomaly (standardised)")
a.set_title(f"Each point = one city and year (all cities: Spearman rho = {r_all.spearman_rho})",
            fontsize=10)
a.set_xlim(-2, 52)
a.legend(fontsize=8, frameon=False)

b.bar(yearly.index, yearly["compound_jja"], color="#d9822b", alpha=0.6, label="compound days (mean of cities)")
b.set_ylabel("Compound hot-dry days, June-August")
b2 = b.twinx()
b2.plot(yearly.index, yearly["ndvi_anom"], color="#4f6228", lw=2, marker="o", ms=3,
        label="NDVI anomaly (mean of cities)")
b2.axhline(0, color="grey", lw=0.8)
b2.set_ylabel("Cropland NDVI anomaly")
b.set_title("Mean of six Po Valley cities, 2000-2025", fontsize=10)
lines = b.get_legend_handles_labels()[0] + b2.get_legend_handles_labels()[0]
labels = b.get_legend_handles_labels()[1] + b2.get_legend_handles_labels()[1]
b.legend(lines, labels, fontsize=8, frameon=False, loc="upper center",
         bbox_to_anchor=(0.5, -0.1), ncol=2)

fig.tight_layout()
fig.savefig("ndvi_compound.png", dpi=200)
print("\nWritten results/ndvi_vs_compound.csv, results/ndvi_correlations.csv and ndvi_compound.png")