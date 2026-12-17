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
/* la top nav : transparente, juste une ligne de séparation en dessous */
nav[data-testid="stTopNav"], div[data-testid="stTopNav"] {
    width: 100% !important;
    background: transparent !important;
    border-bottom: 2px solid #C9D1D9 !important;
    padding: 0.5rem 1rem 0 1rem !important;
    margin: 0 !important;
}
/* parents : transparents aussi, mais gardent le séparateur */
header:has([data-testid="stTopNav"]),
div:has(> [data-testid="stTopNav"]) {
    width: 100% !important;
    max-width: 100% !important;
    background: transparent !important;
    border-bottom: 2px solid #C9D1D9 !important;
    box-shadow: none !important;
}
/* conteneur flex interne (rc-overflow) : wrap autorisé */
[data-testid="stTopNav"] > div {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: wrap !important;
    gap: 4px;
    align-items: flex-end;
}
[data-testid="stTopNavLinkContainer"] {
    display: flex !important;
}
/* onglet : emoji + texte sur la même ligne */
a[data-testid="stTopNavLink"] {
    display: inline-flex !important;
    flex-direction: row !important;
    align-items: center !important;
    gap: 6px;
    padding: 8px 20px !important;
    border: 1px solid #C9D1D9 !important;
    border-bottom: none !important;
    border-radius: 10px 10px 0 0 !important;
    background: #F3F4F6 !important;
    color: #333 !important;
    text-decoration: none !important;
    font-weight: 500 !important;
    white-space: nowrap;
}
/* l'icône (emoji/span/svg) ne passe pas à la ligne */
a[data-testid="stTopNavLink"] span,
a[data-testid="stTopNavLink"] svg {
    display: inline !important;
}
/* onglet actif : blanc, posé sur la ligne de séparation */
a[data-testid="stTopNavLink"][aria-current="page"] {
    background: #FFFFFF !important;
    font-weight: 700 !important;
    border-bottom: 2px solid #FFFFFF !important;
    margin-bottom: -2px !important;
    color: #1F4E79 !important;
}

a[data-testid="stTopNavLink"] {
    display: inline-flex !important;
    flex-direction: row !important;
    align-items: center !important;
    gap: 2 px;
    padding: 6px 14px !important;      /* padding réduit aussi */
    font-size: 0.85 rem !important;    /* ← taille du texte (et de l'emoji) */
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

