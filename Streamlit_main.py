# -*- coding: utf-8 -*-
"""
Created on Wed Nov 25 16:16:23 2026

@author: fages1
"""
import streamlit as st
import read_model_new_streamlit as rmn
import make_translation_streamlit as mt
import add_and_write_mechanism_streamlit as awm
import matplotlib.pyplot as plt
import altair as alt
import chardet
import numpy as np
import pandas as pd
import page_mechanism_upload as pmu
import page_translation as pt
import page_extraction as pe
import page_merging as pm
from tiramisu_common import *
import page_reverse_reaction as prr
import page_check_collision_limit as pccl
import page_generate_transport as pgt
import page_utility as pu
import page_modify_mechanism as pmm
import page_how_to_cite as phtc
import base64

# Enregistrement dans la navigation (app.py) :
# st.Page(page_how_to_cite, title="How to cite", icon="📖"),
st.set_page_config(
    page_title="TIRAMISU",
    page_icon="🗂️",
    layout="wide",
)

st.markdown("""
<style>
div[data-testid="stAlert"] {
    background-color: #E8F0FE !important;
    border-left: 6px solid #2E75B6 !important;
    border-radius: 8px;
    color: #202124 !important;   /* texte en noir */
}
div[data-testid="stAlert"] p { color: #202124 !important; }
</style>
""", unsafe_allow_html=True)

# --- Bannière ---
st.image("png/B2.png", width="stretch")

# --- Titre centré en bleu avec le logo à côté ---
b64 = base64.b64encode(open("png/tiramisu_transparent.png", "rb").read()).decode()
st.markdown(
    f'<h1 style="text-align:center; color:#1F4E79;">'
    f'<img src="data:image/png;base64,{b64}" style="height:1.1em; vertical-align:middle;"> '
    f'TIRAMISU</h1>',
    unsafe_allow_html=True,
)
st.markdown(
    '<p style="text-align:center; color:#202124; font-size:1.05em; margin-top:-0.8em;">'
    '<i>Thermodynamic Interpretation of Reactions and Automated Merging for Inter-Scheme Union</i></p>',
    unsafe_allow_html=True,
)
png64 = base64.b64encode(open("png/LOGOS_place.png", "rb").read()).decode()
# --- Blocs bleus : auteurs + contact ---
c_auth,c_null, c_contact = st.columns([2,0.15,2])
with c_contact:
    st.markdown(f"""
        <div style="background-color:#E8F0FE; border-left:6px solid #2E75B6; border-radius:8px; padding:1rem 1.2rem; color:#202124;">
        ✍️ <b>Authors:</b> Timothée Fages, Roméo Veillet, René Fournet, Baptiste Sirjean, Pierre-Alexandre Glaude<br>
        🔬 <b>Institution:</b> Université de Lorraine, CNRS, LRGP, F-54000 Nancy, France<br>
        📧 <b>Inquiries &amp; Feedback:</b>
        <a href="mailto:timotheefages@gmail.com">timotheefages@gmail.com</a>,
        <a href="mailto:roda.bounaceur@univ-lorraine.fr">roda.bounaceur@univ-lorraine.fr</a> 
        <br><br>
        <img src="data:image/png;base64,{png64}" style="width:100%; height:auto; display:block; margin-top:0.5rem;">
        <br>
        </div>
        """, unsafe_allow_html=True)
with c_auth:
    st.markdown(
        """
        Welcome to **TIRAMISU**, an application for handling
        combustion kinetic mechanisms (only support CHEMKIN or Cantera format).

        It allows you to:
        - translate and merge mechanisms, or extract sub-mechanisms;
        - reverse reactions;
        - read NASA polynomials;
        - generate transport properties;
        - add or remove species and reactions.

        *Ref: T. Fages, R. Veillet, R. Fournet, B. Sirjean, P.-A. Glaude,
        « An automatic merging method for large kinetic mechanisms »,
        Chem. Eng. Sci. 302 (2025) 120870.  
        [DOI : 10.1016/j.ces.2024.120870](https://doi.org/10.1016/j.ces.2024.120870)*
        """
    )
st.divider()

st.markdown("""
<style>
div[data-testid="stAlert"] {
    background-color: revert !important;
    border-left: revert !important;
    border-radius: revert !important;
    color: revert !important;
}
div[data-testid="stAlert"] p { color: revert !important; }
</style>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10 = st.tabs([
    "🏠 Mechanism upload",
    "🔀 Translation",
    "🧩 Extraction",
    "🤝 Merging",
    "🔁 Reverse reactions",
    "🧪 Diagnostics",
    "🧊 Transport",
    "✏️ Modify mechanism",
    "🛠️ Utility",
    "📖 How to cite",
])

with tab1:
    pmu.page_mechanism_upload()

with tab2:
    pt.page_translation()

with tab3:
    pe.page_extraction()

with tab4:
    pm.page_merging()

with tab5:
    prr.page_reverse_rate()

with tab6:
    pccl.page_collision_limit()

with tab7:
    pgt.page_generate_transport()

with tab8:
    pmm.page_modify_mechanism()

with tab9:
    pu.page_utility()

with tab10:
    phtc.page_how_to_cite()


#pg = st.navigation(
#    {
#        "Principal": [
#            st.Page(pmu.page_mechanism_upload, title="Mechanism upload", icon="🏠", default=True),
#            st.Page(pt.page_translation, title="Mechanism translation", icon="🔀"),
#            st.Page(pe.page_extraction, title="Sub-mechanism extraction", icon="🧩"),
#            st.Page(pm.page_merging, title="Mechanism merging", icon="🤝"),
#            st.Page(prr.page_reverse_rate, title="Reverse reactions", icon="🔁"),
#            st.Page(pccl.page_collision_limit, title="Bimolecular reaction diagnostics", icon="🧪"),
#            st.Page(pgt.page_generate_transport, title="Generate transport properties", icon="🧊"),
#            st.Page(pmm.page_modify_mechanism, title="Modify mechanism", icon="✏️"),
#            st.Page(pu.page_utility, title="Utility tools", icon="🛠️"),
#            st.Page(phtc.page_how_to_cite, title="How to cite", icon="📖"),],
#    }
#)

#pg.run()
