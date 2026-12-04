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
#test
RESET_LABEL = "↺ reset to default"
COLOR_PALETTE = list(plt.cm.tab20.colors) + list(plt.cm.Set3.colors)
STATUS_OPTIONS = ["Maximum", "Very high", "High", "Low", "Very low", "Remove species", "User preset"]
DONE_STATUSES = ("Maximum", "Very high", "High", "Remove species", "User preset")

def compute_confidence(tmp_translation):
    """Return (confidence_index, default_translation) from a raw translations entry."""
    confidence = ""
    default_translation = ""
    if type(tmp_translation[0]) is list:
        check_error = tmp_translation[0][3]

        if check_error[1] == 0:
            confidence = 0
            default_translation = tmp_translation[0][1]

        elif check_error[0] == 0 and tmp_translation[0][0] != None:
            default_translation = tmp_translation[0][0]
            confidence = 0

        else:
            diff_trans = check_error[1] / check_error[2]

            if diff_trans > 0.8:
                confidence = 3
                default_translation = tmp_translation[0][1] if tmp_translation[0][1] != None else ""

            elif diff_trans > 0.1:

                if tmp_translation[0][0] != tmp_translation[0][1]:
                    confidence = 3
                    default_translation = tmp_translation[0][1]

                else:
                    if tmp_translation[0][1] != tmp_translation[0][2]:
                        confidence = 2
                        default_translation = tmp_translation[0][0]

                    else:
                        confidence = 1
                        default_translation = tmp_translation[0][0]

            else:
                confidence = 1
                default_translation = tmp_translation[0][1]

    else:

        if tmp_translation[1] is False:
            confidence = 1
            default_translation = tmp_translation[0]

        elif tmp_translation[1] is True:

            if tmp_translation[2][0] == 0:
                confidence = 2
                default_translation = tmp_translation[0]

            else:
                confidence = 4
                default_translation = tmp_translation[0]

        else:
            raise Exception(f"ERROR : {tmp_translation} index 1 not True nor False")

    return confidence, default_translation

st.set_page_config(
    page_title="TIRAMISU",
    page_icon="🗂️",
    layout="wide",
)



def format_str(value) :
    value=float(value)
    if value >= 1000 :
        return f'{value:.1e}'
    elif value >= 100 :
        return f'{value:.1f}'
    elif value >= 10 :
        return f'{value:.2f}'
    elif value >= 1 :
        return f'{value:.3f}'
    elif value >= 0.1 : 
        return(f'{value:.3f}')
    else :
        return(f'{value:.1e}')

def _reset_translation(key, default):
    if st.session_state.get(key) == RESET_LABEL:
        st.session_state[key] = default

def _preset_uploaded():
    """on_change of the translation-file uploader: translations are already known,
    so the permutation search can be skipped (max_perm = 1)."""
    st.session_state["trans_max_perm"] = "1"


def parse_translation_file(uploaded):
    """Parse a translation .txt ('SPECIES -> value') into a dict of presets."""
    presets = {}
    for line in uploaded.getvalue().decode("utf-8").splitlines():
        line = line.strip()
        if not line or "->" not in line:
            continue
        k, v = (x.strip() for x in line.split("->", 1))
        presets[k] = v
    return presets

def page_accueil():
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

    import os
    import tempfile

    upload_dir = os.path.join(tempfile.gettempdir(), "tiramisu_uploads")
    os.makedirs(upload_dir, exist_ok=True)

    # Number of mechanism containers (starts at 0: nothing shown until "+" is pressed)
    if "n_mechanisms" not in st.session_state:
        st.session_state["n_mechanisms"] = 0

    col_plus, col_reset = st.columns(2)
    with col_plus:
        if st.button("➕ Add a mechanism"):
            st.session_state["n_mechanisms"] += 1
    with col_reset:
        if st.button("🔄 Reset"):
            st.session_state["n_mechanisms"] = 0
            st.session_state["mechanism_paths"] = {}
            for key in list(st.session_state.keys()):
                if key.startswith("upload_"):
                    del st.session_state[key]

    if st.session_state["n_mechanisms"] == 0:
        st.caption("No mechanism yet. Press ➕ to add one.")

    chemins = {}  # {"mech1": [mech_1, therm_1, trans_1], ...}, '' if a file is missing
    for i in range(1, st.session_state["n_mechanisms"] + 1):
        with st.container(border=True):
            st.markdown(f"**Mechanism {i}**")
            paths_i = []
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
            chemins[f"mech{i}"] = paths_i

    # Paths stored in session state so the other pages can use them
    st.session_state["mechanism_paths"] = chemins

    # --- Button to process: build a rmn.Model for each mechanism ---
    if st.button("⚙️ Process files"):
        # {"mech1": model1, "mech2": model2, ...}, shared with the other pages via session_state
        if "models" not in st.session_state:
            st.session_state["models"] = {}
        for mech_key, paths in chemins.items():
            path_mech, path_therm, path_trans = paths
            if not path_mech and not path_therm and not path_trans:
                continue
            try:
                # detect the encoding of the mechanism file (fallback: utf-8)
                enc = "utf-8"
                if path_mech:
                    with open(path_mech, "rb") as f:
                        enc = chardet.detect(f.read())["encoding"] or "utf-8"
                mechi = rmn.Model(path_mech, path_therm, path_trans, encoding=enc)
                st.session_state["models"][mech_key] = mechi
                st.success(f"{mech_key} — Model created : {len(mechi.spe)} species, {len(mechi.rea)} reactions (encoding: {enc})")
            except Exception as e:
                st.error(f"**{mech_key}** — Model failed: {e}")

#    # --- Shown only after Process has been used: pick one compiled mechanism ---
#    models = st.session_state.get("models", {})
#    if models:
#        # the widget stores its value in st.session_state["selected_mechanism"] by itself
#        st.selectbox(
#            "Select a compiled mechanism",
#            list(models.keys()),
#            key="selected_mechanism",
#        )

def page_translation():
    st.title("🔀 Translation")
    st.markdown(
        """
        **Translate automatically the species from one model into another.**

        Species are grouped into isomer families and matched between the two mechanisms
        by comparing their Gibbs energy ΔG°/RT (computed from the NASA polynomials) over the
        whole temperature range, using the NMAD criterion. Two matching methods are combined:
        best pairwise NMAD first, then the best permutation of the whole isomer group
        (mean-NMAD). A translation is kept only when a confidence threshold is met; otherwise
        it is left to an assisted manual step, helped by comparing the reactions involving
        the species in both mechanisms.
        """
    )
    st.divider()

    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    # --- Bar like on the home page: pick a source mechanism, an arrow, a target mechanism ---
    with st.container(border=True):
        col_from, col_arrow, col_to = st.columns([3, 1, 3])
        with col_from:
            mech_from = st.selectbox("From mechanism", list(models.keys()), key="trans_from")
        with col_arrow:
            st.markdown(
                "<svg width='60' height='24' style='display:block;margin:auto'>"
                "<defs><marker id='arrowhead' markerWidth='8' markerHeight='8' refX='6' refY='3' orient='auto'>"
                "<path d='M0,0 L6,3 L0,6 z' fill='black'/></marker></defs>"
                "<line x1='0' y1='12' x2='52' y2='12' stroke='black' stroke-width='2' marker-end='url(#arrowhead)'/>"
                "</svg>",
                unsafe_allow_html=True,
            )
            # free text input: no +/- steppers, accepts scientific notation (1e15)
            raw = st.text_input(
                "Maximum number of permutations",
                value="10000",
                key="trans_max_perm",
            )
            try:
                max_perm = int(float(raw))
            except ValueError:
                st.warning("Invalid number, falling back to 10000.")
                max_perm = 10000
        with col_to:
            mech_to = st.selectbox("To mechanism", list(models.keys()), key="trans_to")

    # --- Optional: upload a previous translation file to preset the defaults ---
    uploaded_trans = st.file_uploader(
        "Upload a translation file (.txt) to preset the translations",
        type=["txt"],
        key="upload_translation",
        on_change=_preset_uploaded,  # sets trans_max_perm = "1"
    )
    use_presets = st.checkbox(
        "Use preset translation file",
        value=uploaded_trans is not None,
        help="Apply the uploaded file as default translations/statuses. Uncheck to ignore it.",
    )
    user_presets = parse_translation_file(uploaded_trans) if (uploaded_trans is not None and use_presets) else {}

    # --- Translate button + Reset button + checkbox to collapse the completed groups ---
    col_btn, col_reset, col_chk = st.columns([3, 2, 2])
    with col_btn:
        translate_clicked = st.button("🔀 Translate")
    with col_reset:
        reset_clicked = st.button("🔄 Reset")
    with col_chk:
        collapse_done = st.checkbox(
            "Collapse completed groups",
            value=False,
            help="When checked, isomer groups whose statuses are all done are shown collapsed.",
        )
    if reset_clicked:
        # clear previous translation choices (keep the mechanism selectors / max_perm inputs)
        keep = {"trans_from", "trans_to", "trans_max_perm"}
        for key in list(st.session_state.keys()):
            if key == "translation_result" or (
                key.startswith(("trans_", "status_", "chk_")) and key not in keep
            ):
                del st.session_state[key]
        st.rerun()
    if translate_clicked:
        if not mech_from or not mech_to or mech_from == mech_to:
            st.info("Select two different mechanisms to translate.")
        else:
            try:
                result = mt.streamlit_translation(
                    st.session_state["models"][mech_from],
                    st.session_state["models"][mech_to],
                    max_perm,
                )
                st.session_state["translation_result"] = result
                st.success(
                    f"Translation **{mech_from}** into **{mech_to}** done "
                    f"(maximum number of permutations: {max_perm})."
                )
            except Exception as e:
                st.error(f"Translation **{mech_from}** → **{mech_to}** failed: {e}")
                st.error(f"{st.session_state["models"][mech_from].spe}")
                st.error(f"{st.session_state["models"][mech_to].spe[0].__dict__}")
    result = st.session_state.get("translation_result")
    if result:
        for iso_groups in result:
            name = "".join(x + str(y) for x, y in iso_groups.atomic_composition)

            if iso_groups.translations != {}:
                # color of the header line depends on the statuses inside:
                # green when all done, red-ish otherwise.
                # fallback to the widget default (STATUS_OPTIONS[confidence]) when the key
                # is not in session_state yet (e.g. right after a Reset), otherwise the
                # header would stay red until the next rerun
                statuses = []
                for sg in iso_groups.translations:
                    key = f"status_{name}_{sg}"
                    if key in st.session_state:
                        statuses.append(st.session_state[key])
                    else:
                        conf, _ = compute_confidence(iso_groups.translations[sg])
                        statuses.append(STATUS_OPTIONS[conf])
                all_done = all(s in DONE_STATUSES for s in statuses)
                color = "#DFF0D8" if all_done else "#F2DEDE"  # green / light red
                # completed groups become a collapsed expander when the checkbox is on
                use_expander = all_done and collapse_done
                if use_expander:
                    ctx = st.expander(f"✅ atomic composition: `{name}` (done)", expanded=False)
                else:
                    ctx = st.container(border=True)
                with ctx:
                    if not use_expander:
                        st.markdown(
                            f'<div style="background-color: {color}; border-radius: 6px; padding: 4px 10px;">'
                            f"atomic composition: <code>{name}</code></div>",
                            unsafe_allow_html=True,
                        )
                    col_key, col_sel, col_status, col_plot = st.columns([2, 2, 2, 4])
                    with col_key:
                        st.write('Species to translate')
                    with col_sel:
                        st.write('Translation')
                    with col_status:
                        st.write('Confidence')
                    with col_plot:
                        st.write('ΔG/RT species1-species2')
                    for sub_group in iso_groups.translations:

                        tmp_translation = iso_groups.translations[sub_group]
                        confidence, default_translation = compute_confidence(tmp_translation)

                        index_default_translation = 0 if default_translation == None or default_translation == '' else [x.species for x in iso_groups.model2_species].index(default_translation) + 1
                        status_index = confidence
                        # user presets from an uploaded translation file redefine the defaults
                        # (only when the species is actually present in the file)
                        if user_presets and str(sub_group) in user_presets:
                            preset = user_presets[str(sub_group)]
                            if preset == "*to_remove*":
                                status_index = STATUS_OPTIONS.index("Remove species")  # translation default unchanged
                            elif preset in ("", "None"):
                                index_default_translation = 0                         # empty translation
                                status_index = STATUS_OPTIONS.index("User preset")
                            elif preset in [x.species for x in iso_groups.model2_species]:
                                index_default_translation = [x.species for x in iso_groups.model2_species].index(preset) + 1
                                status_index = STATUS_OPTIONS.index("User preset")

                        col_key, col_sel, col_status, col_plot = st.columns([2, 2, 2, 4])
                        with col_key:
                            st.write(sub_group)
                        with col_sel:
                            st.selectbox(
                                f"Translation of {sub_group}",
                                [" "] + list(iso_groups.model2_species) + [RESET_LABEL],
                                key=f"trans_{name}_{sub_group}",
                                label_visibility="collapsed",
                                index=index_default_translation,
                                on_change=_reset_translation,
                                args=(
                                    f"trans_{name}_{sub_group}",
                                    default_translation if default_translation not in (None, "") else " ",
                                ),
                            )
                        with col_status:
                            st.selectbox(
                                "Status",
                                STATUS_OPTIONS,
                                key=f"status_{name}_{sub_group}",
                                label_visibility="collapsed",
                                index=status_index,
                            )
                        with col_plot:
                            choice = st.session_state.get(f"trans_{name}_{sub_group}", " ")
                            if choice != " ":
                                spe1 = iso_groups.return_species(str(sub_group), 1)
                                spe2 = iso_groups.return_species(str(choice), 2)

                                low_temp = max(spe1.temp_list[0], spe2.temp_list[0])
                                high_temp = min(spe1.temp_list[2], spe2.temp_list[2])
                                temp = np.linspace(low_temp, high_temp, 350)
                                G_model1 = [x for x, y in zip(spe1.G_new(temp), temp)]
                                G_model2 = [x for x, y in zip(spe2.G_new(temp), temp)]
                                G_diff = np.array(G_model1) - np.array(G_model2)

                                st.line_chart(pd.DataFrame({"ΔG/RT": G_diff}, index=temp), height=150, x_label='T (K)', y_label='G/RT')
                            else:
                                st.line_chart(
                                    pd.DataFrame({"ΔG/RT": [float("nan"), float("nan")]}, index=[0, 1]),
                                    height=150, x_label='T (K)', y_label='G/RT',
                                )

                        # full-width line under each sub_group row: unfoldable details
                        with st.expander("🔍 detail"):
                            if type(tmp_translation[0]) is list:
                                col_det1, col_det2, col_det3 = st.columns([3, 1, 1])
                                with col_det1:
                                    st.write("Guess method 1 / Matching score:")
                                    st.write("Guess method 2 best / Matching score:")
                                    st.write("Guess method 2 second best / Matching score:")
                                with col_det2:
                                    st.write(f"{tmp_translation[0][0]}")
                                    st.write(f"{tmp_translation[0][1]}")
                                    st.write(f"{tmp_translation[0][2]}")
                                with col_det3:
                                    st.write(f"{format_str(tmp_translation[0][3][0])}")
                                    st.write(f"{format_str(tmp_translation[0][3][1])}")
                                    st.write(f"{format_str(tmp_translation[0][3][2])}")
                            else:
                                col_det1, col_det2, col_det3 = st.columns([3, 1, 1])
                                with col_det1:
                                    st.write("Guess method 1 / Matching score:")
                                with col_det2:
                                    st.write(f"{tmp_translation[0]}")
                                with col_det3:
                                    st.write(f"{format_str(tmp_translation[2][0])}")
                                if tmp_translation[1] is True:
                                    st.write(tmp_translation[-1])

                    # --- G/RT overview: model1 species solid, model2 dashed, toggle via checkboxes ---
                    col_check1, col_check2, col_chart = st.columns([1, 1, 4])
                    with col_check1:
                        st.markdown("**Species 1**")
                        for sp in iso_groups.model1_species:
                            st.checkbox(sp.species, value=True, key=f"chk_{name}_{sp.species}_1")
                    with col_check2:
                        st.markdown("**Species 2**")
                        for sp in iso_groups.model2_species:
                            st.checkbox(sp.species, value=True, key=f"chk_{name}_{sp.species}_2")
                    with col_chart:
                        species1 = list(iso_groups.model1_species)
                        species2 = list(iso_groups.model2_species)
                        rows1, rows2 = [], []
                        color_of1, color_of2 = {}, {}  # species name -> fixed color, per model
                        for model_idx, (species, rows, color_of) in enumerate(
                            ((species1, rows1, color_of1), (species2, rows2, color_of2)), start=1
                        ):
                            # palette continues from model1 into model2: no color reset
                            offset = len(species1) if model_idx == 2 else 0
                            for j, sp in enumerate(species):
                                r, g, b = COLOR_PALETTE[(offset + j) % len(COLOR_PALETTE)]
                                color_of[sp.species] = f"rgb({int(r*255)},{int(g*255)},{int(b*255)})"
                                if st.session_state.get(f"chk_{name}_{sp.species}_{model_idx}", True):
                                    data = sp.plot_data()
                                    gvals = [x / 1.987 / y for x, y in zip(data["g"], data["T"])]
                                    for t, gv in zip(data["T"], gvals):
                                        rows.append({"T": t, "G/RT": gv, "species": sp.species})
                        df1 = pd.DataFrame(rows1).rename(columns={"species": "sp1"})
                        df2 = pd.DataFrame(rows2).rename(columns={"species": "sp2"})

                        # one scale PER MODEL (own domain) so the two legends stay separate;
                        # the palette offset above keeps the colors continuous across models
                        enc1 = dict(
                            x=alt.X("T:Q", title="T (K)"), y="G/RT:Q",
                            color=alt.Color(
                                "sp1:N",
                                scale=alt.Scale(domain=list(color_of1.keys()), range=list(color_of1.values())),
                                legend=alt.Legend(title="Species 1", orient="right"),
                            ),
                            tooltip=["sp1:N", "T:Q", "G/RT:Q"],
                        )
                        enc2 = dict(
                            x="T:Q", y="G/RT:Q",
                            color=alt.Color(
                                "sp2:N",
                                scale=alt.Scale(domain=list(color_of2.keys()), range=list(color_of2.values())),
                                legend=alt.Legend(title="Species 2", orient="right"),
                            ),
                            tooltip=["sp2:N", "T:Q", "G/RT:Q"],
                        )
                        chart = alt.layer(
                            alt.Chart(df1).mark_line().encode(**enc1),                 # model1: solid
                            alt.Chart(df2).mark_line(strokeDash=[5, 5]).encode(**enc2)  # model2: dashed
                        ).resolve_scale(
                            # without this, Vega-Lite UNIFIES the color scales of the two layers
                            # -> merged legend + default colors; independent keeps both scales
                            color="independent"
                        ).properties(height=300).interactive()                          # zoom/pan enabled
                        st.altair_chart(chart, width="stretch")

        # --- Final "Build translated mechanism" button: enabled only when ALL groups are done ---
        all_groups_done = True
        for iso_groups in result:
            name = "".join(x + str(y) for x, y in iso_groups.atomic_composition)
            for sg in iso_groups.translations:
                key = f"status_{name}_{sg}"
                if key in st.session_state:
                    status = st.session_state[key]
                else:
                    status = STATUS_OPTIONS[compute_confidence(iso_groups.translations[sg])[0]]
                if status not in DONE_STATUSES:
                    all_groups_done = False

        if st.button("🧭 Build translated mechanism", disabled=not all_groups_done):
            # translation_dict: {species from col_key: species from col_sel}
            # - status "Remove species" -> "*to_remove*" (priority over the choice)
            # - empty choice -> NOT kept in the dict, but written as None in the .txt
            translation_dict = {}
            txt_lines = []
            for iso_groups in result:
                name = "".join(x + str(y) for x, y in iso_groups.atomic_composition)
                for sg in iso_groups.translations:
                    key = f"status_{name}_{sg}"
                    status = st.session_state.get(key, STATUS_OPTIONS[compute_confidence(iso_groups.translations[sg])[0]])
                    choice = st.session_state.get(f"trans_{name}_{sg}", " ")
                    sg = str(sg)
                    if status == "Remove species":
                        translation_dict[sg] = "*to_remove*"
                        txt_lines.append(f"{sg} -> *to_remove*")
                    elif choice in (" ", RESET_LABEL, None, ""):
                        txt_lines.append(f"{sg} -> None")  # empty translation, only in the file
                    else:
                        translation_dict[sg] = choice.species
                        txt_lines.append(f"{sg} -> {choice}")
            st.session_state["final_translation"] = translation_dict
            st.session_state["final_translation_txt"] = "\n".join(txt_lines)
            st.success(f"Translation dict built: {len(translation_dict)} species.")

            # build the translated mechanism from the source one + the dict
            try:
                new_mech, removed_reactions = mt.translate(st.session_state["models"][mech_from], translation_dict)
                new_key = f"translated_{mech_from}"
                st.write(f'1 {new_mech.spe}')
                new_mech=st.session_state["models"][mech_from]
                st.session_state["models"][new_key] = new_mech
                st.session_state["removed_reactions"] = removed_reactions

                st.success(
                    f"Mechanism **{new_key}** created: {len(new_mech.spe)} species, "
                    f"{len(new_mech.rea)} reactions ({len(removed_reactions)} reactions removed)."
                ) 
            except Exception as e:
                st.error(f"Mechanism translation failed: {e}")

        if "final_translation_txt" in st.session_state:
            st.download_button(
                "📥 Download translation (.txt)",
                data=st.session_state["final_translation_txt"],
                file_name="translation.txt",
                mime="text/plain",
            )
        if st.session_state.get("removed_reactions"):
            with st.expander("🗑️ Removed reactions"):
                for r in st.session_state["removed_reactions"]:
                    st.write(r)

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
        "Exclude", all_species, default=st.session_state["ext_exclude"], key="ext_exclude_ms",
        label_visibility="collapsed",
    )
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
# 2. DONNÉES
# ============================================================
def page_donnees():
    st.title("📊 Données")
    st.markdown("Importez ou consultez vos données ici.")
    fichier = st.file_uploader("Déposer un fichier CSV", type=["csv"])
    if fichier is not None:
        import pandas as pd
        df = pd.read_csv(fichier)
        st.dataframe(df, use_container_width=True)
    else:
        st.warning("Aucun fichier chargé pour le moment.")


# ============================================================
# 3. ANALYSE
# ============================================================
def page_analyse():
    st.title("🔍 Analyse")
    st.markdown("Lancez une analyse sur vos données.")
    methode = st.selectbox("Méthode d'analyse", ["Résumé statistique", "Corrélation", "Détection de valeurs aberrantes"])
    seuil = st.slider("Seuil de confiance (%)", 80, 99, 95)
    if st.button("Lancer l'analyse"):
        st.success(f"Analyse « {methode} » lancée avec un seuil de {seuil} %.")


# ============================================================
# 4. VISUALISATION
# ============================================================
def page_visualisation():
    st.title("📈 Visualisation")
    st.markdown("Visualisez vos résultats sous forme de graphiques.")
    import numpy as np
    import pandas as pd
    donnees = pd.DataFrame(
        {"Mois": ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin"],
         "Valeur": np.random.randint(10, 100, 6)}
    )
    type_graph = st.radio("Type de graphique", ["Barres", "Ligne", "Aire"], horizontal=True)
    if type_graph == "Barres":
        st.bar_chart(donnees.set_index("Mois"))
    elif type_graph == "Ligne":
        st.line_chart(donnees.set_index("Mois"))
    else:
        st.area_chart(donnees.set_index("Mois"))


# ============================================================
# 5. PARAMÈTRES
# ============================================================
def page_parametres():
    st.title("⚙️ Paramètres")
    st.markdown("Configurez l'application selon vos préférences.")
    with st.form("form_parametres"):
        theme = st.selectbox("Thème", ["Clair", "Sombre"])
        langue = st.radio("Langue", ["Français", "English"], horizontal=True)
        notifications = st.checkbox("Activer les notifications")
        sauvegarde = st.form_submit_button("💾 Enregistrer")
    if sauvegarde:
        st.success(f"Paramètres enregistrés : thème={theme}, langue={langue}, notifications={notifications}.")


# ============================================================
# 6. À PROPOS
# ============================================================
def page_apropos():
    st.title("ℹ️ À propos")
    st.markdown("### Mon Application Streamlit")
    st.write("Application de démonstration avec **6 fenêtres** navigables via la barre latérale.")
    st.markdown("- 🏠 Accueil\n- 📊 Données\n- 🔍 Analyse\n- 📈 Visualisation\n- ⚙️ Paramètres\n- ℹ️ À propos")
    st.caption("Conçue avec Streamlit.")


# ============================================================
# NAVIGATION ENTRE LES 6 FENÊTRES
# ============================================================
pg = st.navigation(
    {
        "Principal": [
            st.Page(page_accueil, title="Accueil", icon="🏠", default=True),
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
