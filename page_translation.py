# -*- coding: utf-8 -*-
"""
Created on Mon Dec 7 2026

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
from tiramisu_common import *


# ---------- Cached helpers (recomputed only when their string keys change) ----------

@st.cache_data(show_spinner=False)
def _conf_cached(mech_from, mech_to, max_perm, group_name, sub_group_str):
    result = st.session_state["translation_result"]
    iso = next(g for g in result
               if "".join(x + str(y) for x, y in g.atomic_composition) == group_name)
    sg = next(k for k in iso.translations if str(k) == sub_group_str)
    return compute_confidence(iso.translations[sg])


@st.cache_data(show_spinner=False)
def _gdiff_cached(mech_from, mech_to, max_perm, group_name, sub_group_str, choice_str):
    result = st.session_state["translation_result"]
    iso = next(g for g in result
               if "".join(x + str(y) for x, y in g.atomic_composition) == group_name)
    spe1 = iso.return_species(sub_group_str, 1)
    spe2 = iso.return_species(choice_str, 2)
    low = max(spe1.temp_list[0], spe2.temp_list[0])
    high = min(spe1.temp_list[2], spe2.temp_list[2])
    temp = np.linspace(low, high, 350)
    g1 = np.array([x for x, _ in zip(spe1.G_new(temp), temp)])
    g2 = np.array([x for x, _ in zip(spe2.G_new(temp), temp)])
    return temp, g1 - g2


@st.cache_data(show_spinner=False)
def _grt_curve(mech_from, mech_to, sp_name):
    for key in (mech_from, mech_to):
        model = st.session_state["models"][key]
        for s in model.spe:
            if getattr(s, "species", str(s)) == sp_name:
                data = model.therm[s].plot_data()
                g = [x / 1.987 / y for x, y in zip(data["g"], data["T"])]
                return list(data["T"]), g
    return [], []


def _clear_caches():
    _conf_cached.clear()
    _gdiff_cached.clear()
    _grt_curve.clear()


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

def page_translation():
    render_header()
    # thick border on every bordered container (top bar + isomer groups)
    st.markdown(
    """
    <style>
    /* bordure épaisse seulement pour les containers de groupes (ils contiennent un bandeau grp-*) */
    div.stVerticalBlock.st-emotion-cache-11mifpt:has(.grp-todo),
    div.stVerticalBlock.st-emotion-cache-11mifpt:has(.grp-done),
    div.stVerticalBlock[style*="border"]:has(.grp-todo),
    div.stVerticalBlock[style*="border"]:has(.grp-done) {
        border-width: 4px !important;
        border-style: solid !important;
        border-color: #ff4b4b !important;   /* rouge = pas validé */
        border-radius: 10px !important;
    }
    /* vert quand le groupe est validé */
    div.stVerticalBlock.st-emotion-cache-11mifpt:has(.grp-done) {
        border-color: #2ca02c !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
    )
    st.markdown(
        "<style>[data-testid='stMarkdown'] p {text-align: justify;}</style>",
        unsafe_allow_html=True
    )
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
        the species in both mechanisms. Further details about the translation methods can be found in the publication above.
        """
    )
    st.divider()

    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    # --- Bar like on the home page: pick a source mechanism, an arrow, a target mechanism ---
    with st.container(border=True):
        col_from, col_arrow, col_to = st.columns([2, 2, 2])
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
            if "trans_max_perm" not in st.session_state:
                st.session_state["trans_max_perm"] = "10000"
            # free text input: no +/- steppers, accepts scientific notation (1e15)
            raw = st.text_input(
                "Maximum number of permutations",
                key="trans_max_perm",help = """Maximum number of permutations allowed for translation method 2 (best permutation of the whole isomer group, see ref).
                    The number of permutations grows factorially with the size of the isomer group, so method 2 is skipped above this threshold.
                    Raising this value does not change how many translations are done automatically, but gives more suggestions in the assisted manual step, at the cost of computation time."""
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
        key="tr_presets"
    )
    user_presets = parse_translation_file(uploaded_trans) if (uploaded_trans is not None and use_presets) else {}

    # --- Translate button + Reset button + collapse/expand buttons ---
    col_btn, col_reset, col_chk = st.columns([3, 2, 2])
    with col_btn:
        translate_clicked = st.button("🔀 Translate", key="tr_translate")
    with col_reset:
        reset_clicked = st.button("🔄 Reset", key="tr_reset")
    with col_chk:
        c_col, c_exp = st.columns(2)
        with c_col:
            if st.button("🗂️ Collapse done", key="tr_collapse_btn",
                         help="Collapse the isomer groups that are completed right now."):
                res = st.session_state.get("translation_result")
                done_names = set()
                if res:
                    for g in res:
                        if g.translations == {}:
                            continue
                        n = "".join(x + str(y) for x, y in g.atomic_composition)
                        all_done = True
                        for sg in g.translations:
                            st_key = f"status_{n}_{sg}"
                            status = st.session_state.get(
                                st_key,
                                STATUS_OPTIONS[_conf_cached(mech_from, mech_to, max_perm, n, str(sg))[0]])
                            if status not in DONE_STATUSES:
                                all_done = False
                                break
                        if all_done:
                            done_names.add(n)
                st.session_state["tr_collapsed_groups"] = done_names
                st.rerun()
        with c_exp:
            if st.button("🗂️ Expand all", key="tr_expand_btn",
                         help="Expand all isomer groups again."):
                st.session_state["tr_collapsed_groups"] = set()
                st.rerun()
    st.markdown("""**Translations are grouped per isomer group.**""",
        )
    if reset_clicked:
        keep = {"trans_from", "trans_to", "trans_max_perm"}
        for key in list(st.session_state.keys()):
            if key == "translation_result" or (
                key.startswith(("trans_", "status_", "chk_")) and key not in keep
            ):
                del st.session_state[key]
        st.session_state.pop("tr_collapsed_groups", None)
        _clear_caches()
        st.rerun()
    if translate_clicked:
        if not mech_from or not mech_to or mech_from == mech_to:
            st.info("Select two different mechanisms to translate.")
        else:
            try:
                _clear_caches()
                result = mt.streamlit_translation(
                    st.session_state["models"][mech_from],
                    st.session_state["models"][mech_to],
                    max_perm,
                )
                st.session_state["translation_result"] = result
                st.session_state.pop("tr_collapsed_groups", None)
                st.success(
                    f"Translation **{mech_from}** into **{mech_to}** done "
                    f"(maximum number of permutations: {max_perm})."
                )
            except Exception as e:
                st.error(f"Translation **{mech_from}** → **{mech_to}** failed: {e}")
                st.error(f"{st.session_state['models'][mech_from].spe}")
                st.error(f"{st.session_state['models'][mech_to].spe[0].__dict__}")
    result = st.session_state.get("translation_result")
    if result:
        for iso_groups in result:
            name = "".join(x + str(y) for x, y in iso_groups.atomic_composition)

            if iso_groups.translations != {}:
                statuses = []
                for sg in iso_groups.translations:
                    key = f"status_{name}_{sg}"
                    if key in st.session_state:
                        statuses.append(st.session_state[key])
                    else:
                        conf, _ = _conf_cached(mech_from, mech_to, max_perm, name, str(sg))
                        statuses.append(STATUS_OPTIONS[conf])
                all_done = all(s in DONE_STATUSES for s in statuses)
                color = "#DFF0D8" if all_done else "#F2DEDE"  # green / light red
                use_expander = name in st.session_state.get("tr_collapsed_groups", set())
                if use_expander:
                    ctx = st.expander(f"✅ Isomer group atomic composition: `{name}` (done)", expanded=False)
                else:
                    ctx = st.container(border=True)
                with ctx:
                    if not use_expander:
                        st.markdown(
                            f'<div class="{"grp-done" if all_done else "grp-todo"}" '
                            f'style="background-color: {color}; border-radius: 6px; padding: 4px 10px;">'
                            f"Isomer group atomic composition: <code>{name}</code></div>",
                            unsafe_allow_html=True,
                        )
                    col_key, col_sel, col_status, col_plot = st.columns([2, 2, 2, 4])
                    with col_key:
                        st.write('Species to translate')
                    with col_sel:
                        st.write('Translation')
                    with col_status:
                        st.text('Confidence', help=("Confidence levels (NMAD criterion on ΔG°/RT over the whole T range).  "
                                                    "\nNMAD1 = NMAD of the best global translation (method 2 best permutation),  "
                                                    "\nNMAD2 = NMAD of the second-best permutation.  "
                                                    "\n- **Maximum**: best NMAD = 0 (identical NASA polynomials for all isomers), or method-1 NMAD = 0 with a non-null guess.  "
                                                    "\n- **Very high**: NMAD1/NMAD2 <= 0.1, or 0.1 < NMAD1/NMAD2 <= 0.8 with all three guesses equal or only one translation possible and NMAD < 1.  "
                                                    "\n- **High**: 0.1 < NMAD1/NMAD2 <= 0.8 with method-1 guess = best global guess != second-best global guess, or permutation method not computable but NMAD = 0.  "
                                                    "\n- **Low**: NMAD1/NMAD2 > 0.8, or 0.1 < NMAD1/NMAD2 <= 0.8 with method-1 guess != best global guess.  "
                                                    "\n- **Very low**: permutation method not computable and NMAD > 1."
                                                    ))
                    with col_plot:
                        st.write('ΔG/RT species1-species2')
                    for sub_group in iso_groups.translations:

                        tmp_translation = iso_groups.translations[sub_group]
                        confidence, default_translation = _conf_cached(mech_from, mech_to, max_perm, name, str(sub_group))

                        index_default_translation = 0 if default_translation == None or default_translation == '' else [x.species for x in iso_groups.model2_species].index(default_translation) + 1
                        status_index = confidence
                        if user_presets and str(sub_group) in user_presets:
                            preset = user_presets[str(sub_group)]
                            trans_key = f"trans_{name}_{sub_group}"
                            status_key = f"status_{name}_{sub_group}"
                            if preset == "*to_remove*":
                                status_index = STATUS_OPTIONS.index("Remove species")
                                st.session_state[status_key] = STATUS_OPTIONS[status_index]
                            elif preset in ("", "None"):
                                index_default_translation = 0
                                status_index = STATUS_OPTIONS.index("User preset")
                                st.session_state[trans_key] = "no translation"
                                st.session_state[status_key] = STATUS_OPTIONS[status_index]
                            else:
                                match = next((x for x in iso_groups.model2_species
                                              if x.species.lower() == preset.lower()), None)
                                if match is not None:
                                    index_default_translation = [x.species for x in iso_groups.model2_species].index(match.species) + 1
                                    status_index = STATUS_OPTIONS.index("User preset")
                                    st.session_state[trans_key] = match
                                    st.session_state[status_key] = STATUS_OPTIONS[status_index]
                                else:
                                    st.warning(f"Preset '{preset}' for {sub_group}: no matching species in target mechanism — ignored.")

                        col_key, col_sel, col_status, col_plot = st.columns([2, 2, 2, 4])
                        with col_key:
                            st.write(sub_group)
                        with col_sel:
                            st.selectbox(
                                f"Translation of {sub_group}",
                                ["no translation"] + list(iso_groups.model2_species) + [RESET_LABEL],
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
                                index=status_index
                            )
                        with col_plot:
                            choice = st.session_state.get(f"trans_{name}_{sub_group}", " ")
                            if choice != "no translation":
                                temp, G_diff = _gdiff_cached(mech_from, mech_to, max_perm, name, str(sub_group), str(choice))
                                st.line_chart(pd.DataFrame({"ΔG/RT": G_diff}, index=temp), height=150, x_label='T (K)', y_label='G/RT')
                            else:
                                st.line_chart(
                                    pd.DataFrame({"ΔG/RT": [float("nan"), float("nan")]}, index=[0, 1]),
                                    height=150, x_label='T (K)', y_label='G/RT',
                                )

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
                    col_check1, col_check2, col_chart = st.columns([1, 1, 5])
                    with col_check1:
                        st.markdown("**Species to translate**")
                        for sp in iso_groups.model1_species:
                            st.checkbox(sp.species, value=True, key=f"chk_{name}_{sp.species}_1")
                    with col_check2:
                        st.markdown("**Translations**")
                        for sp in iso_groups.model2_species:
                            st.checkbox(sp.species, value=True, key=f"chk_{name}_{sp.species}_2")
                    with col_chart:
                        species1 = list(iso_groups.model1_species)
                        species2 = list(iso_groups.model2_species)
                        rows1, rows2 = [], []
                        color_of1, color_of2 = {}, {}
                        for model_idx, (species, rows, color_of) in enumerate(
                            ((species1, rows1, color_of1), (species2, rows2, color_of2)), start=1
                        ):
                            offset = len(species1) if model_idx == 2 else 0
                            for j, sp in enumerate(species):
                                r, g, b = COLOR_PALETTE[(offset + j) % len(COLOR_PALETTE)]
                                color_of[sp.species] = f"rgb({int(r*255)},{int(g*255)},{int(b*255)})"
                                if st.session_state.get(f"chk_{name}_{sp.species}_{model_idx}", True):
                                    T_vals, gvals = _grt_curve(mech_from, mech_to, sp.species)
                                    for t, gv in zip(T_vals, gvals):
                                        rows.append({"T": t, "G/RT": gv, "species": sp.species})
                        df1 = pd.DataFrame(rows1).rename(columns={"species": "sp1"})
                        df2 = pd.DataFrame(rows2).rename(columns={"species": "sp2"})
                        df1["model"] = "Species to translate"
                        df2["model"] = "Translations"
                        line_scale = alt.Scale(domain=["Species to translate", "Translations"], range=[[], [3, 3]])
                        enc1 = dict(
                            x=alt.X("T:Q", title="T (K)"), y="G/RT:Q",
                            color=alt.Color("sp1:N",
                                            scale=alt.Scale(domain=list(color_of1.keys()), range=list(color_of1.values())),
                                            legend=alt.Legend(title="Species to translate", orient="right")),
                            strokeDash=alt.StrokeDash("model:N", scale=line_scale, legend=alt.Legend(title="Line", orient="right")),
                            tooltip=["sp1:N", "T:Q", "G/RT:Q"],
                        )
                        enc2 = dict(
                            x="T:Q", y="G/RT:Q",
                            color=alt.Color("sp2:N",
                                            scale=alt.Scale(domain=list(color_of2.keys()), range=list(color_of2.values())),
                                            legend=alt.Legend(title="Translations", orient="right")),
                            strokeDash=alt.StrokeDash("model:N", scale=line_scale, legend=None),
                            tooltip=["sp2:N", "T:Q", "G/RT:Q"],
                        )
                        chart = alt.layer(
                            alt.Chart(df1).mark_line().encode(**enc1),
                            alt.Chart(df2).mark_line(strokeDash=[5, 5]).encode(**enc2)
                        ).resolve_scale(
                            color="independent"
                        ).properties(height=300).interactive()
                        st.altair_chart(chart, width="stretch")

        # --- Final "Build translated mechanism" button ---
        all_groups_done = True
        for iso_groups in result:
            name = "".join(x + str(y) for x, y in iso_groups.atomic_composition)
            for sg in iso_groups.translations:
                key = f"status_{name}_{sg}"
                if key in st.session_state:
                    status = st.session_state[key]
                else:
                    status = STATUS_OPTIONS[_conf_cached(mech_from, mech_to, max_perm, name, str(sg))[0]]
                if status not in DONE_STATUSES:
                    all_groups_done = False

        if st.button("🧭 Build translated mechanism", disabled=not all_groups_done, key="tr_build"):
            translation_dict = {}
            txt_lines = []
            for iso_groups in result:
                name = "".join(x + str(y) for x, y in iso_groups.atomic_composition)
                for sg in iso_groups.translations:
                    key = f"status_{name}_{sg}"
                    status = st.session_state.get(key, STATUS_OPTIONS[_conf_cached(mech_from, mech_to, max_perm, name, str(sg))[0]])
                    choice = st.session_state.get(f"trans_{name}_{sg}", " ")
                    if choice == "no translation" :
                        choice = ""
                    sg = str(sg)
                    if status == "Remove species":
                        translation_dict[sg] = "*to_remove*"
                        txt_lines.append(f"{sg} -> *to_remove*")
                    elif choice in (" ", RESET_LABEL, None, ""):
                        txt_lines.append(f"{sg} -> None")
                    else:
                        translation_dict[sg] = choice.species
                        txt_lines.append(f"{sg} -> {choice}")
            st.session_state["final_translation"] = translation_dict
            st.session_state["final_translation_txt"] = "\n".join(txt_lines)
            st.success(f"Translation dict built: {len(translation_dict)} species.")

            try:
                new_mech, removed_reactions = mt.translate(st.session_state["models"][mech_from], translation_dict)
                new_key = f"translated_{mech_from}"
                st.session_state["models"][new_key] = new_mech
                st.session_state["removed_reactions"] = removed_reactions
                for reaction in st.session_state["models"][new_key].rea :
                    if reaction.species[0] == reaction.species[1] :
                        st.error(f'UN-LUMPING NEEDED : {reaction.species[0]} = {reaction.species[1]}')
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
