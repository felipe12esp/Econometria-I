"""
clean_enoe.py
Builds the analysis dataset for the minimum wage project from the raw ENOE files.

Source: INEGI, Encuesta Nacional de Ocupacion y Empleo (ENOE), 2018-Q4 and 2019-Q4.
https://www.inegi.org.mx/programas/enoe/15ymas/  (Microdatos tab)

Expected folder structure:
    data/raw/SDEMT418.csv   (or .dta)   sociodemographic table, 2018-Q4
    data/raw/SDEMT419.csv   (or .dta)   sociodemographic table, 2019-Q4
    data/raw/VIVT418.csv    (or .dta)   only needed if SDEM has no municipality column
    data/raw/VIVT419.csv    (or .dta)
    data/zlfn_municipios.csv            list of the 43 border-zone municipalities,
                                        columns: ent, mun (numeric codes, from the DOF decree)
Output:
    data/clean/enoe_clean.csv.gz
"""

from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path("data/raw")
CLEAN = Path("data/clean")
ZLFN_FILE = Path("data/zlfn_municipios.csv")

# quarter code used in INEGI file names -> value of the After dummy
QUARTERS = {"418": 0, "419": 1}

# Variables to keep from SDEM (only those that exist in the file are kept)
KEEP = [
    "cd_a", "ent", "con", "v_sel", "n_hog", "h_mud", "n_ren",  # identifiers
    "mun",                       # municipality (may not be in SDEM)
    "r_def", "c_res",            # interview result, residence status (filters)
    "eda", "sex", "anios_esc", "e_con",  # demographics
    "clase1", "clase2",          # labor force / employment status
    "ingocup", "hrsocup", "ing_x_hrs",   # monthly income, weekly hours, hourly income
    "emp_ppal",                  # formal/informal (descriptive use only, not a control)
    "fac", "fac_tri",            # survey weight (name depends on the file version)
]
DWELLING_KEYS = ["cd_a", "ent", "con", "v_sel"]


def read_table(name: str) -> pd.DataFrame:
    """Read an ENOE table in .csv or .dta format and lowercase the column names."""
    for ext in (".csv", ".CSV", ".dta", ".DTA"):
        path = RAW / f"{name}{ext}"
        if path.exists():
            if ext.lower() == ".csv":
                df = pd.read_csv(path, encoding="latin-1", low_memory=False)
            else:
                df = pd.read_stata(path, convert_categoricals=False)
            df.columns = df.columns.str.lower().str.strip()
            return df
    raise FileNotFoundError(f"Could not find {name}.csv or {name}.dta in {RAW}/")


def to_num(df: pd.DataFrame, cols) -> pd.DataFrame:
    """INEGI stores some codes as text ('00', ' '); convert them to numbers."""
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def load_quarter(code: str, after: int) -> pd.DataFrame:
    sdem = read_table(f"SDEMT{code}")
    sdem = sdem[[c for c in KEEP if c in sdem.columns]].copy()
    sdem = to_num(sdem, [c for c in KEEP if c in sdem.columns])

    # Municipality: take it from the dwelling table if SDEM does not have it
    if "mun" not in sdem.columns:
        viv = to_num(read_table(f"VIVT{code}"), DWELLING_KEYS + ["mun"])
        viv = viv[DWELLING_KEYS + ["mun"]].drop_duplicates(DWELLING_KEYS)
        sdem = sdem.merge(viv, on=DWELLING_KEYS, how="left", validate="m:1")

    # Standard ENOE filters: completed interview, usual residents, age 15-98
    sdem = sdem[
        (sdem["r_def"] == 0)
        & (sdem["c_res"].isin([1, 3]))
        & (sdem["eda"].between(15, 98))
    ].copy()

    # One weight variable, whatever it is called in this file
    sdem["weight"] = sdem["fac_tri"] if "fac_tri" in sdem.columns else sdem["fac"]
    sdem["after"] = after
    sdem["quarter"] = f"20{code[1:]}-Q{code[0]}"
    print(f"{code}: {len(sdem):,} observations after filters")
    return sdem


def main():
    df = pd.concat([load_quarter(c, a) for c, a in QUARTERS.items()], ignore_index=True)

    # Border dummy from the list of the 43 ZLFN municipalities
    if not ZLFN_FILE.exists():
        raise FileNotFoundError(
            f"Create {ZLFN_FILE} with columns ent,mun for the 43 ZLFN municipalities "
            "(Diario Oficial de la Federacion, December 2018)."
        )
    # sep=None detects commas or semicolons (Spanish Excel saves CSVs with ";")
    # and encoding="utf-8-sig" removes the invisible mark Excel adds at the start
    zlfn = pd.read_csv(ZLFN_FILE, sep=None, engine="python", encoding="utf-8-sig")
    zlfn.columns = zlfn.columns.str.lower().str.strip()
    print("Columns found in the ZLFN file:", list(zlfn.columns))
    zlfn = zlfn[["ent", "mun"]].dropna().astype(int).drop_duplicates()
    print(f"Municipalities in the ZLFN list: {len(zlfn)}")
    zlfn["border"] = 1
    df = df.merge(zlfn, on=["ent", "mun"], how="left")
    df["border"] = df["border"].fillna(0).astype(int)
    df["border_after"] = df["border"] * df["after"]

    # Outcome 1: employment (1 if employed, 0 otherwise), whole working-age population
    df["employed"] = (df["clase2"] == 1).astype(int)

    # Outcome 2: hourly wage (only for employed people with positive reported income)
    df["hourly_wage"] = np.where(
        (df["employed"] == 1) & (df["ing_x_hrs"] > 0), df["ing_x_hrs"], np.nan
    )
    df["log_wage"] = np.log(df["hourly_wage"])

    # Controls (variables the minimum wage cannot change)
    df["female"] = (df["sex"] == 2).astype(int)
    df["age"] = df["eda"]
    df["age2"] = df["eda"] ** 2
    df["schooling"] = df["anios_esc"].where(df["anios_esc"] < 99)  # 99 = not specified
    df["married"] = df["e_con"].isin([1, 5]).astype(int)  # check codes in the data dictionary

    out_cols = [
        "quarter", "after", "border", "border_after", "ent", "mun", "weight",
        "employed", "hrsocup", "ingocup", "hourly_wage", "log_wage",
        "female", "age", "age2", "schooling", "married", "emp_ppal",
    ]
    CLEAN.mkdir(parents=True, exist_ok=True)
    out = CLEAN / "enoe_clean.csv.gz"
    df[out_cols].to_csv(out, index=False, compression="gzip")

    # Quick checks for the report
    print(f"\nSaved {len(df):,} observations to {out} "
          f"({out.stat().st_size / 1e6:.1f} MB)")
    print(f"Border observations: {df['border'].sum():,}")
    print(f"Municipalities flagged as border: "
          f"{df.loc[df.border == 1, ['ent', 'mun']].drop_duplicates().shape[0]}")
    print("\nMeans by group (unweighted):")
    print(df.groupby(["border", "after"])[["employed", "log_wage"]].mean().round(3))
    print("\nShare of employed with missing wage:",
          round(df.loc[df.employed == 1, "log_wage"].isna().mean(), 3))


if __name__ == "__main__":
    main()
