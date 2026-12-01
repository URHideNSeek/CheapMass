from pathlib import Path
import json
import pandas as pd
import plotly.express as px
import streamlit as st
from model.calculator import project, allocation

ROOT = Path(__file__).parent
a = json.loads((ROOT / "model/assumptions.json").read_text())
st.set_page_config(page_title="Cheap Mass | Civilian Robotics Economics", layout="wide")
st.title("Cheap Mass Calculator")
st.caption("Unseen Robotics | Public civilian robotics budget scenarios")
st.warning("Research preview: published retail and historical acquisition observations are not validated affordability thresholds. No country estimates are inferred from missing data.")
calc, assumptions, sources = st.tabs(["Calculator", "Assumptions", "Source data"])
with calc:
    domain = st.selectbox("Operating domain", a["domains"])
    mission = st.selectbox("Civilian application", a["missions"])
    st.caption("These selectors identify the scenario; no unsupported domain or mission multipliers are applied.")
    quantity = st.number_input("Fleet quantity", min_value=1, value=100)
    data_plane = st.checkbox("Common information / data plane")
    control_plane = st.checkbox("Common supervisory control plane (civilian)")
    premium = 0.0
    for enabled, label in [(data_plane,"Data interface"),(control_plane,"Supervisory interface")]:
        if enabled:
            nre = st.number_input(label+" one-time engineering budget (USD)", min_value=0., value=0.)
            recurring = st.number_input(label+" recurring per-unit allowance (USD)", min_value=0., value=0.)
            premium += allocation(nre,recurring,quantity)
    st.subheader("Enter civilian equipment budget scenarios")
    st.caption("Zero means no estimate. Inputs are user assumptions, not validated market prices.")
    series = []
    for market in a["markets"]:
        base = st.number_input(market+" (USD)", min_value=0., value=0., step=100.)
        if base:
            change = st.number_input(market+" annual change (%)", min_value=-50., max_value=50., value=0.)
            for i,v in enumerate(project(base+premium,change/100,a["horizon"])):
                series.append({"Year":a["base_year"]+i,"Market":market,"Scenario USD":v})
    if series:
        fig = px.line(pd.DataFrame(series), x="Year",y="Scenario USD",color="Market",markers=True)
        fig.update_layout(hovermode="x unified")
        st.plotly_chart(fig,use_container_width=True)
    else:
        st.info("Enter at least one budget scenario to display the interactive five-year chart.")
    st.caption("Constant-dollar scenarios. No prediction or compliance certification. Integration allowance excludes unspecified costs.")
with assumptions:
    st.write(a["note"])
    st.markdown("**Formula:** (entered equipment budget + recurring allowance + one-time engineering / fleet quantity) × (1 + annual change) ^ years.")
    st.json(a)
with sources:
    for filename in ["commercial_prices.csv","acquisition_awards.csv"]:
        st.subheader(filename.replace("_"," ").replace(".csv","").title())
        df = pd.read_csv(ROOT / "data" / filename)
        st.dataframe(df,hide_index=True,use_container_width=True)
        st.download_button("Download "+filename,df.to_csv(index=False),filename,"text/csv")
    st.caption("Historical source observations require re-verification before publication as current prices. Market coverage is incomplete; no automatic currency conversion or compliance classification.")
