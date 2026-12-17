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
import subprocess
import base64

def detect_enc(path, default="utf-8"):
    if not path:
        return default
    with open(path, "rb") as f:
        return chardet.detect(f.read())["encoding"] or default

def page_mechanism_upload():
    st.markdown(
    "<style>[data-testid='stMarkdown'] p {text-align: justify;}</style>",
    unsafe_allow_html=True
    )
    #col_logo, col_title = st.columns([1, 6])
    #with col_logo:
    #    st.image("png/tiramisu_transparent.png", width=500)
    #with col_title:
    #    st.title("TIRAMISU")
    #st.title("🍮 TIRAMISU")
    b64 = base64.b64encode(open("png/tiramisu_transparent.png", "rb").read()).decode()
    st.markdown(
        f'<h1 style="display:flex;align-items:center;gap:0.3em;">'
        f'<img src="data:image/png;base64,{b64}" style="height:0.9em;width:auto;">'
        f'TIRAMISU</h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
    """
    Welcome to **TIRAMISU**, an application for handling
    combustion kinetic mechanisms (only support CHEMKIN or Cantera format).
    
    It allows you to:  
    - translate and merge mechanisms, or extract sub-mechanisms;  
    - reverse reactions;  
    - read NASA polynomials;  
    - generate transport properties;
    - add or remove species and reactions.
    
    *Ref: Automatic translation and merging method: T. Fages, R. Veillet, R. Fournet, B. Sirjean, P.-A. Glaude,
    « An automatic merging method for large kinetic mechanisms », Chem. Eng. Sci. 302 (2025) 120870.  
    [DOI : 10.1016/j.ces.2024.120870](https://doi.org/10.1016/j.ces.2024.120870)*
    """,
    unsafe_allow_html=True)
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
        if st.button("➕ Add a mechanism", key="mu_add"):
            st.session_state["n_mechanisms"] += 1
    with col_reset:
        if st.button("🔄 Reset", key="mu_reset"):
            st.session_state["n_mechanisms"] = 0
            st.session_state["mechanism_paths"] = {}
            st.session_state["cantera_inputs"] = {}
            for key in list(st.session_state.keys()):
                if key.startswith("upload_") or key.startswith("ct_"):
                    del st.session_state[key]

    if st.session_state["n_mechanisms"] == 0:
        st.caption("No mechanism yet. Press ➕ to add one.")

    chemins = {}  # {"mech1": [mech_1, therm_1, trans_1], ...}, '' if a file is missing
    st.session_state["cantera_inputs"] = {}
    for i in range(1, st.session_state["n_mechanisms"] + 1):
        with st.container(border=True):
            c_title, c_name1,c_name2, c_ct = st.columns([6, 1, 9, 3])
            with c_title:
                st.markdown(f"**Mechanism {i}**")
            with c_name1: 
                st.markdown(f"**Name:**")
            with c_name2:
                mech_name = st.text_input("Mechanism name", value=f"mech{i}", key=f"name_{i}", label_visibility="collapsed")
            with c_ct:
                is_ct = st.checkbox("🧪 Cantera", key=f"ct_{i}", help="Cantera mechanisms are first converted to CHEMKIN format with Cantera's yaml2ck, then read by TIRAMISU.")

            paths_i = []
            if is_ct:
                # Cantera file stored as-is; conversion to CHEMKIN happens only at Process time
                uploaded = st.file_uploader("Cantera file (YAML)", type=["yaml"], key=f"upload_ct_{i}")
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
                        if kind != "mech" :
                            help="Gas transport data file file is not mandatory." if kind == "trans" else "Thermodynamics data file is not mandatory if thermodynamics data are in the gas-phase kinetics file."
                            uploaded = st.file_uploader(label, key=f"upload_{name}", help=help)
                        else :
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
    if st.button("⚙️ Process files", key="mu_process"):
        # {"mech1": model1, "mech2": model2, ...}, shared with the other pages via session_state
        if "models" not in st.session_state:
            st.session_state["models"] = {}
        for name, src in st.session_state.get("cantera_inputs", {}).items():
            if not os.path.exists(src):
                continue
            mech_path = os.path.join(upload_dir, f"{name}_ct.mech")
            therm_path = os.path.join(upload_dir, f"{name}_ct.therm")
            trans_path = os.path.join(upload_dir, f"{name}_ct.trans")
            try:

                gas = ct.Solution(src)
                kwargs = dict(mechanism_path=mech_path, thermo_path=therm_path, overwrite=True)
                if gas.transport_model not in (None, "None", "none"):
                    kwargs["transport_path"] = trans_path
                mech_p, therm_p, trans_p = yaml2ck.convert(src, **kwargs)
            except ImportError:
                cmd = ["yaml2ck", "--input", src, "--output", mech_path, "--thermo", therm_path, "--overwrite"]
                r = subprocess.run(cmd, capture_output=True, text=True)
                if r.returncode != 0:
                    st.error(f"yaml2ck failed for {name}:\n{r.stderr}")
                    continue
                mech_p, therm_p, trans_p = mech_path, therm_path, None
            except Exception as e:
                st.error(f"Cantera → CHEMKIN failed for {name}: {e}")
                continue
            entry = st.session_state["mechanism_paths"].setdefault(name, ["", "", ""])
            entry[0] = str(mech_p) if mech_p else ""
            entry[1] = str(therm_p) if therm_p else ""
            entry[2] = str(trans_p) if trans_p else ""
            st.success(f"{name}: Cantera → CHEMKIN converted (`{entry[0]}`)")
        for mech_key, paths in chemins.items():
            path_mech, path_therm, path_trans = paths
            if not path_mech and not path_therm and not path_trans:
                continue
            enc = detect_enc(path_mech)
            try:
                mechi = rmn.Model(path_mech, path_therm, path_trans, encoding=enc, base_mechanism=mech_key)
                st.session_state["models"][mech_key] = mechi
                st.success(f"{mech_key} — Model created: {len(mechi.spe)} species, {len(mechi.rea)} reactions (encoding: {enc})")
            except UnicodeDecodeError:
                # encodage probablement mauvais -> on retente en latin1
                try:
                    mechi = rmn.Model(path_mech, path_therm, path_trans, encoding="latin1", base_mechanism=mech_key)
                    st.session_state["models"][mech_key] = mechi
                    st.success(f"{mech_key} — Model created: {len(mechi.spe)} species, {len(mechi.rea)} reactions (encoding: latin1)")
                except Exception as e:
                    st.error(f"**{mech_key}** — Model failed even in latin1: {e}")
            except Exception as e:
                # vraie erreur de compilation (pas un problème d'encodage)
                st.error(f"**{mech_key}** — Model failed (encoding {enc} was fine): {e}")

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
                # Transport data info
                has_trans = bool(getattr(m, "path_trans", "")) or bool(getattr(m, "trans", None))
                if has_trans:
                    trans = getattr(m, "trans", None)
                    if isinstance(trans, dict):
                        n_trans_spe = len(trans)
                    else:
                        n_trans_spe = len(getattr(trans, "spe", []))
                    st.write(f"🚚 Transport data: **yes**, {n_trans_spe} / {len(m.spe)} species with transport data")
                else:
                    st.write("🚚 Transport data: **no**")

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
