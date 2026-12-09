import streamlit as st
import re
def _iso_comp(iso):
    # "c1h2o1" -> {"c": 1, "h": 2, "o": 1}
    return {a: int(n) if n else 1 for a, n in re.findall(r"([a-z]+)(\d*)", str(iso))}

def page_utility():
    st.title("🛠️ Utility")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    # ---------- Partie 1 : isomères ----------
    st.markdown("**1. List isomers of a chemical formula**")
    mech1 = models[st.selectbox("Mechanism", list(models.keys()), key="ut_iso_mech")]
    formula = st.text_input("Chemical formula (e.g. C4H10, C6H6)", key="ut_formula")
    if st.button("🔍 List isomers", key="ut_iso_run"):
        try:
            isomers = mech1.isomers(formula)
            st.write(f"**{len(isomers)} isomer(s) of {formula}:**")
            st.write(", ".join(isomers) if isomers else "none found")
        except Exception as e:
            st.error(f"isomers() failed: {e}")
    st.divider()

    # ---------- Partie 2 : conditions sur espèces ----------
    st.markdown("**2. Search species with conditions**")
    st.caption("Each condition applies to each species' atomic composition dictionary. Example: atom 'c', op '>', value 3 → species with more than 3 carbons.")
    mech2 = models[st.selectbox("Mechanism", list(models.keys()), key="ut_spe_mech")]

    if "ut_conds" not in st.session_state:
        st.session_state["ut_conds"] = [{"op": "AND", "atom": "c", "cmp": ">", "val": 3}]
        
    for row in st.session_state["ut_conds"]:
        row.setdefault("atom", "c")
        row.setdefault("cmp", ">")
        row.setdefault("val", 0)
        row.setdefault("op", "AND")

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
            with cols[2]:
                row["rtype"] = st.text_input("Reaction type", value=row.get("rtype", ""), key=f"ur_rtype_{i}", label_visibility="collapsed")
            with cols[4]:
                row["mode"] = st.selectbox("Mode", ["in", "not in"], key=f"ur_mode_{i}", label_visibility="collapsed")
        with cols[6]:
            if st.button("🗑️", key=f"ur_del_{i}"):
                st.session_state["ut_rconds"].pop(i)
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
    # ---------- Partie 3 : conditions sur réactions (à venir) ----------
    st.divider()
    st.markdown("**3. Search reactions with conditions**")
    st.caption("Species conditions act on reactants / products sides. Atom conditions act on the whole reaction's atomic composition).")
    mech3 = models[st.selectbox("Mechanism", list(models.keys()), key="ut_rea_mech")]

    if "ut_rconds" not in st.session_state:
        st.session_state["ut_rconds"] = [{"op": "AND", "kind": "species", "spe": "", "side": "both", "mode": "in",
                                           "atom": "c", "cmp": ">", "val": 0}]
    for row in st.session_state["ut_rconds"]:
        row.setdefault("op", "AND"); row.setdefault("kind", "species")
        row.setdefault("spe", ""); row.setdefault("side", "both"); row.setdefault("mode", "in")
        row.setdefault("atom", "c"); row.setdefault("cmp", ">"); row.setdefault("val", 0)

    for i, row in enumerate(st.session_state["ut_rconds"]):
        cols = st.columns([1, 1, 2, 1, 1, 1, 1])
        with cols[0]:
            if i > 0:
                row["op"] = st.selectbox("Op", ["AND", "OR"], key=f"ur_op_{i}")
        with cols[1]:
            row["kind"] = st.selectbox("Type", ["species", "atom"], key=f"ur_kind_{i}", label_visibility="collapsed")
        if row["kind"] == "species":
            with cols[2]:
                row["spe"] = st.text_input("Species", value=row["spe"], key=f"ur_spe_{i}", label_visibility="collapsed")
            with cols[3]:
                row["side"] = st.selectbox("Side", ["reactants", "products", "both"], key=f"ur_side_{i}", label_visibility="collapsed")
            with cols[4]:
                row["mode"] = st.selectbox("Mode", ["in", "not in"], key=f"ur_mode_{i}", label_visibility="collapsed")
        else:
            with cols[2]:
                row["atom"] = st.text_input("Atom", value=row["atom"], key=f"ur_atom_{i}", label_visibility="collapsed").lower()
            with cols[3]:
                row["cmp"] = st.selectbox("Cmp", [">", ">=", "<", "<=", "==", "!=", "in", "not in"], key=f"ur_cmp_{i}", label_visibility="collapsed")
            with cols[4]:
                if row["cmp"] in ("in", "not in"):
                    st.write("—")
                else:
                    row["val"] = st.number_input("Val", value=row["val"], key=f"ur_val_{i}", label_visibility="collapsed")
        with cols[6]:
            if st.button("🗑️", key=f"ur_del_{i}"):
                st.session_state["ut_rconds"].pop(i)
                st.rerun()
    if st.button("➕ Add condition", key="ur_add"):
        st.session_state["ut_rconds"].append({"op": "AND", "kind": "species", "spe": "", "side": "both", "mode": "in",
                                               "atom": "c", "cmp": ">", "val": 0})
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
        comp = _iso_comp(rea.iso)
        if row["cmp"] == "in":
            return row["atom"] in comp
        if row["cmp"] == "not in":
            return row["atom"] not in comp
        n = comp.get(row["atom"], 0)
        return {">": n > row["val"], ">=": n >= row["val"], "<": n < row["val"],
                "<=": n <= row["val"], "==": n == row["val"], "!=": n != row["val"]}[row["cmp"]]

    if st.button("🔍 Filter reactions", key="ur_run"):
        conds = st.session_state["ut_rconds"]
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
