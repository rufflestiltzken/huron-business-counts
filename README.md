# Huron open data (concept)

A Streamlit multipage app with two pages:

- **Business counts**: business locations with employees in Huron County's nine municipalities, by
  employee size and sector, compared with Ontario and Canada (shares and location quotients).
- **Agriculture**: census farms, farm types, crops, livestock, farm cash receipts, farmland values and
  rents, net operating income per farm, and farm business counts for Huron County and its eight rural
  townships, compared with Ontario (or the county, for a township).

`app.py` is the entry point and only sets up navigation; each page is its own file
(`business_counts.py`, `agriculture.py`).

## Data

Business counts: Statistics Canada, Tables 33-10-1176-01 (municipalities) and 33-10-1174-01 (Ontario,
Canada), Canadian Business Counts, with employees, June 2026 (Open Government Licence – Canada).
Files in `data/`.

Agriculture: Ontario Ministry of Agriculture, Food and Agribusiness (OMAFA) open data at data.ontario.ca,
built from Statistics Canada's Census of Agriculture (1991-2021) and Business Register (2016-2025).
Open Government Licence – Ontario. Tidy CSV copies in `data/agriculture/`:

| File | From |
|---|---|
| `omafa_ag_census_2006_2021.csv` | *Ontario business, agri-food, and farm data profiles*, West - Huron XLSX, sheet "Ag Census over time" |
| `omafa_agrifood_business_counts_2016_2025.csv` | same file, sheet "Agrifood Business Counts" (selected NAICS) |
| `omafa_farmland_value_rent_1991_2021.csv`, `omafa_farmland_value_rent_2021_by_township.csv` | *Estimated value and rental rate of farmland by county and township* |
| `omafa_net_operating_income_1991_2021.csv`, `omafa_net_operating_income_2021_by_township.csv` | *Average net operating income by region and county* |
| `omafa_farm_cash_receipts_share_2021.csv` | *Economic Impact Summary* (cash receipt shares only) |

In the census file, `status` is `suppressed` (x), `not available` (.., N/A) or `nil` (-, stored as 0).
Known source issue: 2021 boars and sows/gilts look swapped in the OMAFA file; the app does not show them.

Rules this app follows: numbers come only from the data tables; aggregates only; no third-party
(e.g. Lightcast) figures; no estimates of businesses without employees.

## Run it on the Mac

```bash
conda activate streamlit_env
cd path/to/huron-business-counts
streamlit run app.py
```

Uses streamlit, pandas and altair (all installed with streamlit).
