import streamlit as st

def _eval_condition(cond, mech, spe):
    """Évalue une condition sur une espèce. Ex: 'c > 3' ou '\"P\" in mech.therm[spe].atomic_composition'."""
    ns = {"mech": mech, "spe": spe, "len": len}
    return bool(eval(cond, {"__builtins__": {}}, ns))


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
    st.caption('Each condition applies to `mech.therm[spe].atomic_composition`. Example: atom "c", op ">", value 3 → species with more than 3 carbons.')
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
    # ---------- Partie 3 : conditions sur réactions (à venir) ----------
    st.markdown("**3. Search reactions with conditions**")
    st.caption("Coming soon.")
