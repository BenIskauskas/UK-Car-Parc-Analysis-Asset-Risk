import pandas as pd
import numpy as np

TIDY_PATH = "uk_car_parc_tidy.csv"
RAW_PATH = "veh1111.ods"
CHOSEN_YEAR = 2024

# -----------------------------
# 1. Load tidy dataset (your long format)
# -----------------------------
tidy = pd.read_csv(TIDY_PATH)

def get_total_tidy(year):
    return tidy[tidy["Year"] == year]["Count"].sum()

def get_bev_total_tidy(year):
    return tidy[(tidy["Year"] == year) & (tidy["Fuel"] == "BEV")]["Count"].sum()

def get_fuel_totals_tidy(year):
    return (
        tidy[tidy["Year"] == year]
        .groupby("Fuel", as_index=False)["Count"]
        .sum()
    )

# -----------------------------
# 2. Load original VEH1111 (wide)
# -----------------------------
df_original = pd.read_excel(
    RAW_PATH,
    sheet_name="VEH1111",
    engine="odf",
    header=None
)

# find header row
header_row_idx = df_original.index[df_original.eq("BodyType").any(axis=1)][0]

df_wide = df_original.iloc[header_row_idx:].reset_index(drop=True)
df_wide.columns = df_wide.iloc[0]
df_wide = df_wide.iloc[1:].reset_index(drop=True)

# UK cars only
df_wide = df_wide[
    (df_wide["BodyType"] == "Cars") &
    (df_wide["Geography [note 1]"] == "United Kingdom")
]

# -----------------------------
# 3. Identify age columns and recompute totals from them
# -----------------------------
# age columns are the year-of-first-use columns (numeric / digit strings)
year_cols = [
    col for col in df_wide.columns
    if isinstance(col, (int, float))
    or (isinstance(col, str) and col.isdigit())
]

# convert to numeric (in thousands)
df_wide[year_cols] = df_wide[year_cols].apply(
    pd.to_numeric, errors="coerce"
)

# recompute total from age columns (still in thousands)
df_wide["TotalFromAges_thousands"] = df_wide[year_cols].sum(axis=1)

# convert to absolute counts
df_wide["TotalFromAges"] = df_wide["TotalFromAges_thousands"] * 1000

# extract calendar year
df_wide["Year"] = df_wide["Date"].astype(str).str.extract(r"(\d{4})").astype(int)

# -----------------------------
# 4. Map fuel types into same buckets as tidy
# -----------------------------
def map_fuel(f):
    if pd.isna(f):
        return "Other"
    text = str(f).lower()

    if "plug" in text or "phev" in text:
        return "Hybrid"
    if "hybrid" in text:
        return "Hybrid"
    if "battery" in text or ("electric" in text and "hybrid" not in text):
        return "BEV"
    if "diesel" in text:
        return "Diesel"
    if "petrol" in text or "gasoline" in text:
        return "Petrol"
    return "Other"

df_wide["FuelClean"] = df_wide["Fuel"].apply(map_fuel)

dft_totals = (
    df_wide
    .groupby(["Year", "FuelClean"], as_index=False)["TotalFromAges"]
    .sum()
    .rename(columns={"FuelClean": "Fuel"})
)

def get_total_dft(year):
    return dft_totals[dft_totals["Year"] == year]["TotalFromAges"].sum()

def get_bev_total_dft(year):
    return dft_totals[
        (dft_totals["Year"] == year) & (dft_totals["Fuel"] == "BEV")
    ]["TotalFromAges"].sum()

def get_fuel_totals_dft(year):
    return (
        dft_totals[dft_totals["Year"] == year]
        .groupby("Fuel", as_index=False)["TotalFromAges"]
        .sum()
    )

# -----------------------------
# 5. Compare tidy vs "DfT from ages" for chosen year
# -----------------------------
year = CHOSEN_YEAR

total_tidy = get_total_tidy(year)
total_dft = get_total_dft(year)

bev_tidy = get_bev_total_tidy(year)
bev_dft = get_bev_total_dft(year)

fuel_tidy = get_fuel_totals_tidy(year).set_index("Fuel")
fuel_dft = get_fuel_totals_dft(year).set_index("Fuel")

print(f"=== Comparison for {year} (UK, Cars only) ===\n")

# total cars
if total_dft > 0:
    total_pct_diff = (total_tidy / total_dft - 1) * 100
else:
    total_pct_diff = np.nan

print(f"Total cars - tidy: {total_tidy:,.0f}")
print(f"Total cars - DfT : {total_dft:,.0f}")
print(f"Difference        : {total_tidy - total_dft:,.0f} ({total_pct_diff:.2f}%)\n")

# BEVs
if bev_dft > 0:
    bev_pct_diff = (bev_tidy / bev_dft - 1) * 100
else:
    bev_pct_diff = np.nan

print(f"BEVs - tidy: {bev_tidy:,.0f}")
print(f"BEVs - DfT : {bev_dft:,.0f}")
print(f"Difference : {bev_tidy - bev_dft:,.0f} ({bev_pct_diff:.2f}%)\n")

# fuel mix comparison
all_fuels = sorted(set(fuel_tidy.index) | set(fuel_dft.index))

print("Fuel mix (tidy vs DfT recomputed from ages):")
for f in all_fuels:
    t = fuel_tidy["Count"].get(f, 0)
    d = fuel_dft["TotalFromAges"].get(f, 0)
    if d == 0:
        pct = np.nan
    else:
        pct = (t / d - 1) * 100
    print(f"  {f:6}  tidy: {t:10,.0f}   DfT: {d:10,.0f}   Δ: {t-d:10,.0f}  ({pct:6.2f}%)")
