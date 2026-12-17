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
    # style bleu temporaire pour les alertes de l'en-tête
    st.markdown(
    "<style>[data-testid='stMarkdown'] p {text-align: justify;}</style>",
    unsafe_allow_html=True
    )
    st.markdown(
        """
        <style>
        div[data-testid="stAlert"] {
            background-color: #E8F0FE !important;
            border-left: 6px solid #2E75B6 !important;
            border-radius: 8px;
            color: #202124 !important;   /* texte en noir */
        }
        div[data-testid="stAlert"] p { color: #202124 !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )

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
        '<p style="text-align:center; color:#5F6368; font-size:1.05em; margin-top:-0.8em;">'
        'Thermodynamic Interpretation of Reactions and Automated Merging for Inter-Scheme Union</p>',
        unsafe_allow_html=True,
    )

    png64 = base64.b64encode(open("png/LOGOS_place.png", "rb").read()).decode()

    # --- Blocs : accueil + auteurs/contact ---
    c_auth, c_null, c_contact = st.columns([2, 0.15, 2])
    with c_contact:
        st.markdown(
            f"""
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
            """,
            unsafe_allow_html=True,
        )
    with c_auth:
        st.markdown(
            """
            Welcome to **TIRAMISU**, an application for handling
            chemical kinetic mechanisms (only support CHEMKIN or Cantera format).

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

    # --- Remet les alertes Streamlit par défaut pour le reste de la page ---
    st.markdown(
        """
        <style>
        div[data-testid="stAlert"] {
            background-color: revert !important;
            border-left: revert !important;
            border-radius: revert !important;
            color: revert !important;
        }
        div[data-testid="stAlert"] p { color: revert !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )
