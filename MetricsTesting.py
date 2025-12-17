import pandas as pd
import numpy as np

TIDY_PATH = "uk_car_parc_tidy.csv"
RAW_PATH = "veh1111.xlsx"  # or .ods if you’re still using that
SHEET_NAME = "VEH1111"
chosen_year = 2024

# -----------------------------
# 1. Load tidy dataset (your cleaned long table)
# -----------------------------
tidy = pd.read_csv(TIDY_PATH)


def get_total_tidy(year):
    return tidy[tidy['Year'] == year]['Count'].sum()


def get_bev_total_tidy(year):
    return tidy[(tidy['Year'] == year) & (tidy['Fuel'] == 'BEV')]['Count'].sum()


def get_fuel_totals_tidy(year):
    return (
        tidy[tidy['Year'] == year]
        .groupby('Fuel', as_index=False)['Count']
        .sum()
    )


# -----------------------------
# 2. Load original wide VEH1111 as "DfT official"
#    and extract the Total column
# -----------------------------
df_original = pd.read_excel(
    RAW_PATH,
    sheet_name=SHEET_NAME,
    header=None
)

# find header row containing "BodyType"
header_row_idx = df_original.index[df_original.eq("BodyType").any(axis=1)][0]

df_wide = df_original.iloc[header_row_idx:].reset_index(drop=True)
df_wide.columns = df_wide.iloc[0]
df_wide = df_wide.iloc[1:].reset_index(drop=True)

# keep UK cars only (DfT definition)
df_wide = df_wide[
    (df_wide["BodyType"] == "Cars") &
    (df_wide["Geography [note 1]"] == "United Kingdom")
    ]


# map raw fuel types into the same buckets as tidy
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

# convert DfT "Total" (in thousands) to absolute count
df_wide["TotalCount"] = pd.to_numeric(df_wide["Total"], errors="coerce") * 1000

# extract calendar year from the Date string
df_wide["Year"] = df_wide["Date"].astype(str).str.extract(r"(\d{4})").astype(int)

# aggregate official totals by Year & Fuel
dft_totals = (
    df_wide.groupby(["Year", "FuelClean"], as_index=False)["TotalCount"]
    .sum()
    .rename(columns={"FuelClean": "Fuel"})
)


def get_total_dft(year):
    return dft_totals[dft_totals["Year"] == year]["TotalCount"].sum()


def get_bev_total_dft(year):
    return dft_totals[
        (dft_totals["Year"] == year) & (dft_totals["Fuel"] == "BEV")
        ]["TotalCount"].sum()


def get_fuel_totals_dft(year):
    return (
        dft_totals[dft_totals["Year"] == year]
        .groupby("Fuel", as_index=False)["TotalCount"]
        .sum()
    )


# -----------------------------
# 3. Compare tidy vs DfT for chosen_year
# -----------------------------
total_tidy = get_total_tidy(chosen_year)
total_dft = get_total_dft(chosen_year)

bev_tidy = get_bev_total_tidy(chosen_year)
bev_dft = get_bev_total_dft(chosen_year)

fuel_tidy = get_fuel_totals_tidy(chosen_year).set_index("Fuel")
fuel_dft = get_fuel_totals_dft(chosen_year).set_index("Fuel")

print(f"=== Comparison for {chosen_year} (UK, Cars) ===\n")

print(f"Total cars - tidy: {total_tidy:,.0f}")
print(f"Total cars - DfT : {total_dft:,.0f}")
print(f"Difference        : {total_tidy - total_dft:,.0f} "
      f"({(total_tidy / total_dft - 1) * 100:.2f}% )\n")

print(f"BEVs - tidy: {bev_tidy:,.0f}")
print(f"BEVs - DfT : {bev_dft:,.0f}")
print(f"Difference : {bev_tidy - bev_dft:,.0f} "
      f"({(bev_tidy / bev_dft - 1) * 100:.2f}% )\n")

# align fuel indices
all_fuels = sorted(set(fuel_tidy.index) | set(fuel_dft.index))

print("Fuel mix (tidy vs DfT):")
for f in all_fuels:
    t = fuel_tidy["Count"].get(f, 0)
    d = fuel_dft["TotalCount"].get(f, 0)
    if d == 0:
        pct = 0
    else:
        pct = (t / d - 1) * 100
    print(f"  {f:6}  tidy: {t:10,.0f}   DfT: {d:10,.0f}   Δ: {t - d:10,.0f}  ({pct:6.2f}%)")
