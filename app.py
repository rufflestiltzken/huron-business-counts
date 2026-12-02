"""Huron open data concept: entry point.

Streamlit multipage app. Each page reads only the CSV files in ./data and does
arithmetic on them. No estimates, no third-party data, no business-level records.
"""

import streamlit as st

st.set_page_config(page_title="Huron open data (concept)", page_icon="📊", layout="wide")

pages = st.navigation(
    [
        st.Page("business_counts.py", title="Business counts", icon=":material/storefront:", default=True),
        st.Page("agriculture.py", title="Agriculture", icon=":material/agriculture:"),
    ]
)
pages.run()
