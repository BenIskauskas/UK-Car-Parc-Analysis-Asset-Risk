import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# -----------------------------
# Config
# -----------------------------
TIDY_PATH = "uk_car_parc_tidy.csv"
AGE_DIST_YEAR = 2024   # change this if you want a different year

# -----------------------------
# 1. Load tidy dataset
# -----------------------------
tidy = pd.read_csv(TIDY_PATH)

# Quick sanity check
print(tidy.head())
print("Year range:", tidy["Year"].min(), "->", tidy["Year"].max())
print("Fuels:", tidy["Fuel"].unique())


# -----------------------------
# 2. BEV count over time
# -----------------------------
bev_trend = (
    tidy[tidy["Fuel"] == "BEV"]
    .groupby("Year", as_index=False)["Count"]
    .sum()
)

plt.figure()
plt.plot(bev_trend["Year"], bev_trend["Count"])
plt.xlabel("Year")
plt.ylabel("Number of BEV cars")
plt.title("BEV Car Parc Over Time (UK, Cars Only)")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig("bev_trend.png", dpi=300)
plt.close()


# -----------------------------
# 3. Fuel mix shares over time
# -----------------------------
fuel_year = (
    tidy.groupby(["Year", "Fuel"], as_index=False)["Count"]
    .sum()
)

# Compute shares per year
total_per_year = fuel_year.groupby("Year")["Count"].transform("sum")
fuel_year["SharePct"] = (fuel_year["Count"] / total_per_year) * 100

# Pivot for plotting: rows = Year, columns = Fuel, values = SharePct
fuel_pivot = fuel_year.pivot(index="Year", columns="Fuel", values="SharePct")
fuel_pivot = fuel_pivot.sort_index()

plt.figure()
for fuel in fuel_pivot.columns:
    plt.plot(fuel_pivot.index, fuel_pivot[fuel], label=fuel)

plt.xlabel("Year")
plt.ylabel("Share of Car Parc (%)")
plt.title("Fuel Mix of UK Car Parc Over Time")
plt.legend(title="Fuel")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig("fuel_mix_trend.png", dpi=300)
plt.close()

# --- Total UK Parc Over Time ---
total_parc = tidy.groupby("Year", as_index=False)['Count'].sum()

plt.figure()
plt.plot(total_parc["Year"], total_parc["Count"])
plt.xlabel("Year")
plt.ylabel("Total cars (units)")
plt.title("Total UK Car Parc Over Time")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig("total_parc_trend.png", dpi=300)
plt.close()

# -----------------------------
# 4. Age distribution in a chosen year
# -----------------------------
age_df = (
    tidy[tidy["Year"] == AGE_DIST_YEAR]
    .groupby("Age", as_index=False)["Count"]
    .sum()
    .sort_values("Age")
)

# Optionally cap at a max age for readability (e.g. 30 years)
MAX_AGE_FOR_PLOT = 30
age_plot_df = age_df[age_df["Age"] <= MAX_AGE_FOR_PLOT]

plt.figure()
plt.bar(age_plot_df["Age"], age_plot_df["Count"])
plt.xlabel("Age (years)")
plt.ylabel("Number of cars")
plt.title(f"Age Distribution of UK Car Parc ({AGE_DIST_YEAR})")
plt.xticks(age_plot_df["Age"])  # may be busy; you can thin this if needed
plt.grid(True, axis="y", linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig(f"age_distribution_{AGE_DIST_YEAR}.png", dpi=300)
plt.close()


# -----------------------------
# 5. Share of 'new' cars (Age 0 and Age 1)
#     - Includes BEV and Hybrid
# -----------------------------

newish = tidy[tidy["Age"].isin([0])]

# Total new-ish cars per year
newish_total = (
    newish.groupby("Year", as_index=False)["Count"]
          .sum()
          .rename(columns={"Count": "TotalNewish"})
)

# BEV new-ish
newish_bev = (
    newish[newish["Fuel"] == "BEV"]
    .groupby("Year", as_index=False)["Count"]
    .sum()
    .rename(columns={"Count": "BEVNewish"})
)

# Hybrid new-ish
newish_hybrid = (
    newish[newish["Fuel"] == "Hybrid"]
    .groupby("Year", as_index=False)["Count"]
    .sum()
    .rename(columns={"Count": "HybridNewish"})
)

# Merge
newish_merged = (
    newish_total
    .merge(newish_bev, on="Year", how="left")
    .merge(newish_hybrid, on="Year", how="left")
)

# Fill missing values
newish_merged[["BEVNewish", "HybridNewish"]] = (
    newish_merged[["BEVNewish", "HybridNewish"]].fillna(0)
)

# Percent shares
newish_merged["BEVSharePct"] = (
    newish_merged["BEVNewish"] / newish_merged["TotalNewish"] * 100
)
newish_merged["HybridSharePct"] = (
    newish_merged["HybridNewish"] / newish_merged["TotalNewish"] * 100
)

# Plot
plt.figure()
plt.plot(newish_merged["Year"], newish_merged["BEVSharePct"], label="BEV Share (%)")
plt.plot(newish_merged["Year"], newish_merged["HybridSharePct"], label="Hybrid Share (%)")

plt.xlabel("Year")
plt.ylabel("Share of new cars (%)")
plt.title("BEV & Hybrid Share of New Car Parc (Ages 0)")
plt.grid(True, linestyle="--", alpha=0.5)
plt.legend()
plt.tight_layout()
plt.savefig("bev_hybrid_share_newish_cars.png", dpi=300)
plt.close()

print("  bev_hybrid_share_newish_cars.png")



# -----------------------------
# 6. Trend: % of cars >10 years old
# -----------------------------
year_group = tidy.groupby("Year", as_index=False).agg(
    Total=("Count", "sum"),
)

older_10 = (
    tidy[tidy["Age"] > 10]
    .groupby("Year", as_index=False)["Count"]
    .sum()
    .rename(columns={"Count": "Older10"})
)

age_share = pd.merge(year_group, older_10, on="Year", how="left")
age_share["Older10"] = age_share["Older10"].fillna(0)
age_share["ShareOlder10Pct"] = (age_share["Older10"] / age_share["Total"]) * 100

plt.figure()
plt.plot(age_share["Year"], age_share["ShareOlder10Pct"])
plt.xlabel("Year")
plt.ylabel("Share of cars >10 years old (%)")
plt.title("Share of UK Car Parc Older Than 10 Years")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig("share_over_10_trend.png", dpi=300)
plt.close()


print("Saved plots:")
print("  bev_trend.png")
print("  fuel_mix_trend.png")
print(f"  age_distribution_{AGE_DIST_YEAR}.png")
print("  new_cars_trend.png")
print("  bev_share_new_cars_trend.png")
print("  share_over_10_trend.png")
# -----------------------------
# 7. Average Age by Fuel Over Time (Petrol vs Diesel vs others)
# -----------------------------

avg_age = (
    tidy.groupby(["Year", "Fuel"], as_index=False)
        .apply(lambda g: pd.Series({
            "AvgAge": np.average(g["Age"], weights=g["Count"])
        }))
        .reset_index(drop=True)
)

# Optional: limit to the main fuels for clarity
MAIN_FUELS = ["Petrol", "Diesel", "Hybrid", "BEV"]
avg_age = avg_age[avg_age["Fuel"].isin(MAIN_FUELS)]

plt.figure()
for fuel in MAIN_FUELS:
    df_fuel = avg_age[avg_age["Fuel"] == fuel]
    plt.plot(df_fuel["Year"], df_fuel["AvgAge"], label=fuel)

plt.xlabel("Year")
plt.ylabel("Average Age (years)")
plt.title("Average Age of UK Car Parc by Fuel Type Over Time")
plt.legend(title="Fuel Type")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig("avg_age_by_fuel.png", dpi=300)
plt.close()

print("  avg_age_by_fuel.png")

