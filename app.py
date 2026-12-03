from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title="Cheap Mass | Robotics Acquisition and Lifecycle Economics",layout="wide",initial_sidebar_state="expanded")
DOMAINS = ["Airborne","Ground","Nearshore / inland water","Oceanic","Air–land hybrid"]
APPLICATIONS = ["Search and rescue","Medical support and evacuation","Explosive ordnance disposal / public safety","Logistics and resupply","Infrastructure inspection","Environmental monitoring","Hydrographic surveying","Base maintenance","Communications support"]
MARKETS = ["United States — sourcing eligibility documented","United States — open commercial market","Europe","Ukraine","Taiwan","China","Japan","Rest of world"]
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
APP_HELP = {
    "Search and rescue":"Locating and assisting people in distress.",
    "Medical support and evacuation":"Supporting patient care and transport.",
    "Explosive ordnance disposal / public safety":"Supporting qualified personnel in hazard removal.",
    "Logistics and resupply":"Transporting supplies and equipment.",
    "Infrastructure inspection":"Inspecting facilities and infrastructure.",
    "Environmental monitoring":"Measuring environmental conditions.",
    "Hydrographic surveying":"Surveying water bodies and underwater terrain.",
    "Base maintenance":"Supporting routine facility upkeep.",
    "Communications support":"Supporting authorized communications availability."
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
    missions=["Find","Fix","Track","Target","Engage","Assess"]
    descriptions=dict(zip(missions,["Discover a potential target.","Establish identity and location.","Maintain awareness of location and status.","Evaluate and decide on an authorized response.","Execute an authorized action.","Evaluate results against objectives."]))
    source="Plain-language summary of Air Force AFDP 3-60, Targeting."
    st.markdown("**Military Missions**",help="F2T2EA: Find, Fix, Track, Target, Engage, Assess. https://www.doctrine.af.mil/Portals/61/documents/AFDP_3-60/3-60-AFDP-TARGETING.pdf")
    mission=choose("",missions,{m:descriptions[m]+" "+source for m in missions},"mission_choice")
    category=choose("Lifecycle category",list(CATEGORIES),CATEGORIES,"category_choice")
    st.divider()
    st.subheader("Integration")
    cop=st.checkbox("Common information / COP data plane",help="Shared information interface for authorized observations and system status; integration cost is not established.")
    st.caption("Publishes observations, status and other authorized information to a shared operating picture.")
    c2=st.checkbox("Common supervisory control plane",help="Interface for authorized supervisory instructions; integration and assurance costs are not established.")
    st.caption("Receives authorized supervisory instructions. Adds interface, assurance and authorization requirements.")
st.title("Cheap Mass Calculator")
st.caption("Acquisition research revision 13 · 2026-12-03")
st.caption("Global robotics acquisition and lifecycle economics")
calc,sources=st.tabs(["Calculator","Source Data"])
with calc:
    st.subheader(f"{domain} | Acquisition research")
    st.caption(f"Selected military mission: {mission}. Published price evidence is independent of this selection.")
    st.caption(f"{category} | COP: {'Included' if cop else 'Not requested'} | Control: {'Included' if c2 else 'Not requested'}")
    st.subheader("Published price observations")
    st.caption("Historical commercial mobility-class evidence, independent of mission, lifecycle and integration selections. Prices are in their original currencies; they are not affordability thresholds.")
    retail=retail_observations()
    subset=retail[retail["domain"].eq(domain)] if not retail.empty else pd.DataFrame()
    if not subset.empty:
        groups=list(subset.groupby(["market","currency"]))
        for offset in range(0,len(groups),3):
            cols=st.columns(3)
            for col, ((market,currency), group) in zip(cols,groups[offset:offset+3]):
                low,high=group["price"].min(),group["price"].max()
                value=f"{low:,.0f}" if low==high else f"{low:,.0f}–{high:,.0f}"
                col.metric(market,value+" "+currency,help="Observed advertised price range; configurations may differ.")
        for currency,group in subset.groupby("currency"):
            chart=go.Figure(go.Scatter(x=group["market"],y=group["price"],mode="markers",text=group["product"]+" · "+group["configuration"],hovertemplate="%{x}<br>%{text}<br>%{y:,.0f} "+currency+"<extra></extra>"))
            chart.update_layout(title=f"Advertised price observations ({currency})",yaxis_title=currency,height=280)
            st.plotly_chart(chart,use_container_width=True,key="retail_"+currency)
    else:
        st.info("Data gap: no commercial price observations for this domain.")
    if domain == "Airborne":
        historical_path = ROOT / "data" / "civilian_historical_series.csv"
        if historical_path.exists():
            hist = pd.read_csv(historical_path)
            st.subheader("Historical civilian government acquisition prices")
            st.caption("Department of the Interior; approximate chart readings in constant 2023 USD. No purchases in FY2021. Historical observations only.")
            chart=go.Figure(go.Scatter(x=hist["year"],y=hist["average_usd_2023"],mode="markers",connectgaps=False,hovertemplate="FY %{x}<br>$%{y:,.0f} (2023 USD)<extra></extra>"))
            chart.update_layout(yaxis_title="2023 USD per aircraft",xaxis_title="Fiscal year",height=300)
            st.plotly_chart(chart,use_container_width=True,key="civilian_historical")
    st.subheader("Five-year outlook")
    st.caption("Data gap: comparable historical series and validated forecasting assumptions are not available. No forecast is inferred from unrelated prices.")
    st.subheader("Published price evidence for this domain")
    st.caption("Context only: not filtered by unverified mission, lifecycle classification, or integration status. Original currencies retained. Contract totals are not unit prices.")
    found=False
    for f,df in data.items():
        if "domain" not in df.columns: continue
        mask=df["domain"].eq(domain)
        if domain in ["Nearshore / inland water","Oceanic"]:
            mask=mask | df["domain"].eq("Maritime")
        subset=df[mask]
        if not subset.empty:
            found=True
            st.markdown("**"+f.replace("_"," ").replace(".csv","").title()+"**")
            st.dataframe(subset,hide_index=True,use_container_width=True,column_config={"source_url":st.column_config.LinkColumn("Source")})
    if not found: st.info("No domain-specific observations collected yet.")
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
    st.markdown("### Military mission terminology")
    st.dataframe(pd.read_csv(ROOT/"data"/"doctrinal_reference.csv"),hide_index=True,column_config={"source_url":st.column_config.LinkColumn("Source")})
    st.markdown("### Method and limitations")
    st.write("Lifecycle categories are working definitions, not universal commercial price bands. Integration costs depend on interfaces, assurance, recurring support and contract scope. The database does not yet support matched regional thresholds, NDAA premiums or forecasts.")
