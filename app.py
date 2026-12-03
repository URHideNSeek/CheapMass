from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title="Cheap Mass | Robotics Acquisition and Lifecycle Economics",layout="wide",initial_sidebar_state="expanded")
st.markdown("""<style>
[data-testid="stSidebar"] {width: 180px !important; min-width: 180px !important; max-width: 180px !important;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap: 0.45rem;}
[data-testid="stSidebar"] button {padding: 0.25rem 0.35rem; font-size: 0.85rem; overflow-wrap: anywhere;}
</style>""", unsafe_allow_html=True)
DOMAINS = ["Airborne","Ground","Nearshore / inland water","Oceanic","Air–land hybrid"]
CLASSES = {"Micro": "Up to 2 kg", "Small": "Over 2–25 kg", "Medium": "Over 25–150 kg", "Large": "Over 150–600 kg", "Heavy": "Over 600 kg"}
CATEGORIES = {"Disposable":"Replacement is expected rather than routine recovery.","Attritable":"Loss may be economically acceptable; reuse may still be desirable.","Recoverable":"Recovery and inspection are expected.","Repairable":"Repair is supported when justified by condition and lifecycle economics.","Maintainable / reusable":"Continued service and planned maintenance are expected."}
FILES = ["commercial_prices.csv","international_retail_observations.csv","acquisition_awards.csv","public_sector_cost_context.csv"]
@st.cache_data
def load():
    return {f:pd.read_csv(ROOT/"data"/f) for f in FILES if (ROOT/"data"/f).exists()}
data=load()
DOMAIN_HELP = {
    "Airborne":"Robots primarily operating in flight.",
    "Ground":"Robots primarily operating on land.",
    "Nearshore / inland water":"Lakes, rivers, streams, creeks and coastal waters.",
    "Oceanic":"Open-ocean platforms.",
    "Air–land hybrid":"Platforms combining flight and sustained landed operation."
}
def choose(label, options, descriptions, key):
    if label:
        st.markdown("**"+label+"**")
    if key not in st.session_state or st.session_state[key] not in options:
        st.session_state[key] = options[0]
    for i, option in enumerate(options):
        if st.button(option, key=f"{key}_{i}", help=descriptions[option],
                     type="primary" if st.session_state[key] == option else "secondary",
                     use_container_width=True):
            st.session_state[key] = option
            st.rerun()
    return st.session_state[key]

def retail_observations():
    frames=[]
    for name in ["commercial_prices.csv","international_retail_observations.csv"]:
        if name not in data:
            continue
        df=data[name].copy()
        df["market"] = df["region"] if "region" in df else df["market"]
        if "country" not in df: df["country"]=df["market"]
        df["price"]=pd.to_numeric(df["price"],errors="coerce")
        frames.append(df)
    if not frames: return pd.DataFrame()
    return pd.concat(frames,ignore_index=True).dropna(subset=["price"]).drop_duplicates(subset=["market","product","configuration","price","currency","source_url"])

with st.sidebar:
    st.header("Select configuration")
    domain=choose("Operating Domain",DOMAINS,DOMAIN_HELP,"domain_choice")
    platform_class=choose("Platform Class",list(CLASSES),CLASSES,"platform_class")
    category=choose("Lifecycle category",list(CATEGORIES),CATEGORIES,"category_choice")
st.title("Cheap Mass Calculator")
st.caption("Acquisition research revision 17 · 2026-12-03")
st.caption("Global robotics acquisition and lifecycle economics")
calc,sources=st.tabs(["Calculator","Source Data"])
with calc:
    st.subheader(f"{domain} · {platform_class} · {category}")
    lead=st.slider("Replacement lead time (months)",0,24,3,help="User-selected replacement waiting period, not a supplier quotation.")
    st.caption(f"Replacement waiting period: {lead} months. Longer waits increase potential service interruption; repair feasibility, spares and service value determine the economic impact. No automatic lifecycle reclassification.")
    st.caption("Published commercial equipment listings; lifecycle and lead-time selections do not change observed purchase prices.")
    left,right=st.columns([1,3])
    fx=pd.read_csv(ROOT/"data"/"fx_reference_2025.csv")
    rates={row.currency: row.quoted_rate if row.quote_direction=="USD per foreign unit" else 1/row.quoted_rate for row in fx.itertuples()}
    rates["USD"]=1.0
    retail=retail_observations()
    subset=retail[retail["domain"].eq(domain)].copy() if not retail.empty else pd.DataFrame()
    regions=["United States","Europe","Ukraine","Taiwan","China","Japan","Rest of world"]
    specs=pd.read_csv(ROOT/"data"/"commercial_mass_reference.csv")
    if not subset.empty:
        subset=subset.merge(specs[["product","platform_class"]],on="product",how="inner")
        subset=subset[subset["platform_class"].eq(platform_class)]
    summaries={}
    if not subset.empty:
        subset["usd"]=subset["price"]*subset["currency"].map(rates)
        subset=subset.dropna(subset=["usd"])
        # Preserve different products and configurations; avoid repeated identical listings.
        subset=subset.drop_duplicates(subset=["market","product","configuration","price","currency"])
        for market,group in subset.groupby("market"):
            summaries[market]=(group["usd"].min(),group["usd"].max())
    order=["United States"]+sorted(regions[1:],key=lambda m:summaries.get(m,(float("inf"),))[0])
    with left:
        st.subheader("Latest recorded prices")
        st.caption("USD · 2025 reference")
        for market in order:
            if market in summaries:
                low,high=summaries[market]
                value=f"${low:,.0f}" if round(low)==round(high) else f"${low:,.0f}–${high:,.0f}"
            else:
                value="No data"
            st.metric(market,value)
    with right:
        st.subheader("Historical prices")
        fig=go.Figure()
        fig.update_layout(height=620,xaxis_title="Year",yaxis_title="USD",yaxis_tickprefix="$",hovermode="x unified",legend=dict(orientation="h",y=-0.2))
        if not fig.data:
            fig.add_annotation(text="No comparable historical price series available",xref="paper",yref="paper",x=.5,y=.5,showarrow=False)
        st.plotly_chart(fig,use_container_width=True)
        st.caption("No class-matched historical retail series established. Aggregate government and industrial series are in Source Data.")
with sources:
    st.markdown("### Published observations")
    st.caption("Historical listings and public contracts; not a certification of sourcing eligibility. Different configurations, currencies and contract scopes are not directly comparable.")
    for f,df in data.items():
        st.subheader(f.replace("_"," ").replace(".csv","").title())
        st.dataframe(df,hide_index=True,use_container_width=True,column_config={"source_url":st.column_config.LinkColumn("Source")})
        st.download_button("Download CSV",df.to_csv(index=False),f,"text/csv",key=f)
    st.markdown("### Historical civilian acquisition series")
    historical=pd.read_csv(ROOT/"data"/"civilian_historical_series.csv")
    st.dataframe(historical,hide_index=True,column_config={"source_url":st.column_config.LinkColumn("Source"),"average_usd_2023":st.column_config.NumberColumn("Average (2023 USD)",format="$%.0f")})
    st.download_button("Download historical series",historical.to_csv(index=False),"civilian_historical_series.csv","text/csv")
    st.markdown("### Exchange-rate reference")
    st.caption("2025 annual reference averages are not transaction-date rates. They are retained for audit; historical contract amounts are not converted using mismatched years.")
    fx=pd.read_csv(ROOT/"data"/"fx_reference_2025.csv")
    st.dataframe(fx,hide_index=True,column_config={"source_url":st.column_config.LinkColumn("Source")})
    st.markdown("### Commercial mass classifications")
    st.dataframe(pd.read_csv(ROOT/"data"/"commercial_mass_reference.csv"),hide_index=True,column_config={"source_url":st.column_config.LinkColumn("Source")})
    st.markdown("### Industrial equipment historical context")
    st.dataframe(pd.read_csv(ROOT/"data"/"industrial_historical_series.csv"),hide_index=True,column_config={"source_url":st.column_config.LinkColumn("Source")})
    st.markdown("### Method and limitations")
    st.write("Lifecycle categories are working definitions, not universal commercial price bands. Mass categories are research conventions, not military standards. Lead time is a user assumption, not a verified delivery promise. No lifecycle price thresholds are established.")
