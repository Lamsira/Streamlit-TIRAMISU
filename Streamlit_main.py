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
import tiramisu_common
#test
RESET_LABEL = "↺ reset to default"
COLOR_PALETTE = list(plt.cm.tab20.colors) + list(plt.cm.Set3.colors)
STATUS_OPTIONS = ["Maximum", "Very high", "High", "Low", "Very low", "Remove species", "User preset"]
DONE_STATUSES = ("Maximum", "Very high", "High", "Remove species", "User preset")

st.set_page_config(
    page_title="TIRAMISU",
    page_icon="🗂️",
    layout="wide",
)

pg = st.navigation(
    {
        "Principal": [
            st.Page(pmu.page_mechanism_upload, title="Mechanism upload", icon="🏠", default=True),
            st.Page(pt.page_translation, title="Mechanism translation", icon="🔀"),
            st.Page(pe.page_extraction, title="Mechanism extraction", icon="🧩"),
        ],
    }
)

pg.run()
