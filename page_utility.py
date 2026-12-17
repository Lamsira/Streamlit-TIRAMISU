import streamlit as st
import re
import pandas as pd
import altair as alt
import re as _re
from read_model_new_streamlit import Thermo
import numpy as np
from tiramisu_common import *


def _iso_comp(iso):
    # "c1h2o1" -> {"c": 1, "h": 2, "o": 1}
    return {a: int(n) if n else 1 for a, n in re.findall(r"([a-z]+)(\d*)", str(iso))}


def page_utility():
    render_header()
    st.title("🛠️ Utility")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    
    st.markdown(
    """
    **Explore and inspect a loaded mechanism.**
    
    Quick tools to look inside a mechanism compiled in the TIRAMISU tab:
    list the isomers of a chemical formula, filter species or reactions with
    custom conditions (atomic composition, species present on a side, reaction
    type...), and plot thermodynamic properties (H/RT, G/RT, S/R, Cp vs T).
    The thermo plot also works from a pasted NASA
    polynomial alone, without picking a species from the mechanism.
    Everything is read-only: these tools never modify the mechanism.
       
       """
    )
    
    st.markdown(
        "**Contents:**   "
        "\n[1. Isomers of a formula](#part1) ·  "
        "\n[2. Filter species](#part2) ·  "
        "\n[3. Filter reactions](#part3) ·  "
        "\n[4. Plot Thermodynamic data](#part4)"
    )
    st.divider()
    # ---------- Partie 1 : isomères ----------
    st.markdown('<a id="part1"></a>', unsafe_allow_html=True)
    st.markdown("**1. List isomers of a chemical formula**")
    mech1 = models[st.selectbox("Mechanism", list(models.keys()), key="ut_iso_mech")]
    formula = st.text_input("Enter a brute formula (e.g. C4H10): all species of the selected mechanism with the same formula are listed.", key="ut_formula")
    if st.button("🔍 List isomers", key="ut_iso_run"):
        try:
            isomers = mech1.isomers(formula)
            st.write(f"**{len(isomers)} isomer(s) of {formula}:**")
            st.write(", ".join(isomers) if isomers else "none found")
        except Exception as e:
            st.error(f"isomers() failed: {e}")
    st.divider()

    # ---------- Partie 2 : conditions sur espèces ----------
    st.markdown('<a id="part2"></a>', unsafe_allow_html=True)
    st.markdown("**2. Search species with conditions**")
    st.caption("Filter the species of the selected mechanism by their atomic composition. Example: atom 'c', '>', 3 → species with more than 3 carbon atoms. Conditions combine with AND / OR.")
    mech2 = models[st.selectbox("Mechanism", list(models.keys()), key="ut_spe_mech")]

    if "ut_conds" not in st.session_state:
        st.session_state["ut_conds"] = [{"op": "AND", "atom": "c", "cmp": ">", "val": 3}]
        
    for row in st.session_state["ut_conds"]:
        row.setdefault("atom", "c")
        row.setdefault("cmp", ">")
        row.setdefault("val", 0)
        row.setdefault("op", "AND")

    for i, row in enumerate(st.session_state["ut_conds"]):   
        c_op, c_atom, c_cmp, c_val, c_del = st.columns([1, 1, 1, 1, 1])
        with c_op:
            if i > 0:
                row["op"] = st.selectbox("Op", ["AND", "OR"], key=f"ut_op_{i}")
        with c_atom:
            row["atom"] = st.text_input("Atom", value=row["atom"], key=f"ut_atom_{i}", label_visibility="collapsed").lower()
        with c_cmp:
            row["cmp"] = st.selectbox("Comparator", [">", ">=", "<", "<=", "==", "!=", "in", "not in"],
                                      key=f"ut_cmp_{i}", label_visibility="collapsed")
        with c_val:
            if row["cmp"] in ("in", "not in"):
                st.write("—")
            else:
                row["val"] = st.number_input("Value", value=row.get("val", 0), key=f"ut_val_{i}", label_visibility="collapsed")
        with c_del:
            if st.button("🗑️", key=f"ut_del_{i}"):
                st.session_state["ut_conds"].pop(i)
                st.rerun()
                
    if st.button("➕ Add condition", key="ut_add"):
        st.session_state["ut_conds"].append({"op": "AND", "atom": "c", "cmp": ">", "val": 0})
        st.rerun()

    def _check(row, spe):
        comp = mech2.therm[spe].atomic_composition
        if row["cmp"] == "in":
            return row["atom"] in comp
        if row["cmp"] == "not in":
            return row["atom"] not in comp
        n = comp.get(row["atom"], 0)
        return {">": n > row["val"], ">=": n >= row["val"], "<": n < row["val"],
                "<=": n <= row["val"], "==": n == row["val"], "!=": n != row["val"]}[row["cmp"]]

    if st.button("🔍 Filter species", key="ut_spe_run"):
        conds = st.session_state["ut_conds"]
        matched = []
        for spe in mech2.spe:
            result = _check(conds[0], spe)
            for row in conds[1:]:
                r = _check(row, spe)
                result = (result and r) if row["op"] == "AND" else (result or r)
            if result:
                matched.append(spe)
        st.write(f"**{len(matched)} / {len(mech2.spe)} species match:**")
        st.write(", ".join(matched) if matched else "none")
    # ---------- Partie 3 : conditions sur réactions ----------
    st.divider()
    st.markdown('<a id="part3"></a>', unsafe_allow_html=True)
    st.markdown("**3. Search reactions with conditions**")
    st.caption("Filter the reactions of the selected mechanism: presence or absence of a species on the reactant and/or product side, conditions on the overall brute formula of the reaction (e.g. 'c1h2o1'), or reaction type (troe, plog, duplicate...). Conditions combine with AND / OR.")
    mech3 = models[st.selectbox("Mechanism", list(models.keys()), key="ut_rea_mech")]

    if "ut_rconds" not in st.session_state:
        st.session_state["ut_rconds"] = []
    for row in st.session_state["ut_rconds"]:
        row.setdefault("op", "AND"); row.setdefault("kind", "species")
        row.setdefault("spe", ""); row.setdefault("side", "both"); row.setdefault("mode", "in")
        row.setdefault("atom", "c"); row.setdefault("cmp", ">"); row.setdefault("val", 0)
        row.setdefault("rtype", "")

    for i, row in enumerate(st.session_state["ut_rconds"]):
        cols = st.columns([1, 1, 2, 1, 1, 1, 1])
        with cols[0]:
            if i > 0:
                row["op"] = st.selectbox("Op", ["AND", "OR"], key=f"ur_op_{i}")
        with cols[1]:
            row["kind"] = st.selectbox("Type", ["species", "atom", "type"], key=f"ur_kind_{i}", label_visibility="collapsed")
        if row["kind"] == "species":
            with cols[2]:
                row["spe"] = st.text_input("Species", value=row["spe"], key=f"ur_spe_{i}", label_visibility="collapsed")
            with cols[3]:
                row["side"] = st.selectbox("Side", ["reactants", "products", "both"], key=f"ur_side_{i}", label_visibility="collapsed")
            with cols[4]:
                row["mode"] = st.selectbox("Mode", ["in", "not in"], key=f"ur_mode_{i}", label_visibility="collapsed")
        elif row["kind"] == "atom":
            with cols[2]:
                row["atom"] = st.text_input("Atom", value=row["atom"], key=f"ur_atom_{i}", label_visibility="collapsed").lower()
            with cols[3]:
                row["cmp"] = st.selectbox("Cmp", [">", ">=", "<", "<=", "==", "!=", "in", "not in"], key=f"ur_cmp_{i}", label_visibility="collapsed")
            with cols[4]:
                if row["cmp"] in ("in", "not in"):
                    st.write("—")
                else:
                    row["val"] = st.number_input("Val", value=row["val"], key=f"ur_val_{i}", label_visibility="collapsed")
        else:  # type
            all_types = sorted({t for rea in mech3.rea for t in rea.reaction_types})
            idx = all_types.index(row["rtype"]) if row["rtype"] in all_types else 0
            with cols[2]:
                row["rtype"] = st.selectbox("Reaction type", all_types, index=idx, key=f"ur_rtype_{i}", label_visibility="collapsed")
            with cols[3]:
                st.write("—")
            with cols[4]:
                row["mode"] = st.selectbox("Mode", ["in", "not in"], key=f"ur_mode_{i}", label_visibility="collapsed")
        with cols[6]:
            if st.button("🗑️", key=f"ur_del_{i}"):
                st.session_state["ut_rconds"].pop(i)
                st.rerun()
    if st.button("➕ Add condition", key="ur_add"):
        st.session_state["ut_rconds"].append({"op": "AND", "kind": "species", "spe": "", "side": "both", "mode": "in",
                                               "atom": "c", "cmp": ">", "val": 0, "rtype": ""})
        st.rerun()

    def _check_rea(row, rea):
        if row["kind"] == "species":
            left = set(rea.species[0]); right = set(rea.species[1])
            sides = {"reactants": [left], "products": [right], "both": [left, right]}[row["side"]]
            present = any(row["spe"] in s for s in sides)
            return present if row["mode"] == "in" else not present
        if row["kind"] == "type":
            present = row["rtype"].lower() in [t.lower() for t in rea.reaction_types]
            return present if row["mode"] == "in" else not present
        comp = _iso_comp(rea.iso)  # atom
        if row["cmp"] == "in":
            return row["atom"] in comp
        if row["cmp"] == "not in":
            return row["atom"] not in comp
        n = comp.get(row["atom"], 0)
        return {">": n > row["val"], ">=": n >= row["val"], "<": n < row["val"],
                "<=": n <= row["val"], "==": n == row["val"], "!=": n != row["val"]}[row["cmp"]]

    if st.button("🔍 Filter reactions", key="ur_run"):
        conds = st.session_state["ut_rconds"]
        if not conds:
            st.info("Add at least one condition.")
        else:
            matched = []
            for rea in mech3.rea:
                result = _check_rea(conds[0], rea)
                for row in conds[1:]:
                    r = _check_rea(row, rea)
                    result = (result and r) if row["op"] == "AND" else (result or r)
                if result:
                    matched.append(rea)
            st.write(f"**{len(matched)} / {len(mech3.rea)} reactions match:**")
            for rea in matched[:100]:
                st.code(rea.prs(), language=None)
            if len(matched) > 100:
                st.caption(f"... and {len(matched) - 100} more")
            st.markdown("**Reaction identifiers** (use these to remove a reaction)")
            st.write(", ".join(str(getattr(rea, "identifier", "?")) for rea in matched))

    # ---------- Partie 4 : données thermo ----------
    
    st.divider()
    st.markdown('<a id="part4"></a>', unsafe_allow_html=True)
    st.markdown("**4. Plot thermodynamic data**")
    st.caption("Pick species from the mechanism, or paste a NASA polynomial (14 coefficients) to add one. "
               "Plots show H/RT and G/RT on the left axis, S/R on the right axis, vs T. "
               "The table gives Hf(298.15), S(298.15) and Cp at different temperatures.")
    mech4 = models[st.selectbox("Mechanism", list(models.keys()), key="ut_th_mech")]

    if "ut_thermo_extra" not in st.session_state:
        st.session_state["ut_thermo_extra"] = {}

    sel = st.multiselect("Species", mech4.spe, key="ut_th_sel")
    with st.expander("➕ Add a species from a NASA polynomial (CHEMKIN format)"):
        nasa_txt = st.text_area("Paste the NASA lines of one species (as in the .therm file)", height=110, key="ut_nasa_txt")
        if st.button("➕ Add NASA species", key="ut_nasa_add"):
            try:
                lines = [ln for ln in nasa_txt.splitlines() if ln.strip()]
                assert len(lines) >= 3, f"expected at least 3 lines, got {len(lines)}"
                name = lines[0][:24].strip().split()[0].lower()
                # formule cachée cols 24:44
                hidden = re.sub(r"\.", " ", lines[0][24:44])
                comp = {}
                for chunk in [hidden[x:x+5] for x in range(0, len(hidden), 5)]:
                    parts = chunk.split()
                    if parts and parts[0].isalpha():
                        comp[parts[0].lower()] = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
                # températures : derniers champs des colonnes 45:55, 55:65, 65:73
                temps = sorted(float(lines[0][c:c+10].strip().split()[-1]) for c in (45, 55, 65))
                if len(temps) == 2:
                    temps.append(temps[1])  # ou valeur par défaut
                coeffs = []
                for i, width in enumerate((75, 75, 60)):
                    ln = re.sub("e 0", "e+0", lines[i+1][:width])
                    coeffs += [float(ln[x:x+15]) for x in range(0, len(ln), 15)]
                assert len(coeffs) == 14, f"expected 14 coefficients, got {len(coeffs)}"
                th = Thermo(name, comp, temps, coeffs, comment="added via NASA polynomial")
                st.session_state["ut_thermo_extra"][name] = th
                st.success(f"Added {name} (T: {temps}).")
            except Exception as e:
                st.error(f"Could not parse NASA polynomial: {e}")

    thermo_sel = {s: mech4.therm[s] for s in sel if s in mech4.therm}
    thermo_sel.update(st.session_state["ut_thermo_extra"])
    if not thermo_sel:
        st.caption("No species selected.")
    else:
        # --- DataFrame long : T, value, property, species ---
        rows = []
        for name, th in thermo_sel.items():
            d = th.plot_data()
            g_rt = [h - s for h, s in zip(d["h/RT"], d["s/R"])]  # G/RT = H/RT - S/R
            for T, h, s, g in zip(d["T"], d["h/RT"], d["s/R"], g_rt):
                rows.append({"T": T, "value": h, "property": "H/RT", "species": name})
                rows.append({"T": T, "value": s, "property": "S/R", "species": name})
                rows.append({"T": T, "value": g, "property": "G/RT", "species": name})
        df = pd.DataFrame(rows)

        overlay = st.checkbox("Overlay all species on one chart", value=True, key="ut_th_overlay")

        # H/RT et G/RT partagent le même champ "value" (même axe gauche), S/R a son propre champ (axe droit)
        def _layer(prop, dash, data):
            d = data[data["property"] == prop]
            y_field = "value" if prop != "S/R" else "SR"
            d = d.rename(columns={"value": y_field})
            axis = (alt.Axis(title="H/RT, G/RT") if prop == "H/RT"
                    else alt.Axis(title=None) if prop == "G/RT"
                    else alt.Axis(title="S/R", titleColor="#D62728", labelColor="#D62728"))
            return alt.Chart(d).mark_line(strokeDash=dash, opacity=0.9).encode(
                x="T:Q",
                y=alt.Y(f"{y_field}:Q", axis=axis),
                color="species:N",
                strokeDash=alt.StrokeDash("property:N", legend=alt.Legend(title="property")))
        
        def _hg(data):
            # H/RT et G/RT ensemble : même champ "value" -> un seul axe (gauche)
            d = data[data["property"] != "S/R"]
            return alt.Chart(d).mark_line().encode(
                x="T:Q",
                y=alt.Y("value:Q", axis=alt.Axis(title="H/RT, G/RT")),
                color="species:N",
                strokeDash=alt.StrokeDash("property:N", legend=alt.Legend(title="property")))

        def _s(data):
            # S/R seul : champ "SR" -> axe indépendant (droite)
            d = data[data["property"] == "S/R"].rename(columns={"value": "SR"})
            return alt.Chart(d).mark_line(strokeDash=[6, 3]).encode(
                x="T:Q",
                y=alt.Y("SR:Q", axis=alt.Axis(title="S/R", orient="right",
                                              titleColor="#D62728", labelColor="#D62728")),
                color="species:N")

            
        if overlay:
            chart = alt.layer(_hg(df), _s(df)).resolve_scale(y="independent").properties(
                title="H/RT, G/RT (left axis) and S/R (right axis) vs T")
            st.altair_chart(chart, width="stretch")
        else:
            for name in thermo_sel:
                df_sp = df[df["species"] == name]
                chart_sp = alt.layer(_hg(df_sp), _s(df_sp)).resolve_scale(y="independent").properties(title=name)
                st.altair_chart(chart_sp, width="stretch")

        # --- tableau Hf298.15, S298.15, Cp ---
        custom_cp = st.checkbox("Custom Cp temperatures", key="ut_cp_custom")
        if custom_cp:
            n_cp = int(st.number_input("Number of Cp temperatures", min_value=1, max_value=20, value=5, key="ut_cp_n"))
            default_t = [298.15, 500, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000,
                         6000, 7000, 8000, 9000, 10000, 12000, 15000, 20000, 25000, 30000]
            temps_cp = []
            per_row = 5
            for start in range(0, n_cp, per_row):
                cols = st.columns(per_row)
                for j, col in enumerate(cols):
                    i = start + j
                    if i < n_cp:
                        with col:
                            temps_cp.append(st.number_input(f"T$_{{{i+1}}}$ (K)", value=default_t[i], key=f"ut_cp_t{i}"))
        else:
            temps_cp = [298.15, 500, 1000, 1500, 2000]
        tab = []
        for name, th in thermo_sel.items():
            d = th.plot_data(custom_cp_range=temps_cp)
            tab.append({"species": name,
                        "ΔHf(298.15K) [kcal/mol]": round(d["hf298"]/1000, 1),
                        "S(298.15K) [cal/mol/K]": round(d["s298"], 3)}
                       | {f"Cp({t:g}K) [cal/mol/K]": round(v, 3)
                          for t, v in zip(temps_cp, d["cp_values"])})
        st.dataframe(pd.DataFrame(tab), width="stretch")
