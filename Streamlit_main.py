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
/* ===== la top nav : fond blanc opaque, avec ligne de séparation en dessous ===== */
nav[data-testid="stTopNav"], div[data-testid="stTopNav"] {
    width: 100% !important;
    background: #FFFFFF !important;
    border-bottom: 2px solid #C9D1D9 !important;
    padding: 0.2rem 1rem 0 1rem !important;
    margin: 0 !important;
}
/* parents de la nav : fond blanc opaque, gardent le séparateur */
header:has([data-testid="stTopNav"]),
div:has(> [data-testid="stTopNav"]) {
    width: 100% !important;
    max-width: 100% !important;
    background: #FFFFFF !important;
    border-bottom: 2px solid #C9D1D9 !important;
    box-shadow: none !important;
}
/* header compact : remonte la bannière sous la nav */
header[data-testid="stHeader"] {
    height: auto !important;
    min-height: 0 !important;
    padding-top: 0 !important;
    padding-bottom: 0 !important;
    background: #FFFFFF !important;
}
/* contenu de page : moins d'espace au-dessus de la bannière */
.block-container {
    padding-top: 0.5rem !important;
}
/* ===== la nav racine : conteneur flex qui wrappe ===== */
[data-testid="stTopNav"] {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: wrap !important;
    gap: 4px;
    align-items: flex-end;
}
/* onglets "cachés" par rc-overflow : on annule ses styles inline */
[data-testid="stTopNav"] .rc-overflow-item[aria-hidden="true"] {
    opacity: 1 !important;
    height: auto !important;
    overflow-y: visible !important;
    position: static !important;
    pointer-events: auto !important;
}
/* ===== cache le « N more » : plusieurs sélecteurs pour être sûr ===== */
[data-testid="stTopNav"] .rc-overflow-item-suffix,
[data-testid="stTopNav"] .rc-overflow-suffix,
[data-testid="stTopNav"] > *:not(.rc-overflow-item),
[data-testid="stTopNav"] [data-testid="stTopNavSection"] {
    display: none !important;
}
/* ===== conteneur de chaque onglet ===== */
[data-testid="stTopNavLinkContainer"] {
    display: flex !important;
}
/* ===== onglet inactif : fond blanc opaque, emoji + texte même ligne, taille réduite ===== */
a[data-testid="stTopNavLink"] {
    display: inline-flex !important;
    flex-direction: row !important;
    align-items: center !important;
    gap: 4px;
    padding: 6px 14px !important;
    border: 1px solid #C9D1D9 !important;
    border-bottom: none !important;
    border-radius: 10px 10px 0 0 !important;
    background: #FFFFFF !important;
    color: #333 !important;
    text-decoration: none !important;
    font-weight: 500 !important;
    white-space: nowrap;
    font-size: 0.85rem !important;
}
/* le texte est dans des enfants du lien : on réduit aussi leur taille */
a[data-testid="stTopNavLink"] * {
    font-size: 0.85rem !important;
}
/* si l'icône est un svg, elle ne suit pas font-size : on la cale sur 1em */
a[data-testid="stTopNavLink"] svg {
    width: 1em !important;
    height: 1em !important;
    display: inline !important;
}
/* ===== onglet actif : fond bleu clair opaque, texte bleu gras ===== */
a[data-testid="stTopNavLink"][aria-current="page"] {
    background: #E8F0FE !important;
    font-weight: 700 !important;
    border-bottom: 2px solid #2E75B6 !important;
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

