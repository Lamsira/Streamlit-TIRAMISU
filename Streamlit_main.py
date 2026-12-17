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


st.set_page_config(
    page_title="TIRAMISU",
    page_icon="🗂️",
    layout="wide",
)

st.markdown("""
<style>
/* nav (les deux sélecteurs possibles selon la version de Streamlit) */
nav[data-testid="stNav"], nav[aria-label="principal"] {
    width: 100% !important;
    background: #F1F3F5 !important;
    border-bottom: 2px solid #C9D1D9 !important;
    padding: 0.5rem 1rem 0 1rem !important;
    margin: 0 !important;
}
/* conteneurs parents éventuels */
div:has(nav[data-testid="stNav"]), div:has(nav[aria-label="principal"]) {
    width: 100% !important;
    max-width: 100% !important;
    background: #F1F3F5 !important;
    border-bottom: 2px solid #C9D1D9 !important;
    box-shadow: none !important;
    padding: 0 !important;
    margin: 0 !important;
}
/* liste des onglets : horizontale avec wrap */
nav[data-testid="stNav"] ul, nav[aria-label="principal"] ul {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: wrap !important;
    gap: 4px;
    border-bottom: none !important;
    list-style: none;
    margin: 0;
    padding: 0;
}
nav[data-testid="stNav"] li, nav[aria-label="principal"] li { display: flex; }
/* onglet inactif */
nav[data-testid="stNav"] a, nav[aria-label="principal"] a {
    display: block;
    padding: 8px 20px !important;
    border: 1px solid #C9D1D9 !important;
    border-bottom: none !important;
    border-radius: 10px 10px 0 0 !important;
    background: #E4E7EB !important;
    color: #333 !important;
    text-decoration: none !important;
    font-weight: 500;
    white-space: nowrap;
}
/* onglet actif */
nav[data-testid="stNav"] a[aria-current="page"],
nav[aria-label="principal"] a[aria-current="page"] {
    background: #FFFFFF !important;
    font-weight: 700 !important;
    border-bottom: 2px solid #FFFFFF !important;
    margin-bottom: -2px !important;
    color: #1F4E79 !important;
}
</style>
""", unsafe_allow_html=True)

pg = st.navigation(
    [
        st.Page(pmu.page_mechanism_upload, title="Mechanism upload", icon="📤", default=True),
        st.Page(pt.page_translation, title="Mechanism translation", icon="🔀"),
        st.Page(pe.page_extraction, title="Sub-mechanism extraction", icon="🧩"),
        st.Page(pm.page_merging, title="Mechanism merging", icon="🤝"),
        st.Page(prr.page_reverse_rate, title="Reverse reactions", icon="🔁"),
        st.Page(pccl.page_collision_limit, title="Diagnostics", icon="🧪"),
        st.Page(pgt.page_generate_transport, title="Generate transport properties", icon="🚚"),
        st.Page(pmm.page_modify_mechanism, title="Modify mechanism", icon="✏️"),
        st.Page(pu.page_utility, title="Utility tools", icon="🛠️"),
        st.Page(phtc.page_how_to_cite, title="How to cite", icon="📖"),
    ],
    position="top",
)
st.divider()
pg.run()

