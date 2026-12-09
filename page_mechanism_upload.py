# -*- coding: utf-8 -*-
"""
Created on Mon Dec 7 2026

@author: fages1
"""

import streamlit as st
import read_model_new_streamlit as rmn
import make_translation_streamlit as mt
import add_and_write_mechanism_streamlit as awm
import chardet
from tiramisu_common import *
import os
import tempfile
import glob
import cantera as ct
from cantera import ck2yaml
from cantera import yaml2ck

def page_mechanism_upload():
    st.title("🍮 TIRAMISU")
    st.markdown(
        """
        Welcome to **TIRAMISU**, an application for handling
        combustion kinetic mechanisms (only support CHEMKIN format).

        It allows you to:
        - translate and merge mechanisms, or extract sub-mechanisms;
        - reverse reactions;
        - read NASA polynomials;
        - generate trasport properties.

        *Automatic translation and merging method: T. Fages, R. Veillet, R. Fournet, B. Sirjean, P.-A. Glaude,
        « An automatic merging method for large kinetic mechanisms »,
        DOI : 10.1016/j.ces.2024.120870*
        """
    )
    st.divider()

    upload_dir = os.path.join(tempfile.gettempdir(), "tiramisu_uploads")
    os.makedirs(upload_dir, exist_ok=True)

    # Number of mechanism containers (starts at 0: nothing shown until "+" is pressed)
    if "n_mechanisms" not in st.session_state:
        st.session_state["n_mechanisms"] = 0
    if "cantera_inputs" not in st.session_state:
        st.session_state["cantera_inputs"] = {}

    col_plus, col_reset = st.columns(2)
    with col_plus:
        if st.button("➕ Add a mechanism"):
            st.session_state["n_mechanisms"] += 1
    with col_reset:
        if st.button("🔄 Reset"):
            st.session_state["n_mechanisms"] = 0
            st.session_state["mechanism_paths"] = {}
            st.session_state["cantera_inputs"] = {}
            for key in list(st.session_state.keys()):
                if key.startswith("upload_") or key.startswith("ct_"):
                    del st.session_state[key]

    if st.session_state["n_mechanisms"] == 0:
        st.caption("No mechanism yet. Press ➕ to add one.")

    chemins = {}  # {"mech1": [mech_1, therm_1, trans_1], ...}, '' if a file is missing
    for i in range(1, st.session_state["n_mechanisms"] + 1):
        with st.container(border=True):
            c_title, c_name, c_ct = st.columns([2, 3, 1])
            with c_title:
                st.markdown(f"**Mechanism {i}**")
            with c_name:
                mech_name = st.text_input("Mechanism name", value=f"mech{i}", key=f"name_{i}", label_visibility="collapsed")
            with c_ct:
                is_ct = st.checkbox("🧪 Cantera", key=f"ct_{i}")

            paths_i = []
            if is_ct:
                # Cantera file stored as-is; conversion to CHEMKIN happens only at Process time
                uploaded = st.file_uploader("Cantera file (YAML / CTI / XML)", type=["yaml", "cti", "xml"], key=f"upload_ct_{i}")
                if uploaded is not None:
                    chemin = os.path.join(upload_dir, uploaded.name)
                    with open(chemin, "wb") as f:
                        f.write(uploaded.getbuffer())
                    st.caption(f"File received, path: `{chemin}` (converted at Process)")
                    paths_i = [chemin, "", ""]
                    st.session_state["cantera_inputs"][mech_name] = chemin
                else:
                    paths_i = ["", "", ""]
                    st.caption("No file provided yet.")
            else:
                cols = st.columns(3)
                for col, (kind, label) in zip(cols, [
                    ("mech", "Gas-phase kinetics file"),
                    ("therm", "Thermodynamics data file"),
                    ("trans", "Gas transport data file"),
                ]):
                    with col:
                        name = f"{kind}_{i}"
                        uploaded = st.file_uploader(label, key=f"upload_{name}")
                        if uploaded is not None:
                            chemin = os.path.join(upload_dir, uploaded.name)
                            with open(chemin, "wb") as f:
                                f.write(uploaded.getbuffer())
                            st.caption(f"File received, path: `{chemin}`")
                        else:
                            chemin = ""
                            st.caption("No file provided yet.")
                        paths_i.append(chemin)
            chemins[mech_name] = paths_i

    # Paths stored in session state so the other pages can use them
    st.session_state["mechanism_paths"] = chemins

    # --- Button to process: build a rmn.Model for each mechanism ---
    if st.button("⚙️ Process files"):
        # {"mech1": model1, "mech2": model2, ...}, shared with the other pages via session_state
        if "models" not in st.session_state:
            st.session_state["models"] = {}
        for name, src in st.session_state.get("cantera_inputs", {}).items():
            if not os.path.exists(src):
                continue
            mech_path = os.path.join(upload_dir, f"{name}_ct.mech")
            try:
                yaml2ck.convert(src, mechanism_path=mech_path,overwrite=True)
            except ImportError:
                r = subprocess.run(["yaml2ck", "--input", src, "--output", mech_path],
                                   capture_output=True, text=True, overwrite=True)
                if r.returncode != 0:
                    st.error(f"yaml2ck failed for {name}:\n{r.stderr}")
                    continue
            if os.path.exists(mech_path):
                st.session_state["mechanism_paths"][name][0] = mech_path
                st.success(f"{name}: Cantera → CHEMKIN converted (`{mech_path}`)")
            else:
                st.error(f"Conversion produced no file for {name}")
        for mech_key, paths in chemins.items():
            path_mech, path_therm, path_trans = paths
            if not path_mech and not path_therm and not path_trans:
                continue
            try:
                enc = "utf-8"
                if path_mech:
                    with open(path_mech, "rb") as f:
                        test1 = chardet.detect(f.read())["encoding"]
                        enc = chardet.detect(f.read())["encoding"] or "utf-8"
                mechi = rmn.Model(path_mech, path_therm, path_trans, encoding=enc, base_mechanism=mech_key)
                st.session_state["models"][mech_key] = mechi
                st.success(f"{mech_key} — Model created : {len(mechi.spe)} species, {len(mechi.rea)} reactions (encoding: {enc})")
            except Exception as e:
                try:
                    enc = "utf-8"
                    if path_therm:
                        with open(path_therm, "rb") as f:
                            test2 = chardet.detect(f.read())["encoding"]
                            enc = chardet.detect(f.read())["encoding"] or "utf-8"
                    mechi = rmn.Model(path_mech, path_therm, path_trans, encoding=enc, base_mechanism=mech_key)
                    st.session_state["models"][mech_key] = mechi
                    st.success(f"{mech_key} — Model created : {len(mechi.spe)} species, {len(mechi.rea)} reactions (encoding: {enc})")
                except Exception as e:
                    try:
                        enc = "latin1"
                        if path_trans:
                            with open(path_trans, "rb") as f:
                                test3 = chardet.detect(f.read())["encoding"]
                                enc = chardet.detect(f.read())["encoding"] or "latin1"
                        mechi = rmn.Model(path_mech, path_therm, path_trans, encoding=enc, base_mechanism=mech_key)
                        st.session_state["models"][mech_key] = mechi
                        st.success(f"{mech_key} — Model created : {len(mechi.spe)} species, {len(mechi.rea)} reactions (encoding: {enc})")
                    except Exception as e:
                        st.error(f"**{mech_key}** enc={test1}-{test2}-{test3} — Model failed: {e}")
                        mechi = rmn.Model(path_mech, path_therm, path_trans, encoding=enc, base_mechanism=mech_key)

    st.divider()
    with st.container(border=True):
        st.markdown("**Overview**")
        models = st.session_state.get("models", {})
        extractions = st.session_state.get("extractions", {})
        options = [f"mechanism: {k}" for k in models] + [f"extraction: {k}" for k in extractions]
        if not options:
            st.caption("No mechanism or extraction yet.")
        else:
            sel = st.selectbox("Select a mechanism or an extraction", options, key="overview_sel")
            if sel.startswith("mechanism: "):
                name = sel[len("mechanism: "):]
                m = models[name]
                st.write(f"**{name}**: {len(m.spe)} species, {len(m.rea)} reactions")
            else:
                name = sel[len("extraction: "):]
                reactions, species, frommech = extractions[name]  # (new_reactions, new_species)
                st.write(f"**{name}**: {len(species)} species, {len(reactions)} reactions")

    st.divider()
    with st.container(border=True):
        st.markdown("**Manage mechanisms and extractions**")
        models = st.session_state.get("models", {})
        extractions = st.session_state.get("extractions", {})
        options = [f"mechanism: {k}" for k in models] + [f"extraction: {k}" for k in extractions]
        if not options:
            st.caption("Nothing to manage yet.")
        else:
            col_sel, col_del = st.columns([4, 1])
            with col_sel:
                sel = st.selectbox("Select a mechanism or an extraction", options, key="manage_sel")
            with col_del:
                st.markdown(" ")
                if st.button("🗑️ Delete", key="manage_del"):
                    if sel.startswith("mechanism: "):
                        del st.session_state["models"][sel[len("mechanism: "):]]
                    else:
                        del st.session_state["extractions"][sel[len("extraction: "):]]
                    st.success(f"Deleted {sel}.")
                    st.rerun()
            # show counts of the selected item
            if sel.startswith("mechanism: "):
                m = models[sel[len("mechanism: "):]]
                st.write(f"**{sel[len('mechanism: '):]}**: {len(m.spe)} species, {len(m.rea)} reactions")
            else:
                reactions, species = extractions[sel[len("extraction: "):]][:2]
                st.write(f"**{sel[len('extraction: '):]}**: {len(species)} species, {len(reactions)} reactions")

    st.divider()
    st.markdown("**Download mechanism**")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return  # ou st.stop() si le bloc n'est pas dans une fonction
    dl_name = st.selectbox("Mechanism to download", list(models.keys()), key="dl_mech")
    cb, bb = st.columns([1, 2])
    with cb:
        do_cantera = st.checkbox("🧪 Also compile with Cantera", key="dl_cantera")
    with bb:
        prepare = st.button("💾 Prepare mechanism file", key="dl_run")

    if prepare:
        true_model = models[dl_name]
        outp = tempfile.mkdtemp() + os.sep
        awm.writing_modified_mechanism(outp, dl_name, true_model, verbose=False)
        files = {}
        for f in glob.glob(outp + dl_name + ".*"):
            with open(f, "r", encoding="utf-8", errors="ignore") as fh:
                files[os.path.basename(f)] = fh.read()
        st.session_state["dl_files"] = files

        if do_cantera:
            try:
                yaml_file = outp + dl_name + ".yaml"
                ck2yaml.convert_mech(outp + dl_name + ".mech",
                                     thermo_file=outp + dl_name + ".therm",
                                     transport_file=outp + dl_name + ".trans" if os.path.exists(outp + dl_name + ".trans") else None,
                                     out_name=yaml_file, permissive=True)
                with open(yaml_file, "r", encoding="utf-8") as fh:
                    st.session_state["dl_files"][os.path.basename(yaml_file)] = fh.read()
                try:
                    gas = ct.Solution(yaml_file)
                    st.success(f"Cantera OK: {gas.n_species} species, {gas.n_reactions} reactions.")
                except Exception as e:
                    st.error(f"Cantera validation failed:\n{e}")
            except Exception as e:
                st.error(f"Conversion failed: {e}")

    for name, content in st.session_state.get("dl_files", {}).items():
        st.download_button(f"⬇️ {name}", content, file_name=name, key=f"dl_{name}")
