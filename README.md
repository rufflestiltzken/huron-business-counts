# Huron business counts (concept)

A one-page Streamlit app showing business locations with employees in Huron County's nine
municipalities, by employee size, with county-level sector detail.

Data: Statistics Canada, Table 33-10-1176-01, Canadian Business Counts, with employees,
census subdivisions, June 2026 (Open Government Licence – Canada). Files in `data/`.

Rules this app follows: numbers come only from the data tables; aggregates only; no third-party
(e.g. Lightcast) figures; no estimates of businesses without employees.

## Run it on the Mac

```bash
conda activate streamlit_env
cd path/to/huron-business-app
streamlit run app.py
```

Uses streamlit, pandas and altair (all installed with streamlit).
