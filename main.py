import pandas as pd
import numpy as np

#load raw sheet, header none
df_original = pd.read_excel(
    "veh1111.ods",
    sheet_name="VEH1111",
    engine="odf",
    header=None
)

#find header row using bodytype reference
header_row_idx = df_original.index[df_original.eq("BodyType").any(axis=1)][0]

#take data from header row down, avoid picking up descriptions. start index below the header
df = df_original.iloc[header_row_idx:].reset_index(drop=True)
df.columns = df.iloc[0]
df = df.iloc[1:].reset_index(drop=True)

#cars in the UK only
df = df[df["BodyType"] == "Cars"]
df = df[df["Geography [note 1]"] == "United Kingdom"]

#remove total fuel summary rows to avoid double counting
df = df[df["Fuel"] != "Total"]


#take all columns with integer values to be the year of first use cols
year_cols = [ col for col in df.columns if (isinstance(col, (int, float))  or (isinstance(col, str) and col.isdigit()))]

print(df.columns)
print(df.head())


#stretch original table to have year of first use columns as rows
long = df.melt(id_vars=["Geography [note 1]", "Date", "Units", "BodyType", "Fuel"],
    value_vars=year_cols,
    var_name="YearOfFirstUse",
    value_name="Count")

# make year of first use an int
long["YearOfFirstUse"] = (pd.to_numeric(long["YearOfFirstUse"], errors="coerce").astype("Int64"))

#replace non int values with NaN
long["Count"] = (
    long["Count"]
    .replace({ "[z]": np.nan, "[c]": np.nan, ":": np.nan })
    .infer_objects(copy=False)
)
#convert cleansed count values to floats
long["Count"] = pd.to_numeric(long["Count"], errors="coerce")
long = long.dropna(subset=["Count"]) #remove non valid counts

#convert thousands to decimal
long["Count"] = long["Count"] * 1000


#Take the raw year from  the dates, remove months etc and convert to int
long["Year"] = long["Date"].astype(str).str.extract(r"(\d{4})").astype(int)

#take the actual age of te vehicles
long["Age"] = long["Year"] - long["YearOfFirstUse"]
long = long[long["Age"] >= 0] #remove eroneous negatives

#group fuel types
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

long["FuelClean"] = long["Fuel"].apply(map_fuel)

#group any rows with matching year fuel and age, can come from location differences
tidy = (
    long.groupby(["Year", "FuelClean", "Age"], as_index=False)["Count"].sum()
    .rename(columns={"FuelClean": "Fuel"}))

tidy = tidy.sort_values(["Year", "Fuel", "Age"]).reset_index(drop=True)

print(tidy.head(20))
tidy.to_csv("uk_car_parc_tidy.csv", index=False)
