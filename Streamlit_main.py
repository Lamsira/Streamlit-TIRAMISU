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
import page_mechanism_upload
import page_translation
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



def page_extraction():
    st.title("🧩 Mechanism extraction and merging")
    st.markdown(
        """
        **Extract species from one mechanism into another.**

        Pick a source mechanism, build the list of species to extract
        (dropdown and ➕, manual entry, remove with ➖), optionally list species
        to exclude, choose the target mechanism (model2) and the maximum
        recursion depth, then press Extract.
        """
    )
    st.divider()

    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    with st.container(border=True):
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            mech1 = st.selectbox("Mechanism to extract from (model1)", list(models.keys()), key="ext_from")
        with col_m2:
            mech2 = st.selectbox("Target mechanism (model2)", list(models.keys()), key="ext_to")
        raw_depth = st.text_input(
            "Maximum extraction depth (1e10 = everything, useful values are often around 5)",
            value="1e10",
            key="ext_depth",
        )
        try:
            depth = float(raw_depth)
        except ValueError:
            st.warning("Invalid depth, falling back to 1e10.")
            depth = 1e10

    model1 = models[mech1]
    all_species = model1.spe

    # --- species selection list ---
    if "ext_species" not in st.session_state:
        st.session_state["ext_species"] = []
    if "ext_exclude" not in st.session_state:
        st.session_state["ext_exclude"] = []

    st.markdown("**Species to extract**")
    col_pick, col_add = st.columns([4, 1])
    with col_pick:
        pick = st.selectbox("Species", [" "] + all_species, key="ext_pick")
    with col_add:
        st.markdown(" ")
        if st.button("➕ Add", key="ext_add"):
            if pick != " " and pick not in st.session_state["ext_species"]:
                st.session_state["ext_species"].append(pick)
            st.rerun()

    # manual entry: "CH4","C2H6",...
    col_man, col_manbtn = st.columns([4, 1])
    with col_man:
        manual = st.text_input('Manual list, e.g. "CH4","C2H6"', key="ext_manual")
    with col_manbtn:
        st.markdown(" ")
        if st.button("➕ Add list", key="ext_add_manual"):
            import re as _re
            for name in _re.findall(r'"([^"]+)"', manual):
                if name not in st.session_state["ext_species"]:
                    st.session_state["ext_species"].append(name)
            st.rerun()

    # visible selected list with remove buttons
    if st.session_state["ext_species"]:
        for i, sp in enumerate(list(st.session_state["ext_species"])):
            c1, c2 = st.columns([4, 1])
            with c1:
                st.write(sp)
            with c2:
                if st.button("➖", key=f"ext_del_{i}"):
                    st.session_state["ext_species"].pop(i)
                    st.rerun()
    else:
        st.caption("No species selected yet.")

    # --- species to exclude (UI only for now) ---
    st.markdown("**Species to exclude**")

    st.session_state["ext_exclude"] = st.multiselect(
        "Exclude",
        all_species,
        default=[s for s in st.session_state["ext_exclude"] if s in all_species],
        key="ext_exclude_ms",label_visibility="collapsed",
    )
    st.markdown("**Extraction name**")
    ext_name = st.text_input(
    "Extraction name", value=f"extraction_{mech1}", key="ext_name",label_visibility="collapsed",
    )
    # --- extract button ---
    if st.button("🧩 Extract", key="ext_run"):
        if not st.session_state["ext_species"]:
            st.warning("Select at least one species to extract.")
        elif mech1 == mech2:
            st.info("model1 and model2 are the same mechanism.")
        else:
            try:
                new_reactions, new_species = awm.recursive_addition(
                    list(st.session_state["ext_species"]),
                    models[mech1],
                    models[mech2],
                    set(st.session_state["ext_exclude"]),
                    depth,st.session_state["ext_exclude"],
                )
                if "extractions" not in st.session_state:
                    st.session_state["extractions"] = {}
                st.session_state["extractions"][ext_name] = (new_reactions, new_species)
                st.session_state["ext_result"] = (new_reactions, new_species)
                st.success(
                    f"Extraction **{ext_name}** done: {len(new_species)} species, "
                    f"{len(new_reactions)} reactions (target: **{mech2}**)."
                )
                
            except Exception as e:
                st.error(f"Extraction failed: {e}")

    if st.session_state.get("ext_result"):
        new_reactions, new_species = st.session_state["ext_result"]
        with st.expander(f"🧪 Result: {len(new_species)} species, {len(new_reactions)} reactions"):
            st.write(f"Species: {[x for x, y in new_species] if new_species and isinstance(new_species[0], list) else new_species}")
            for r in new_reactions:
                st.code(r.print_reaction(pr=False, return_str=True), language="text")

    extractions = st.session_state.get("extractions", {})
    if extractions:
        st.markdown("**Stored extractions**")
        for name, (reactions, species) in list(extractions.items()):
            c1, c2 = st.columns([5, 1])
            with c1:
                st.write(f"- `{name}`: {len(species)} species, {len(reactions)} reactions")
            with c2:
                if st.button("➖", key=f"ext_del_saved_{name}"):
                    del st.session_state["extractions"][name]
                    st.rerun()
    # ============================================================
    # MERGING (later)
    # ============================================================
    st.divider()
    st.caption("Merging of two full mechanisms: coming later.")

# ============================================================
# NAVIGATION ENTRE LES 6 FENÊTRES
# ============================================================
pg = st.navigation(
    {
        "Principal": [
            st.Page(page_mechanism_upload, title="Mechanism upload", icon="🏠", default=True),
            st.Page(page_translation, title="Translation", icon="🔀"),
            st.Page(page_extraction, title="Extraction & merging", icon="🧩"),
        
        ],
        "Explorer": [
            st.Page(page_analyse, title="Analyse", icon="🔍"),
            st.Page(page_visualisation, title="Visualisation", icon="📈"),
        ],
        "Configuration": [
            st.Page(page_parametres, title="Paramètres", icon="⚙️"),
            st.Page(page_apropos, title="À propos", icon="ℹ️"),
        ],
    }
)

pg.run()
