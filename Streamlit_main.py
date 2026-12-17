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



tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10 = st.tabs([
    "📤 Mechanism upload",
    "🔀 Translation",
    "🧩 Extraction",
    "🤝 Merging",
    "🔁 Reverse reactions",
    "🧪 Diagnostics",
    "🚚 Transport",
    "✏️ Modify mechanism",
    "🛠️ Utility",
    "📖 How to cite",
])



pg = st.navigation(
    {
        "Principal": [
            st.Page(pmu.page_mechanism_upload, title="Mechanism upload", icon="📤", default=True),
            st.Page(pt.page_translation, title="Mechanism translation", icon="🔀"),
            st.Page(pe.page_extraction, title="Sub-mechanism extraction", icon="🧩"),
            st.Page(pm.page_merging, title="Mechanism merging", icon="🤝"),
            st.Page(prr.page_reverse_rate, title="Reverse reactions", icon="🔁"),
            st.Page(pccl.page_collision_limit, title="Diagnostics", icon="🧪"),
            st.Page(pgt.page_generate_transport, title="Generate transport properties", icon="🚚"),
            st.Page(pmm.page_modify_mechanism, title="Modify mechanism", icon="✏️"),
            st.Page(pu.page_utility, title="Utility tools", icon="🛠️"),
            st.Page(phtc.page_how_to_cite, title="How to cite", icon="📖"),],
    }
)

pg.run()
