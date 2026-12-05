# The Effect of Minimum Wage Hikes on Wages and Employment: Evidence from Mexico's Northern Border

Project for **Econometrics I** – [University name], [Academic year]

**Authors:** [Name 1], [Name 2], [Name 3]

## Research question

What is the effect of minimum wage hikes on wages and employment?

On 1 January 2019, Mexico raised the minimum wage by **100%** in the 43 municipalities of the
Northern Border Free Zone (*Zona Libre de la Frontera Norte*, ZLFN) and by **16%** in the rest
of the country. We use this policy as a natural experiment and estimate its effect with a
**difference-in-differences** model, following the approach of Card and Krueger (1994).

## Method

We use two pooled cross-sections of individuals: one quarter before the policy (2018-Q4) and
the same quarter after it (2019-Q4). Using the same quarter in both years avoids seasonal
differences. The model is estimated by OLS with heteroskedasticity-robust standard errors:

```
Y_i = b0 + b1*Border_i + b2*After_i + b3*(Border_i x After_i) + X_i'g + u_i
```

- `Border` = 1 if the person lives in one of the 43 ZLFN municipalities, 0 otherwise
  (the rest of the country is the control group).
- `After` = 1 for 2019-Q4, 0 for 2018-Q4.
- `b3` is the difference-in-differences estimate: the effect of the additional minimum wage
  increase in the border zone.
- `X` are control variables: sex, age, age squared, years of schooling and marital status.

We estimate two outcomes:

| Outcome | Definition | Sample |
|---|---|---|
| `log_wage` | Log of hourly labor income (monthly income / hours worked) | Employed people with positive reported income |
| `employed` | 1 if employed, 0 otherwise (linear probability model) | All residents aged 15-98 |

## Data

**Source:** Instituto Nacional de Estadística y Geografía (INEGI), *Encuesta Nacional de
Ocupación y Empleo* (ENOE), 2018-Q4 and 2019-Q4, sociodemographic (SDEM) and dwelling
(VIVT) tables.
Available at: https://www.inegi.org.mx/programas/enoe/15ymas/ (*Microdatos* tab).

**Border municipalities:** list of the 43 ZLFN municipalities as defined in the Diario Oficial
de la Federación (December 2018), with state and municipality codes from INEGI's
Marco Geoestadístico. File: `data/zlfn_municipios.csv`.

**Sample:** completed interviews (`r_def = 0`) of usual residents (`c_res = 1 or 3`) aged
15 to 98. The final dataset has 589,278 observations (288,860 in 2018-Q4 and 300,418 in
2019-Q4), of which 40,104 live in the 30 border municipalities covered by the survey.
About 31.6% of employed people do not report income and are excluded from the wage regressions.

The raw INEGI files are not included in this repository because of their size. The cleaned
dataset (`data/clean/enoe_clean.csv.gz`, 6.2 MB) is included.

## Repository structure

```
├── README.md
├── clean_enoe.py              # raw INEGI files -> clean dataset
├── analysis.py                # descriptive statistics, regressions, figures
├── data/
│   ├── zlfn_municipios.csv    # the 43 border municipalities (ent, mun codes)
│   ├── clean/
│   │   └── enoe_clean.csv.gz  # analysis dataset
│   └── raw/                   # INEGI files (not included, see below)
└── output/                    # tables and figures produced by analysis.py
```

## How to reproduce the results

**Requirements:** Python 3 with `pandas`, `numpy`, `statsmodels` and `matplotlib`:

```
pip install pandas numpy statsmodels matplotlib
```

**Option A – use the included clean dataset (quick):**

```
python analysis.py
```

**Option B – rebuild everything from the raw data:**

1. Download the ENOE microdata for 2018-Q4 and 2019-Q4 from the INEGI link above.
2. Place `SDEMT418`, `SDEMT419`, `VIVT418` and `VIVT419` (.csv or .dta) in `data/raw/`.
3. Run, from the main project folder:
   ```
   python clean_enoe.py
   python analysis.py
   ```

All scripts use relative paths and must be run from the main project folder.

## Output

| File | Content |
|---|---|
| `output/table1_descriptives.csv` | Table 1: means by group and period |
| `output/table2_wages.txt` / `.csv` | Table 2: wage regressions |
| `output/table3_employment.txt` / `.csv` | Table 3: employment regressions |
| `output/figure1_means.png` | Figure 1: mean log wage and employment rate by group and period |

## Main results

[To be completed: e.g. "The additional minimum wage increase raised hourly wages in the
border zone by about X% (significant at the Y% level), with no significant effect on
employment."]

## References

- Card, D. and Krueger, A. B. (1994). Minimum Wages and Employment: A Case Study of the
  Fast-Food Industry in New Jersey and Pennsylvania. *American Economic Review*, 84(4), 772-793.
- INEGI. Encuesta Nacional de Ocupación y Empleo (ENOE). https://www.inegi.org.mx/programas/enoe/15ymas/
