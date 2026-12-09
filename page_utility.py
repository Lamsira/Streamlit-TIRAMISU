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
    st.caption('Examples: `c > 3`, `"P" in mech.therm[spe].atomic_composition`, `spe.startswith("CH3")`')
    mech2 = models[st.selectbox("Mechanism", list(models.keys()), key="ut_spe_mech")]

    if "ut_conds" not in st.session_state:
        st.session_state["ut_conds"] = [{"op": "AND", "cond": ""}]

    for i, row in enumerate(st.session_state["ut_conds"]):
        c_op, c_cond, c_del = st.columns([1, 5, 1])
        with c_op:
            if i > 0:
                row["op"] = st.selectbox("Op", ["AND", "OR"], key=f"ut_op_{i}")
        with c_cond:
            row["cond"] = st.text_input("Condition (spe = current species, mech = model)",
                                        value=row["cond"], key=f"ut_cond_{i}", label_visibility="collapsed")
        with c_del:
            if st.button("🗑️", key=f"ut_del_{i}"):
                st.session_state["ut_conds"].pop(i)
                st.rerun()
    if st.button("➕ Add condition", key="ut_add"):
        st.session_state["ut_conds"].append({"op": "AND", "cond": ""})
        st.rerun()

    if st.button("🔍 Filter species", key="ut_spe_run"):
        conds = [r for r in st.session_state["ut_conds"] if r["cond"].strip()]
        matched = []
        errors = []
        for spe in mech2.spe:
            try:
                if not conds:
                    matched.append(spe)
                    continue
                result = _eval_condition(conds[0]["cond"], mech2, spe)
                for row in conds[1:]:
                    r = _eval_condition(row["cond"], mech2, spe)
                    result = (result and r) if row["op"] == "AND" else (result or r)
                if result:
                    matched.append(spe)
            except Exception as e:
                errors.append(f"`{spe}`: {e}")
        st.write(f"**{len(matched)} / {len(mech2.spe)} species match:**")
        st.write(", ".join(matched) if matched else "none")
        if errors:
            with st.expander("Evaluation errors"):
                for e in errors[:20]:
                    st.write(e)
    st.divider()

    # ---------- Partie 3 : conditions sur réactions (à venir) ----------
    st.markdown("**3. Search reactions with conditions**")
    st.caption("Coming soon.")
