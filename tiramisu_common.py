# -*- coding: utf-8 -*-
"""
Created on Mon Dec 7 2026

@author: fages1
"""

import matplotlib.pyplot as plt
import streamlit as st
import base64

RESET_LABEL = "↺ reset to default"
COLOR_PALETTE = list(plt.cm.tab20.colors) + list(plt.cm.Set3.colors)
STATUS_OPTIONS = ["Maximum", "Very high", "High", "Low", "Very low", "Remove species", "User preset"]
DONE_STATUSES = ("Maximum", "Very high", "High", "Remove species", "User preset")

def render_header():
    st.markdown("""
    <style>
    div[data-testid="stAlert"] {
        background-color: #E8F0FE !important;
        border-left: 6px solid #2E75B6 !important;
        border-radius: 8px;
        color: #202124 !important;
    }
    div[data-testid="stAlert"] p { color: #202124 !important; }
    </style>
    """, unsafe_allow_html=True)

    st.image("png/B2.png", width="stretch")
    b64 = base64.b64encode(open("png/tiramisu_transparent.png", "rb").read()).decode()
    st.markdown(
        f'<h1 style="text-align:center; color:#1F4E79;">'
        f'<img src="data:image/png;base64,{b64}" style="height:1.1em; vertical-align:middle;"> '
        f'TIRAMISU</h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="text-align:center; color:#5F6368; font-size:1.05em; margin-top:-0.8em;">'
        'Thermodynamic Interpretation of Reactions and Automated Merging for Inter-Scheme Union</p>',
        unsafe_allow_html=True,
    )
    png64 = base64.b64encode(open("png/LOGOS_place.png", "rb").read()).decode()
    c_auth, c_null, c_contact = st.columns([2, 0.15, 2])
    with c_contact:
        st.markdown(f"""
            <div style="background-color:#E8F0FE; border-left:6px solid #2E75B6; border-radius:8px; padding:1rem 1.2rem; color:#202124;">
            ✍️ <b>Authors:</b> ... (ton bloc actuel) ...
            </div>
            """, unsafe_allow_html=True)
    with c_auth:
        st.markdown("""... ton texte de bienvenue ...""")
    st.divider()
    # remet les alertes Streamlit par défaut pour le reste de la page
    st.markdown("""
    <style>
    div[data-testid="stAlert"] { background-color: revert !important; ... }
    </style>
    """, unsafe_allow_html=True)
