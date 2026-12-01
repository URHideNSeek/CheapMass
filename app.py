from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title="Cheap Mass | Military Robotics Acquisition Economics",layout="wide",initial_sidebar_state="expanded")
DOMAINS = ["Airborne","Ground","Nearshore / inland water","Oceanic","Air–land hybrid"]
APPLICATIONS = ["Search and rescue","Medical support and evacuation","Explosive ordnance disposal / public safety","Logistics and resupply","Infrastructure inspection","Environmental monitoring","Hydrographic surveying","Base maintenance","Communications support"]
MARKETS = ["United States — sourcing eligibility documented","United States — open commercial market","Europe","Ukraine","Taiwan","China","Japan","Rest of world"]
CATEGORIES = {"Disposable":"Replacement is expected rather than routine recovery.","Attritable":"Loss may be economically acceptable; reuse may still be desirable.","Recoverable":"Recovery and inspection are expected.","Repairable":"Repair is supported when justified by condition and lifecycle economics.","Maintainable / reusable":"Continued service and planned maintenance are expected."}
FILES = ["commercial_prices.csv","international_retail_observations.csv","acquisition_awards.csv","public_sector_cost_context.csv"]
@st.cache_data
def load():
    return {f:pd.read_csv(ROOT/"data"/f) for f in FILES if (ROOT/"data"/f).exists()}
data=load()
with st.sidebar:
    st.header("Select configuration")
    domain=st.radio("Operating domain",DOMAINS)
    application=st.radio("Military support application",APPLICATIONS)
    category=st.radio("Lifecycle category",list(CATEGORIES))
    st.caption(CATEGORIES[category])
    st.divider()
    st.subheader("Integration")
    cop=st.checkbox("Common information / COP data plane")
    st.caption("Publishes observations, status and other authorized information to a shared operating picture.")
    c2=st.checkbox("Common supervisory control plane")
    st.caption("Receives authorized supervisory instructions. Adds interface, assurance and authorization requirements.")
st.title("Cheap Mass Calculator")
st.caption("Unseen Robotics | Military robotics acquisition economics and public procurement evidence")
calc,sources=st.tabs(["Calculator","Source Data"])
with calc:
    st.subheader(f"{domain} · {application}")
    st.caption(f"{category} | COP: {'Included' if cop else 'Not requested'} | Control: {'Included' if c2 else 'Not requested'}")
    st.info("Published acquisition costs do not establish lifecycle category thresholds. No validated category-specific regional prices or five-year forecasts are available yet. Missing estimates are not replaced with invented figures.")
    cols=st.columns(4)
    for i,market in enumerate(MARKETS):
        with cols[i%4]:
            st.metric(market,"Not established")
    st.subheader("Price outlook | 2026–2031")
    fig=go.Figure()
    fig.update_layout(xaxis=dict(range=[2026,2031],tickmode="array",tickvals=list(range(2026,2032)),title="Year"),yaxis=dict(title="USD per unit",showticklabels=False),height=380,annotations=[dict(text="No validated forecast series",xref="paper",yref="paper",x=.5,y=.5,showarrow=False)])
    st.plotly_chart(fig,use_container_width=True)
    st.subheader("Published price evidence for this domain")
    st.caption("Context only: not filtered by unverified mission, lifecycle classification, or integration status. Original currencies retained. Contract totals are not unit prices.")
    found=False
    for f,df in data.items():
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
    st.markdown("### Air Force doctrinal reference: F2T2EA")
    st.caption("Find, Fix, Track, Target, Engage, Assess are doctrinal functions, not verified acquisition cost categories. Existing observations are not attributed to these functions.")
    doctrine = pd.read_csv(ROOT/"data"/"doctrinal_reference.csv")
    st.dataframe(doctrine,hide_index=True,use_container_width=True,column_config={"source_url":st.column_config.LinkColumn("Doctrine source")})
    st.download_button("Download doctrinal taxonomy",doctrine.to_csv(index=False),"doctrinal_reference.csv","text/csv")
    st.markdown("### Method and limitations")
    st.write("Lifecycle categories are working definitions, not universal military price bands. Integration costs depend on interfaces, assurance, recurring support and contract scope. The database does not yet support matched regional thresholds, NDAA premiums or forecasts.")
    st.markdown("[Repair / replacement policy](https://www.esd.whs.mil/Portals/54/Documents/DD/issuances/dodm/414001_vol04.pdf) · [GAO acquisition cost study](https://www.gao.gov/products/gao-24-106924)")
