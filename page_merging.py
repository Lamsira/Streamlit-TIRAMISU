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
import os, tempfile, chardet
import io, zipfile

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

    if merge_mode == "Full merge between two mechanisms":
        rea_sources = models[m1].rea + models[m2].rea
    else:
        rea_sources = models[m1].rea + extractions[ext_name][0]  # [0] = new_reactions de l'extraction
    
    if rea_sources:
        max_len_name = max(
            len(x.from_model) if x.from_model != '' else len(x.model)
            for x in rea_sources
        )
    if st.button("🤝 Merge", key="merge_run"):
        try:
            merge_dir = os.path.join(tempfile.gettempdir(), "tiramisu_merges")
            os.makedirs(merge_dir, exist_ok=True)
            outp = os.path.join(merge_dir, f"merged_{m1}")
            if merge_mode == "Full merge between two mechanisms":
                awm.merging(
                    outp, m1, m2, max_len_name,
                    models[m1], models[m2], merge_opt,
                )
            else:
                new_reactions, new_species = extractions[ext_name]
                awm.merging(
                    outp, m2, ext_name, max_len_name,
                    models[m2], models[m2], merge_opt,
                    flag_extraction=True, to_add=(new_reactions, new_species),
                )
            enc = "utf-8"
            with open(outp + ".mech", "rb") as f:
                enc = chardet.detect(f.read())["encoding"] or "utf-8"
            path_trans = outp + ".trans" if os.path.exists(outp + ".trans") else ""
            new_model = rmn.Model(outp + ".mech", outp + ".therm", path_trans, encoding=enc)
            st.session_state["models"][f"merged_{m2}"] = new_model
            st.session_state["merge_outp"] = outp
            st.success(f"Mechanism **merged_{m2}** created: {len(new_model.spe)} species, {len(new_model.rea)} reactions.")
            st.rerun()
        except Exception as e:
            st.error(f"Merge failed: {e}")
            
    merge_label = "Full_merge" if merge_mode == "Full merge between two mechanisms" else "partial_merge"
    core = m1 
    added = m2 if merge_mode == "Full merge between two mechanisms" else ext_name
    
    if "merge_outp" in st.session_state:
        outp = st.session_state["merge_outp"]
        merge_label = "Full_merge" if st.session_state.get("merge_mode") == "Full merge between two mechanisms" else "partial_merge"
        core = st.session_state.get("merge_m1") or st.session_state.get("merge_m2b")
        added = st.session_state.get("merge_m2") or st.session_state.get("merge_ext")
        opt = st.session_state.get("merge_opt", "kt")
        base = f"{merge_label}_{core}+{added}_{opt}"
    
        files = [(ext, outp + ext) for ext in (".mech", ".therm", ".trans") if os.path.exists(outp + ext)]
    
        # one button per file + one "download all" button, on the same line
        cols = st.columns(len(files) + 1)
        for col, (ext, path) in zip(cols, files):
            with col:
                with open(path, "rb") as f:
                    st.download_button(f"📥 {base}{ext}", f.read(), file_name=f"{base}{ext}")
        with cols[-1]:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for ext, path in files:
                    z.write(path, arcname=f"{base}{ext}")
            st.download_button("📦 All (.zip)", buf.getvalue(), file_name=f"{base}.zip", mime="application/zip")
