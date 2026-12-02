"""Huron agriculture: concept page.

Every number shown here is read from the CSV files in ./data/agriculture, which are tidy copies of
Ontario Ministry of Agriculture, Food and Agribusiness (OMAFA) open data files (Open Government
Licence – Ontario). Those files are built from Statistics Canada's Census of Agriculture and
Business Register. The page does arithmetic on the tables (sums, shares, ratios, indexes) and
nothing else. No estimates, no third-party data, no business-level records.
"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / "data" / "agriculture"
COUNTY = "Huron County"
ONT = "Ontario"
WEST = "Western Ontario Region"
ACCENT = "#00467f"  # Huron County website navy
MUTED = "#a6bdd3"
BENCH = "#b0b0b0"
THIRD = "#deb407"  # Huron County website gold

# Farm type groups (NAICS farm types, Census of Agriculture). They add up to the total farm count.
FARM_TYPES = {
    "Oilseed and grain farming": "Oilseed and grain",
    "Beef cattle ranching and farming, including feedlots": "Beef cattle",
    "Dairy cattle and milk production": "Dairy",
    "Poultry and egg production": "Poultry and eggs",
    "Hog and pig farming": "Hogs and pigs",
    "Other animal production": "Other animal (horses, bees, mixed)",
    "Other crop farming": "Other crops (hay, maple, other)",
    "Sheep and goat farming": "Sheep and goats",
    "Vegetable and melon farming": "Vegetables and melons",
    "Greenhouse, nursery and floriculture production": "Greenhouse and nursery",
    "Fruit and tree nut farming": "Fruit and tree nuts",
}
CROPS = [
    "Corn for grain",
    "Soybeans",
    "Winter wheat",
    "Alfalfa and alfalfa mixtures",
    "Dry white beans",
    "Corn for silage",
    "Other dry beans",
    "All other tame hay and fodder crops",
    "Mixed grains",
    "Oats",
    "Barley",
]
LIVESTOCK = [
    "Total cattle and calves",
    "Dairy cows",
    "Beef cows",
    "Total pigs",
    "Total hens and chickens",
    "Turkeys",
    "Total sheep and lambs",
    "Goats",
]
GROSS = "Total gross farm receipts (excluding sales of forest products) in the calendar year prior to the census"
TRENDS = {
    "Number of farms": ("Total number of farms", None),
    "Total farm area (acres)": ("Total farm area", "Acres"),
    "Land in crops (acres)": ("Land in crops (excluding Christmas tree area)", "Acres"),
    "Farm operators": ("Total number of farm operators", None),
    "Average age of farm operators (years)": ("Average age of farm operators", "Years"),
    "Gross farm receipts ($, not inflation-adjusted)": (GROSS, "Amount $"),
    "Farm capital ($, not inflation-adjusted)": ("Total farm capital", "Market value $"),
    "Cattle and calves (head)": ("Total cattle and calves", "Number"),
    "Pigs (head)": ("Total pigs", "Number"),
    "Hens and chickens (birds)": ("Total hens and chickens", "Number"),
    "Soybeans (acres)": ("Soybeans", "Acres"),
    "Corn for grain (acres)": ("Corn for grain", "Acres"),
    "Winter wheat (acres)": ("Winter wheat", "Acres"),
}
SIZE_BANDS = ["1-4", "5-9", "10-19", "20-49", "50-99", "100-199", "200-499", "500 +"]
AG_NAICS = ["111 - Crop production", "112 - Animal production and aquaculture"]


@st.cache_data
def load():
    census = pd.read_csv(DATA / "omafa_ag_census_2006_2021.csv")
    value_trend = pd.read_csv(DATA / "omafa_farmland_value_rent_1991_2021.csv")
    value_2021 = pd.read_csv(DATA / "omafa_farmland_value_rent_2021_by_township.csv")
    noi_trend = pd.read_csv(DATA / "omafa_net_operating_income_1991_2021.csv")
    noi_2021 = pd.read_csv(DATA / "omafa_net_operating_income_2021_by_township.csv")
    receipts = pd.read_csv(DATA / "omafa_farm_cash_receipts_share_2021.csv")
    biz = pd.read_csv(DATA / "omafa_agrifood_business_counts_2016_2025.csv", dtype={"geo_code": str})
    return census, value_trend, value_2021, noi_trend, noi_2021, receipts, biz


census, value_trend, value_2021, noi_trend, noi_2021, receipts, biz = load()
townships = [g for g in census["geography"].unique() if g not in (COUNTY, ONT)]


def val(item, unit, geo, year=2021, starts=False):
    """One number from the Census of Agriculture table, or None if suppressed/not available."""
    d = census[(census["geography"] == geo) & (census["year"] == year)]
    d = d[d["item"].str.startswith(item)] if starts else d[d["item"] == item]
    d = d[d["unit"].isna()] if unit is None else d[d["unit"] == unit]
    if d.empty or pd.isna(d["value"].iloc[0]):
        return None
    return float(d["value"].iloc[0])


def fmt(n, prefix=""):
    return "n/a" if n is None or pd.isna(n) else f"{prefix}{n:,.0f}"


def money(n):
    return "n/a" if n is None or pd.isna(n) else f"${n:,.0f}"


def share_chart(d, cat, order, place, ref, height, x_title):
    base = alt.Chart(d).encode(
        y=alt.Y(f"{cat}:N", sort=order, title=None, axis=alt.Axis(labelLimit=320)),
        yOffset=alt.YOffset("Place:N", sort=[place, ref]),
        x=alt.X("Share:Q", title=x_title, axis=alt.Axis(format="%")),
        color=alt.Color(
            "Place:N", scale=alt.Scale(domain=[place, ref], range=[ACCENT, BENCH]),
            legend=alt.Legend(title=None, orient="top"),
        ),
        tooltip=["Place", alt.Tooltip(f"{cat}:N"), alt.Tooltip("Count:Q", format=","),
                 alt.Tooltip("Share:Q", format=".1%")],
    )
    labels = base.mark_text(align="left", dx=3, fontSize=10).encode(
        text=alt.Text("Share:Q", format=".0%"), color=alt.value("gray")
    )
    return (base.mark_bar(cornerRadiusEnd=2) + labels).properties(height=height)


# ---- Sidebar -------------------------------------------------------------
with st.sidebar:
    st.header("Choose a place")
    place = st.selectbox("Geography", [COUNTY] + townships)
    ref_options = [ONT] if place == COUNTY else [COUNTY, ONT]
    ref = st.radio("Compare with", ref_options, horizontal=True)
    st.caption(
        "Source: Ontario Ministry of Agriculture, Food and Agribusiness (OMAFA) open data, built from "
        "Statistics Canada's Census of Agriculture (2006-2021) and Business Register (December 2025). "
        "Contains information licensed under the Open Government Licence – Ontario."
    )
    st.caption("Concept test. Not an official County product.")

# ---- Header --------------------------------------------------------------
st.title(f"Agriculture in {place}")
st.markdown(
    "Farms, land, crops, livestock and farm finances from the **2021 Census of Agriculture**, with "
    "trends back to 2006 (1991 for land values and farm income), plus agri-food business counts "
    "for **December 2025**. Compared with "
    f"{'Ontario' if ref == ONT else ref}."
)

farms = val("Total number of farms", None, place)
farms_ref = val("Total number of farms", None, ref)
farms_2016 = val("Total number of farms", None, place, 2016)
area = val("Total farm area", "Acres", place)
area_ref = val("Total farm area", "Acres", ref)
age = val("Average age of farm operators", "Years", place)
age_ref = val("Average age of farm operators", "Years", ref)
noi_geo = {COUNTY: COUNTY}.get(place, place)
noi_all = noi_2021[(noi_2021["gross_receipts_class"] == "All farms")].set_index("geography")
v21 = value_2021.set_index("geography")
noi_place = noi_all.loc[noi_geo, "avg_net_operating_income_per_farm"]
noi_ref = noi_all.loc[ref, "avg_net_operating_income_per_farm"]
vpa = v21.loc[place, "value_per_acre"]
vpa_ref = v21.loc[ref, "value_per_acre"]
rent = v21.loc[place, "rental_rate_per_acre"]
rent_ref = v21.loc[ref, "rental_rate_per_acre"]

# ---- Headline numbers ----------------------------------------------------
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Census farms, 2021", fmt(farms),
          delta=f"{farms - farms_2016:+,.0f} since 2016" if farms_2016 else None, delta_color="off",
          help=f"{farms / farms_ref:.1%} of {ref}'s {fmt(farms_ref)} farms.")
c2.metric("Average farm size", f"{area / farms:,.0f} acres",
          help=f"{fmt(area)} acres of farmland in total. {ref}: {area_ref / farms_ref:,.0f} acres per farm.")
c3.metric("Net income per farm", money(noi_place),
          help=f"Average net operating income: gross farm receipts minus operating expenses, 2020, averaged over all farms. {ref}: {money(noi_ref)}.")
c4.metric("Land value per acre", money(vpa),
          help=f"Value of farmland and buildings per acre, farmers' own estimate of market value, 2021. {ref}: {money(vpa_ref)}.")
if pd.notna(rent) and rent > 0:
    c5.metric("Cash rent per acre", money(rent), help=f"Cash rent paid per rented acre, 2020. {ref}: {money(rent_ref)}.")
else:
    c5.metric("Average age of operators", f"{age:.1f} years" if age else "n/a", help=f"{ref}: {age_ref:.1f} years.")

# Plain-language summary, built only from the numbers above.
summary = (
    f"{place} had **{fmt(farms)}** census farms in 2021 ({farms / farms_ref:.1%} of {ref}), averaging "
    f"**{area / farms:,.0f} acres** against {area_ref / farms_ref:,.0f} in {ref}. Average net operating income "
    f"was **{money(noi_place)}** per farm ({money(noi_ref)} in {ref}), and farmers valued their land and "
    f"buildings at **{money(vpa)}** an acre ({money(vpa_ref)} in {ref})."
)
if age and age_ref:
    summary += f" The average farm operator was **{age:.1f}** years old ({age_ref:.1f} in {ref})."
st.info(summary)

# ---- Farm types and commodity mix -----------------------------------------
left, right = st.columns(2)


def farm_types(geo):
    rows = [(short, val(item, "Farms reporting", geo)) for item, short in FARM_TYPES.items()]
    d = pd.DataFrame(rows, columns=["Farm type", "Count"]).fillna(0)
    d["Share"] = d["Count"] / d["Count"].sum()
    d["Place"] = geo
    return d


with left:
    st.subheader("What kind of farms")
    st.caption(
        f"Share of census farms by main type (the product that brings in the most revenue), 2021, "
        f"{place} and {ref}. Hover for counts."
    )
    ft = farm_types(place)
    order = ft.sort_values("Count", ascending=False)["Farm type"].tolist()
    st.altair_chart(
        share_chart(pd.concat([ft, farm_types(ref)]), "Farm type", order, place, ref, 420, "Share of farms"),
        width="stretch",
    )

with right:
    st.subheader("Where farm sales come from")
    rc = receipts[receipts["geography"].isin([COUNTY, ONT])].copy()
    total_rc = rc.groupby("geography")["total_farm_cash_receipts_millions"].first()
    st.caption(
        f"Share of 2021 farm cash receipts by commodity, Huron County (${total_rc[COUNTY]:,.0f} million) and "
        f"Ontario (${total_rc[ONT]:,.0f} million). County level only."
    )
    rc = rc.rename(columns={"commodity_group": "Commodity", "share_of_farm_cash_receipts": "Share",
                            "geography": "Place"})
    rc["Count"] = rc["Share"] * rc["total_farm_cash_receipts_millions"]
    order = rc[rc["Place"] == COUNTY].sort_values("Share", ascending=False)["Commodity"].tolist()
    chart = share_chart(rc, "Commodity", order, COUNTY, ONT, 420, "Share of farm cash receipts")
    st.altair_chart(chart, width="stretch")

# ---- Crops and livestock -----------------------------------------------------
st.subheader(f"Crops and livestock: {place}")
st.caption(
    f"2021 Census of Agriculture. The last column is {place}'s share of the {ref} total. "
    "'n/a' means Statistics Canada suppressed the number to protect confidentiality."
)


def item_table(items, unit, label):
    out = []
    for it in items:
        a, b = val(it, unit, place), val(it, unit, ref)
        out.append({label: it, place: a, ref: b, f"Share of {ref}": (100 * a / b) if a is not None and b else None})
    return pd.DataFrame(out)


col_config = {f"Share of {ref}": st.column_config.NumberColumn(format="%.1f%%")}
a, b = st.columns(2)
with a:
    crops = item_table(CROPS, "Acres", "Crop (acres)")
    st.dataframe(crops, hide_index=True, width="stretch", column_config={
        place: st.column_config.NumberColumn(format="localized"),
        ref: st.column_config.NumberColumn(format="localized"), **col_config})
with b:
    stock = item_table(LIVESTOCK, "Number", "Livestock (head)")
    st.dataframe(stock, hide_index=True, width="stretch", column_config={
        place: st.column_config.NumberColumn(format="localized"),
        ref: st.column_config.NumberColumn(format="localized"), **col_config})

# ---- Change over time -------------------------------------------------------
st.subheader("Change since 2006")
metric = st.selectbox("Measure", list(TRENDS))
item, unit = TRENDS[metric]
starts = item == GROSS
rows = []
for geo in [place, ref]:
    for y in [2006, 2011, 2016, 2021]:
        rows.append({"Place": geo, "Year": y, "Value": val(item, unit, geo, y, starts=starts)})
tr = pd.DataFrame(rows).dropna()
if tr.empty:
    st.info("No data for this measure.")
else:
    base_vals = tr[tr["Year"] == tr["Year"].min()].set_index("Place")["Value"]
    tr["Index"] = tr.apply(lambda r: 100 * r["Value"] / base_vals[r["Place"]], axis=1)
    first = int(tr["Year"].min())
    line = (
        alt.Chart(tr)
        .mark_line(point=True)
        .encode(
            x=alt.X("Year:O", title=None),
            y=alt.Y("Index:Q", title=f"Index, {first} = 100", scale=alt.Scale(zero=False)),
            color=alt.Color("Place:N", scale=alt.Scale(domain=[place, ref], range=[ACCENT, BENCH]),
                            legend=alt.Legend(title=None, orient="top")),
            tooltip=["Place", "Year", alt.Tooltip("Value:Q", format=",.1f"), alt.Tooltip("Index:Q", format=".0f")],
        )
        .properties(height=300)
    )
    t1, t2 = st.columns([2, 1])
    t1.altair_chart(line, width="stretch")
    wide = tr.pivot(index="Year", columns="Place", values="Value")[[place, ref]]
    t2.dataframe(wide, width="stretch", column_config={
        c: st.column_config.NumberColumn(format="localized") for c in wide.columns})
    p0, p1 = wide[place].iloc[0], wide[place].iloc[-1]
    r0, r1 = wide[ref].iloc[0], wide[ref].iloc[-1]
    t2.caption(f"{place}: {p1 / p0 - 1:+.0%} since {first}. {ref}: {r1 / r0 - 1:+.0%}.")
st.caption(
    "Statistics Canada refined how farms are assigned to places and some boundaries changed between "
    "censuses, so compare years with care, especially for townships. Dollar figures are not adjusted for "
    "inflation."
)

# ---- Farm finances ------------------------------------------------------------
st.subheader("Land values, rents and farm income")
f1, f2 = st.columns(2)
places3 = [COUNTY, WEST, ONT]
colors3 = [ACCENT, THIRD, BENCH]
with f1:
    m = st.radio("Show", ["Value of land and buildings per acre", "Cash rent per rented acre"], horizontal=True,
                 label_visibility="collapsed")
    key = "value_land_buildings_per_acre" if m.startswith("Value") else "rental_rate_per_acre"
    d = value_trend[value_trend["measure"] == key].copy()
    st.caption(f"{m}, census years 1991-2021, dollars of the day. County, region and province only.")
    st.altair_chart(
        alt.Chart(d).mark_line(point=True).encode(
            x=alt.X("year:O", title=None),
            y=alt.Y("value:Q", title="$ per acre", axis=alt.Axis(format="$,.0f")),
            color=alt.Color("geography:N", scale=alt.Scale(domain=places3, range=colors3),
                            legend=alt.Legend(title=None, orient="top")),
            tooltip=[alt.Tooltip("geography:N", title="Place"), alt.Tooltip("year:O", title="Census"),
                     alt.Tooltip("value:Q", format="$,.0f", title="$ per acre")],
        ).properties(height=300),
        width="stretch",
    )
with f2:
    st.markdown("**Average net operating income per farm**")
    d = noi_trend[noi_trend["gross_receipts_class"] == "All farms"]
    st.caption("Gross farm receipts minus operating expenses, averaged over all farms, 1991-2021 censuses "
               "(income for the year before each census). Dollars of the day.")
    st.altair_chart(
        alt.Chart(d).mark_line(point=True).encode(
            x=alt.X("year:O", title=None),
            y=alt.Y("avg_net_operating_income_per_farm:Q", title="$ per farm", axis=alt.Axis(format="$,.0f")),
            color=alt.Color("geography:N", scale=alt.Scale(domain=places3, range=colors3),
                            legend=alt.Legend(title=None, orient="top")),
            tooltip=[alt.Tooltip("geography:N", title="Place"), alt.Tooltip("year:O", title="Census"),
                     alt.Tooltip("avg_net_operating_income_per_farm:Q", format="$,.0f", title="$ per farm")],
        ).properties(height=300),
        width="stretch",
    )

def finances(geo, year=2021):
    """Sales, costs and income for one place (OMAFA net operating income file; farm area from the census)."""
    acres = val("Total farm area", "Acres", geo, year)
    if geo not in noi_all.index or acres is None:
        return None
    n, sales, costs = noi_all.loc[geo, ["farms_reporting", "gross_farm_receipts", "operating_expenses"]]
    noi = sales - costs
    return {
        "Sales (gross farm receipts) per farm": sales / n,
        "Operating costs per farm": costs / n,
        "Net operating income per farm": noi / n,
        "Sales per acre of farmland": sales / acres,
        "Net operating income per acre of farmland": noi / acres,
        "Cents kept from each $1 of sales": 100 * noi / sales,
    }


st.markdown("**Farm sales, costs and income, 2020**")
fp, fr = finances(place), finances(ref)
if fp and fr:
    st.caption(
        "Net operating income is what's left of farm sales after cash operating costs (feed, seed, fertilizer, "
        "fuel, wages, rent, interest and so on), before depreciation and taxes. It's the standard Census of "
        "Agriculture income measure that OMAFA publishes. Per-acre figures divide by all farmland, owned and rented. "
        "'Cents kept from each $1 of sales' is the operating margin."
    )
    rows = [{"Measure": k, place: round(fp[k], 1 if k.startswith("Cents") else 0),
             ref: round(fr[k], 1 if k.startswith("Cents") else 0), "Difference": 100 * (fp[k] / fr[k] - 1)}
            for k in fp]
    fin = pd.DataFrame(rows)
    st.dataframe(fin, hide_index=True, width="stretch", column_config={
        place: st.column_config.NumberColumn(format="localized"),
        ref: st.column_config.NumberColumn(format="localized"),
        "Difference": st.column_config.NumberColumn(f"{place} vs {ref}", format="%+.0f%%"),
    })
    st.caption(
        f"Dollar amounts, except the last row (cents). Income is for 2020, the year before the 2021 census. "
        f"{place}'s farms took in {money(fp['Sales per acre of farmland'])} of sales per acre of farmland, "
        f"against {money(fr['Sales per acre of farmland'])} in {ref}, and kept "
        f"{fp['Cents kept from each $1 of sales']:.0f} cents of each dollar ({fr['Cents kept from each $1 of sales']:.0f} "
        f"in {ref})."
    )

st.markdown("**Townships compared, 2021 census (sales and income for 2020)**")
tw = value_2021[value_2021["geography"].isin([COUNTY] + townships)].merge(
    noi_all[["avg_net_operating_income_per_farm"]], left_on="geography", right_index=True, how="left"
)
tw = tw.merge(noi_all[["gross_farm_receipts", "noi_per_dollar_receipts"]], left_on="geography", right_index=True,
              how="left")
tw["sales_per_acre"] = (tw["gross_farm_receipts"] / tw["total_farm_acres"]).round(0)
tw["cents_kept"] = (100 * tw["noi_per_dollar_receipts"]).round(1)
tw = tw[["geography", "farms_reporting", "total_farm_acres", "value_per_acre", "share_area_rented",
         "sales_per_acre", "avg_net_operating_income_per_farm", "cents_kept"]]
tw.columns = ["Place", "Farms", "Farm acres", "Value per acre ($)", "Area rented",
              "Sales per acre ($)", "Net income per farm ($)", "Cents kept per $1"]
tw[["Value per acre ($)", "Net income per farm ($)"]] = tw[
    ["Value per acre ($)", "Net income per farm ($)"]].round(0)
tw["Area rented"] = tw["Area rented"] * 100
st.dataframe(tw, hide_index=True, width="stretch", column_config={
    "Farms": st.column_config.NumberColumn(format="localized"),
    "Farm acres": st.column_config.NumberColumn(format="localized"),
    "Value per acre ($)": st.column_config.NumberColumn(format="localized"),
    "Area rented": st.column_config.NumberColumn(format="%.1f%%"),
    "Net income per farm ($)": st.column_config.NumberColumn(format="localized"),
    "Sales per acre ($)": st.column_config.NumberColumn(format="localized"),
    "Cents kept per $1": st.column_config.NumberColumn(format="%.1f"),
})
st.caption("Cash rent per acre is published for the county but suppressed for townships.")

# ---- Agri-food businesses -------------------------------------------------------
st.subheader("Farm businesses on the Business Register")
b25 = biz[biz["ref_period"] == "2025-12"]
incl = st.radio("Count", ["Locations with employees", "All locations, including those without employees"],
                horizontal=True, label_visibility="collapsed")
size_key = "Total with employees" if incl.startswith("Locations with") else "Net"
ag = b25[(b25["naics"].isin(AG_NAICS)) & (b25["size"] == size_key)]
by_muni = ag[~ag["geography"].isin([COUNTY, ONT])].pivot_table(index="geography", columns="naics", values="count",
                                                                aggfunc="sum").fillna(0)
by_muni = by_muni.rename(columns={AG_NAICS[0]: "Crop production (111)", AG_NAICS[1]: "Animal production (112)"})
long = by_muni.reset_index().melt(id_vars="geography", var_name="Industry", value_name="Locations")
long["Selected"] = (long["geography"] == place) | (place == COUNTY)
muni_order = by_muni.sum(axis=1).sort_values(ascending=False).index.tolist()
g1, g2 = st.columns([3, 2])
with g1:
    st.caption(
        f"Business locations in crop production (NAICS 111) and animal production (NAICS 112) by municipality, "
        f"December 2025 ({incl.lower()}). Goderich has no farms."
    )
    st.altair_chart(
        alt.Chart(long).mark_bar().encode(
            x=alt.X("Locations:Q", title="Business locations", stack="zero", axis=alt.Axis(labelFlush=False)),
            y=alt.Y("geography:N", sort=muni_order, title=None, axis=alt.Axis(labelOverlap=False, labelLimit=220, labelFlush=False)),
            color=alt.Color("Industry:N", scale=alt.Scale(range=[ACCENT, THIRD]),
                            legend=alt.Legend(title=None, orient="top")),
            opacity=alt.condition("datum.Selected", alt.value(1.0), alt.value(0.35)),
            tooltip=[alt.Tooltip("geography:N", title="Municipality"), "Industry",
                     alt.Tooltip("Locations:Q", format=",")],
        ).properties(height=320),
        width="stretch",
    )
with g2:
    sz = b25[(b25["naics"].isin(AG_NAICS)) & (b25["size"].isin(SIZE_BANDS)) &
             (b25["geography"].isin([COUNTY, ONT]))].groupby(["geography", "size"])["count"].sum().reset_index()
    sz["Share"] = sz["count"] / sz.groupby("geography")["count"].transform("sum")
    sz = sz.rename(columns={"geography": "Place", "size": "Employees", "count": "Count"})
    st.caption("Farm business locations with employees (NAICS 111 and 112) by number of employees, "
               "Huron County and Ontario, December 2025.")
    st.altair_chart(share_chart(sz, "Employees", SIZE_BANDS, COUNTY, ONT, 320, "Share of locations"),
                    width="stretch")

hc = b25[(b25["naics"].isin(AG_NAICS)) & (b25["geography"] == COUNTY)].groupby("size")["count"].sum()
st.caption(
    f"Huron County: {hc['Net']:,.0f} farm business locations in total, of which {hc['Total with employees']:,.0f} "
    "have employees. Locations without employees include many small and hobby operations and holding entities; "
    "counts are not a measure of farm numbers (see census farms above)."
)
st.caption(
    "Source: Statistics Canada, Business Register, Canadian Business Counts, December 2025, as republished by "
    "OMAFA in *Ontario business, agri-food, and farm data profiles* (Huron). Contains information licensed under "
    "the Open Government Licence – Ontario. The Business counts page uses Statistics Canada's June 2026 release, "
    "so its totals differ slightly."
)

# ---- Data and notes ------------------------------------------------------------------
with st.expander("Download the data behind this page"):
    files = {
        "Census of Agriculture 2006-2021, Ontario, Huron County and townships": "omafa_ag_census_2006_2021.csv",
        "Farmland value and cash rent per acre 1991-2021": "omafa_farmland_value_rent_1991_2021.csv",
        "Farmland value and rent by township, 2021": "omafa_farmland_value_rent_2021_by_township.csv",
        "Net operating income per farm 1991-2021": "omafa_net_operating_income_1991_2021.csv",
        "Net operating income by township and receipts class, 2021": "omafa_net_operating_income_2021_by_township.csv",
        "Farm cash receipts by commodity, 2021": "omafa_farm_cash_receipts_share_2021.csv",
        "Agri-food business location counts 2016-2025": "omafa_agrifood_business_counts_2016_2025.csv",
    }
    for label, fn in files.items():
        st.download_button(label + " (CSV)", (DATA / fn).read_bytes(), file_name=fn, mime="text/csv")

with st.expander("About this data"):
    st.markdown(
        """
- **Census farms** are operations that produce agricultural products for sale, as counted by Statistics
  Canada's Census of Agriculture (May 2021, 2016, 2011, 2006). Income and receipts are for the year before
  each census.
- **Places:** the county and its eight rural townships. Goderich has no farms, so it has no Census of Agriculture row.
- **Farm type** is the commodity that brings in the most revenue (NAICS farm type), so a farm counts once.
- **Farmland value** is the farm operator's estimate of the market value of land and buildings. **Cash rent**
  is rent paid divided by acres rented from others.
- **Net operating income** is gross farm receipts minus farm operating expenses. It is before depreciation
  and is not the same as farm family income.
- **Farm cash receipts** shares come from OMAFA's economic impact summary for 2021, county level only.
- **Business counts** are business locations from Statistics Canada's Business Register in December 2025,
  as republished by OMAFA. They count locations, not farms, and are not a measure of openings or closures.
  The business counts page uses June 2026 data, so its sector totals differ slightly.
- 2021 figures for boars and for sows and gilts look swapped in the source file, so they are left out.
- Sources: OMAFA, *Ontario business, agri-food, and farm data profiles* (Huron), *Estimated value and rental
  rate of farmland by county and township*, *Average net operating income by region and county*, and
  *Economic Impact Summary*, all at data.ontario.ca. Contains information licensed under the Open Government
  Licence – Ontario.
"""
    )
