"""Huron business counts: concept test.

Every number shown here is read from the CSV files in ./data, which come from
Statistics Canada table 33-10-1176-01 (Canadian Business Counts, with
employees, June 2026). The app does arithmetic on those tables (sums, shares)
and nothing else. No estimates, no third-party data, no business-level records.
"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / "data"
COUNTY = "Huron County (sum of 9 CSDs)"
COUNTY_LABEL = "Huron County"
TOTAL = "Total, with employees"
SIZE_ORDER = [
    "1 to 4 employees",
    "5 to 9 employees",
    "10 to 19 employees",
    "20 to 49 employees",
    "50 to 99 employees",
    "100 to 199 employees",
    "200 to 499 employees",
    "500 plus employees",
]
SIZE_SHORT = {s: s.replace(" employees", "").replace(" plus", "+") for s in SIZE_ORDER}
LARGE = SIZE_ORDER[4:]  # 50+ employees
ACCENT = "#2a6f97"
MUTED = "#a9c4d6"

st.set_page_config(page_title="Huron business counts", page_icon="📊", layout="wide")


@st.cache_data
def load():
    size = pd.read_csv(DATA / "huron_business_counts_by_size_2026-06.csv", dtype={"csd_code": str})
    county_sector = pd.read_csv(DATA / "huron_county_business_counts_by_sector_size_2026-06.csv", dtype={"naics": str})
    csd_sector = pd.read_csv(
        DATA / "huron_csd_business_counts_by_sector_size_2026-06.csv", dtype={"naics": str, "csd_code": str}
    )
    sector = pd.concat([county_sector, csd_sector], ignore_index=True)
    size["geography"] = size["geography"].replace({COUNTY: COUNTY_LABEL})
    sector["geography"] = sector["geography"].replace({COUNTY: COUNTY_LABEL})
    return size, sector


size, sector = load()
period = size["ref_period"].iloc[0]
period_label = pd.to_datetime(period).strftime("%B %Y")
munis = sorted(g for g in size["geography"].unique() if g != COUNTY_LABEL)


def fmt(n):
    return f"{int(n):,}"


# ---- Sidebar -------------------------------------------------------------
with st.sidebar:
    st.header("Choose a place")
    place = st.selectbox("Geography", [COUNTY_LABEL] + munis)
    st.caption(
        f"Source: Statistics Canada, Canadian Business Counts, with employees, "
        f"{period_label} (table 33-10-1176-01). Contains information licensed under "
        "the Open Government Licence – Canada."
    )
    st.caption("Concept test. Not an official County product.")

# ---- Header --------------------------------------------------------------
st.title("Businesses with employees in Huron County")
st.markdown(
    f"How many business locations with at least one paid employee are in each of Huron's "
    f"nine municipalities, how big they are, and which sectors they're in. Data as of "
    f"**{period_label}**."
)

place_size = size[size["geography"] == place].set_index("employment_size")["locations_with_employees"]
total = place_size[TOTAL]
small = place_size["1 to 4 employees"]
under20 = place_size[SIZE_ORDER[:3]].sum()
large = place_size[LARGE].sum()
county_total = size[(size["geography"] == COUNTY_LABEL) & (size["employment_size"] == TOTAL)][
    "locations_with_employees"
].iloc[0]

# ---- Headline numbers ----------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Locations with employees", fmt(total))
c2.metric("1 to 4 employees", f"{small / total:.0%}", help=f"{fmt(small)} locations")
c3.metric("Under 20 employees", f"{under20 / total:.0%}", help=f"{fmt(under20)} locations")
c4.metric("50 or more employees", fmt(large))

# Plain-language summary, built only from the numbers above.
if place == COUNTY_LABEL:
    summary = (
        f"Huron County has **{fmt(total)}** business locations with employees. "
        f"**{small / total:.0%}** of them have 1 to 4 employees, and **{fmt(large)}** have 50 or more."
    )
else:
    summary = (
        f"{place} has **{fmt(total)}** business locations with employees, "
        f"**{total / county_total:.0%}** of the county's {fmt(county_total)}. "
        f"**{small / total:.0%}** have 1 to 4 employees, and **{fmt(large)}** have 50 or more."
    )
st.info(summary)

# ---- Size and comparison -------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader(f"By number of employees: {place.split(' (')[0]}")
    d = pd.DataFrame(
        {"Size": [SIZE_SHORT[s] for s in SIZE_ORDER], "Locations": [int(place_size[s]) for s in SIZE_ORDER]}
    )
    chart = (
        alt.Chart(d)
        .mark_bar(color=ACCENT, cornerRadiusEnd=2)
        .encode(
            x=alt.X("Locations:Q", title="Business locations"),
            y=alt.Y("Size:N", sort=[SIZE_SHORT[s] for s in SIZE_ORDER], title="Employees"),
            tooltip=["Size", alt.Tooltip("Locations:Q", format=",")],
        )
    )
    labels = chart.mark_text(align="left", dx=3, color="gray").encode(text=alt.Text("Locations:Q", format=","))
    st.altair_chart((chart + labels).properties(height=320), width="stretch")

with right:
    st.subheader("Compare the nine municipalities")
    measure = st.radio(
        "Show",
        ["All locations with employees", "Locations with 50+ employees"],
        horizontal=True,
        label_visibility="collapsed",
    )
    m = size[size["geography"] != COUNTY_LABEL]
    if measure.startswith("All"):
        comp = m[m["employment_size"] == TOTAL].groupby("geography")["locations_with_employees"].sum()
    else:
        comp = m[m["employment_size"].isin(LARGE)].groupby("geography")["locations_with_employees"].sum()
    comp = comp.rename("Locations").reset_index().rename(columns={"geography": "Municipality"})
    comp["Selected"] = comp["Municipality"] == place
    chart = (
        alt.Chart(comp)
        .mark_bar(cornerRadiusEnd=2)
        .encode(
            x=alt.X("Locations:Q", title="Business locations"),
            y=alt.Y("Municipality:N", sort="-x", title=None),
            color=alt.condition("datum.Selected", alt.value(ACCENT), alt.value(MUTED)),
            tooltip=["Municipality", alt.Tooltip("Locations:Q", format=",")],
        )
    )
    labels = chart.mark_text(align="left", dx=3, color="gray").encode(text=alt.Text("Locations:Q", format=","))
    st.altair_chart((chart + labels).properties(height=320), width="stretch")

# ---- Sectors --------------------------------------------------------------
st.subheader(f"By sector: {place}")
band = st.select_slider(
    "Employee size",
    options=["All sizes"] + [SIZE_SHORT[s] for s in SIZE_ORDER],
    value="All sizes",
)
band_full = TOTAL if band == "All sizes" else next(s for s, v in SIZE_SHORT.items() if v == band)
sec = sector[
    (sector["geography"] == place) & (sector["naics"] != "1") & (sector["employment_size"] == band_full)
].copy()
sec["Sector"] = sec["industry"].str.replace(r"\s*\(except public administration\)", "", regex=True)
sec = sec.rename(columns={"locations_with_employees": "Locations", "naics": "NAICS"})
sec_total = sec["Locations"].sum()
sec["Share"] = sec["Locations"] / sec_total if sec_total else 0
chart = (
    alt.Chart(sec)
    .mark_bar(color=ACCENT, cornerRadiusEnd=2)
    .encode(
        x=alt.X("Locations:Q", title="Business locations"),
        y=alt.Y("Sector:N", sort="-x", title=None, axis=alt.Axis(labelLimit=320)),
        tooltip=["Sector", "NAICS", alt.Tooltip("Locations:Q", format=","), alt.Tooltip("Share:Q", format=".1%")],
    )
)
labels = chart.mark_text(align="left", dx=3, color="gray").encode(text=alt.Text("Locations:Q", format=","))
st.altair_chart((chart + labels).properties(height=560), width="stretch")

# ---- Data and notes ------------------------------------------------------
with st.expander("See the data behind these charts"):
    table = (
        size[size["employment_size"] != TOTAL]
        .pivot(index="employment_size", columns="geography", values="locations_with_employees")
        .reindex(SIZE_ORDER)
    )
    table.loc["Total"] = table.sum()
    table = table[[COUNTY_LABEL] + munis]
    table.index = [SIZE_SHORT.get(i, i) for i in table.index]
    st.dataframe(table, width="stretch")
    st.download_button(
        "Download counts by size (CSV)",
        size.to_csv(index=False).encode(),
        file_name=f"huron_business_counts_by_size_{period}.csv",
        mime="text/csv",
    )
    st.download_button(
        "Download counts by sector and size, county and municipalities (CSV)",
        sector[["ref_period", "source_table", "csd_code", "geography", "naics", "industry", "employment_size",
                "locations_with_employees"]].to_csv(index=False).encode(),
        file_name=f"huron_business_counts_by_sector_size_{period}.csv",
        mime="text/csv",
    )

with st.expander("About this data"):
    st.markdown(
        f"""
- **What's counted:** business locations with at least one paid employee, from Statistics
  Canada's Business Register, as of {period_label}. A business with several sites counts once
  per site.
- **What's not counted:** businesses without employees (sole proprietors and self-employed people
  without staff). Statistics Canada does not publish those counts for municipalities.
- **County totals** are the sum of the nine municipalities (census subdivisions); Statistics
  Canada does not publish a county row.
- **Size** is the number of employees on payroll, not full-time equivalents.
- Business Counts are not a measure of business openings or closures; Statistics Canada advises
  against comparing periods to track growth.
- Source: Statistics Canada, Table 33-10-1176-01, Canadian Business Counts, with employees,
  census subdivisions, {period_label}. Reproduced under the Open Government Licence – Canada.
"""
    )
