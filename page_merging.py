# -*- coding: utf-8 -*-
"""
Created on Mon Dec 7 2026

@author: fages1
"""
import streamlit as st
import read_model_new_streamlit as rmn
import make_translation_streamlit as mt
import add_and_write_mechanism_streamlit as awm
from tiramisu_common import *

def page_merging():
    st.title("🤝 Mechanism merging")
    models = st.session_state.get("models", {})
    extractions = st.session_state.get("extractions", {})
    if not models:
        st.info("No mechanism compiled yet. Go to Mechanism upload and press ⚙️ Process files.")
        return

    merge_mode = st.selectbox(
        "Merge mode",
        ["Full merge between two mechanisms", "Merge with an extracted sub-mechanism"],
        key="merge_mode",
    )

    if merge_mode == "Full merge between two mechanisms":
        col1, col2, col3 = st.columns((2,2,1))
        with col1:
            m1 = st.selectbox("Core mechanism", list(models.keys()), key="merge_m1")
        with col2:
            m2 = st.selectbox("Added mechanism", list(models.keys()), key="merge_m2")
        with col3 :
            merge_opt = st.selectbox("Merge option", ["kt", "k", "t", "n"], key="merge_opt", help=(
        "Data kept in the merged mechanism:\n"
        "- kt: kinetics and thermodynamics from the core mechanism\n"
        "- k: kinetics from the core mechanism, thermodynamics from the added mechanism\n"
        "- t: kinetics from the added mechanism, thermodynamics from the core mechanism\n"
        "- n: kinetics and thermodynamics from the added mechanism"
    ),)
        max_len_name=max(list(set([len(x.from_model) if x.from_model != '' else len(x.model) for x in models[m1].rea]+
                          [len(x.from_model) if x.from_model != '' else len(x.model) for x in models[m2].rea])))
        st.write(max_len_name)
    else:
        if not extractions:
            st.warning("No extraction stored yet. Run an extraction first (Extraction page).")
            return
        col1, col2, col3= st.columns((2,2,1))
        with col1:
            m1 = st.selectbox("Core mechanism", list(models.keys()), key="merge_m2b")
        with col2:
            ext_name = st.selectbox("Extracted added sub-mechanism", list(extractions.keys()), key="merge_ext")
        with col3 :
            merge_opt = st.selectbox("Merge option", ["kt", "k", "t", "n"], key="merge_opt", help=(
        "Data kept in the merged mechanism:\n"
        "- kt: kinetics and thermodynamics from the core mechanism\n"
        "- k: kinetics from the core mechanism, thermodynamics from the added mechanism\n"
        "- t: kinetics from the added mechanism, thermodynamics from the core mechanism\n"
        "- n: kinetics and thermodynamics from the added mechanism"
    ),)
        max_len_name=max(list(set([len(x.from_model) if x.from_model != '' else len(x.model) for x in models[m1].rea]+
                          [len(x.from_model) if x.from_model != '' else len(x.model) for x in extractions[ext_name][0]])))
        st.write(max_len_name)

