# Huron business counts (concept)

A one-page Streamlit app showing business locations with employees in Huron County's nine
municipalities, by employee size and sector, compared with Ontario and Canada (shares and location quotients).

Data: Statistics Canada, Tables 33-10-1176-01 (municipalities) and 33-10-1174-01 (Ontario, Canada), Canadian Business Counts, with employees,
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
