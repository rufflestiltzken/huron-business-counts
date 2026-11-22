"""Huron business counts: concept test.

Every number shown here is read from the CSV files in ./data, which come from
Statistics Canada tables 33-10-1176-01 (municipalities) and 33-10-1174-01
(Ontario and Canada), Canadian Business Counts, with employees, June 2026.
The app does arithmetic on those tables (sums, shares, location quotients)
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
BENCH = "#b0b0b0"
UNCL = "Unclassified"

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
    bench = pd.read_csv(DATA / "ontario_canada_business_counts_by_sector_size_2026-06.csv", dtype={"naics": str})
    return size, sector, bench


size, sector, bench = load()
period = size["ref_period"].iloc[0]
period_label = pd.to_datetime(period).strftime("%B %Y")
munis = sorted(g for g in size["geography"].unique() if g != COUNTY_LABEL)


def fmt(n):
    return f"{int(n):,}"


def grouped_share_chart(d, cat, order, place, ref, height):
    """Side-by-side share bars: the selected place against the comparison area."""
    base = alt.Chart(d).encode(
        y=alt.Y(f"{cat}:N", sort=order, title=None, axis=alt.Axis(labelLimit=320)),
        yOffset=alt.YOffset("Place:N", sort=[place, ref]),
        x=alt.X("Share:Q", title="Share of business locations", axis=alt.Axis(format="%")),
        color=alt.Color(
            "Place:N",
            scale=alt.Scale(domain=[place, ref], range=[ACCENT, BENCH]),
            legend=alt.Legend(title=None, orient="top"),
        ),
        tooltip=[
            "Place",
            alt.Tooltip(f"{cat}:N"),
            alt.Tooltip("Locations:Q", format=","),
            alt.Tooltip("Share:Q", format=".1%"),
        ],
    )
    bars = base.mark_bar(cornerRadiusEnd=2)
    labels = base.mark_text(align="left", dx=3, fontSize=10).encode(
        text=alt.Text("Share:Q", format=".0%"), color=alt.value("gray")
    )
    return (bars + labels).properties(height=height)


# ---- Sidebar -------------------------------------------------------------
with st.sidebar:
    st.header("Choose a place")
    place = st.selectbox("Geography", [COUNTY_LABEL] + munis)
    ref = st.radio("Compare with", ["Ontario", "Canada"], horizontal=True)
    st.caption(
        f"Source: Statistics Canada, Canadian Business Counts, with employees, "
        f"{period_label} (tables 33-10-1176-01 and 33-10-1174-01). Contains information licensed under "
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
ref_size = bench[(bench["geography"] == ref) & (bench["naics"] == "1")].set_index("employment_size")[
    "locations_with_employees"
]
ref_small = ref_size["1 to 4 employees"] / ref_size[TOTAL]
ref_large = ref_size[LARGE].sum() / ref_size[TOTAL]
county_total = size[(size["geography"] == COUNTY_LABEL) & (size["employment_size"] == TOTAL)][
    "locations_with_employees"
].iloc[0]

# ---- Headline numbers ----------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Locations with employees", fmt(total))
c2.metric("1 to 4 employees", f"{small / total:.0%}", help=f"{fmt(small)} locations. {ref}: {ref_small:.0%}")
c3.metric(
    "Under 20 employees",
    f"{under20 / total:.0%}",
    help=f"{fmt(under20)} locations. {ref}: {ref_size[SIZE_ORDER[:3]].sum() / ref_size[TOTAL]:.0%}",
)
c4.metric("50 or more employees", fmt(large), help=f"{large / total:.1%} of locations. {ref}: {ref_large:.1%}")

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
summary += (
    f" For comparison, {ref_small:.0%} of locations in {ref} have 1 to 4 employees"
    f" and {ref_large:.1%} have 50 or more ({large / total:.1%} here)."
)
st.info(summary)

# ---- Size and comparison -------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader(f"By number of employees: {place}")
    st.caption(f"Share of business locations in each size band, {place} and {ref}. Hover for counts.")
    d = pd.concat(
        [
            pd.DataFrame({"Place": place, "Size": [SIZE_SHORT[s] for s in SIZE_ORDER],
                          "Locations": [int(place_size[s]) for s in SIZE_ORDER], "Total": total}),
            pd.DataFrame({"Place": ref, "Size": [SIZE_SHORT[s] for s in SIZE_ORDER],
                          "Locations": [int(ref_size[s]) for s in SIZE_ORDER], "Total": ref_size[TOTAL]}),
        ]
    )
    d["Share"] = d["Locations"] / d["Total"]
    st.altair_chart(grouped_share_chart(d, "Size", [SIZE_SHORT[s] for s in SIZE_ORDER], place, ref, 360), width="stretch")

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


def sector_shares(df, geo, band_full):
    out = df[(df["geography"] == geo) & (df["naics"] != "1") & (df["employment_size"] == band_full)].copy()
    out["Sector"] = out["industry"].str.replace(r"\s*\(except public administration\)", "", regex=True)
    out = out.rename(columns={"locations_with_employees": "Locations", "naics": "NAICS"})
    tot = out["Locations"].sum()
    out["Share"] = out["Locations"] / tot if tot else 0.0
    out["Place"] = geo
    return out[["Place", "NAICS", "Sector", "Locations", "Share"]]


sec = sector_shares(sector, place, band_full)
sec_ref = sector_shares(bench, ref, band_full)
if sec["Locations"].sum() == 0:
    st.info(f"{place} has no business locations in the {band} employee band.")
else:
    order = sec.sort_values(["Locations", "Sector"], ascending=[False, True])["Sector"].tolist()
    st.caption(f"Share of business locations in each sector, {place} and {ref} ({band.lower()}). Hover for counts.")
    st.altair_chart(
        grouped_share_chart(pd.concat([sec, sec_ref]), "Sector", order, place, ref, 900), width="stretch"
    )

# ---- Location quotients ---------------------------------------------------
st.subheader(f"Which sectors are concentrated in {place}?")
st.caption(
    f"Location quotient = a sector's share of {place}'s business locations divided by its share in {ref}. "
    f"Above 1 means the sector makes up a bigger part of the local business base than in {ref}. "
    "All employee sizes; shares use classified locations only. Faded bars have fewer than 10 local "
    "locations, so small changes swing them a lot."
)
lq_place = sector_shares(sector[sector["naics"] != UNCL], place, TOTAL)
lq_ref = sector_shares(bench[bench["naics"] != UNCL], ref, TOTAL)
lq = lq_place.merge(lq_ref[["NAICS", "Share", "Locations"]], on="NAICS", suffixes=("", f" in {ref}"))
lq["LQ"] = lq["Share"] / lq[f"Share in {ref}"]
lq["Reliable"] = lq["Locations"] >= 10
lq = lq.sort_values("LQ", ascending=False)
bars = (
    alt.Chart(lq)
    .mark_bar(cornerRadiusEnd=2)
    .encode(
        x=alt.X("LQ:Q", title=f"Location quotient (1 = same as {ref})"),
        y=alt.Y("Sector:N", sort=lq["Sector"].tolist(), title=None, axis=alt.Axis(labelLimit=320)),
        color=alt.condition("datum.LQ >= 1", alt.value(ACCENT), alt.value(MUTED)),
        opacity=alt.condition("datum.Reliable", alt.value(1.0), alt.value(0.35)),
        tooltip=[
            "Sector",
            alt.Tooltip("LQ:Q", format=".2f", title="Location quotient"),
            alt.Tooltip("Locations:Q", format=",", title=f"Locations in {place}"),
            alt.Tooltip("Share:Q", format=".1%", title=f"Share in {place}"),
            alt.Tooltip(f"Share in {ref}:Q", format=".1%"),
        ],
    )
)
lq_labels = bars.mark_text(align="left", dx=3).encode(
    text=alt.Text("LQ:Q", format=".2f"), color=alt.value("#555555"), opacity=alt.value(1.0)
)
rule = alt.Chart(pd.DataFrame({"x": [1]})).mark_rule(color="black", strokeDash=[4, 3]).encode(x="x:Q")
if lq["Locations"].sum() > 0:
    st.altair_chart((bars + lq_labels + rule).properties(height=560), width="stretch")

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
    st.download_button(
        "Download Ontario and Canada counts by sector and size (CSV)",
        bench.to_csv(index=False).encode(),
        file_name=f"ontario_canada_business_counts_by_sector_size_{period}.csv",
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
- **Ontario and Canada** come from the companion table for provinces and Canada, same date and
  definitions, so shares are directly comparable.
- **Location quotients** compare a sector's share of local locations with its share in the
  comparison area. They describe the mix of business locations, not employment or output.
- Sources: Statistics Canada, Table 33-10-1176-01 (census subdivisions) and Table 33-10-1174-01
  (Canada and provinces), Canadian Business Counts, with employees, {period_label}. Reproduced
  under the Open Government Licence – Canada.
"""
    )
