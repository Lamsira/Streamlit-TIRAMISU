import streamlit as st
import read_model_new_streamlit as rmn
import make_translation_streamlit as mt
import add_and_write_mechanism_streamlit as awm
from tiramisu_common import *

def format_reaction(r):
    lines = str(r.print_reaction(return_str=True)).splitlines()
    if lines and "!" in lines[0]:
        lines[0] = lines[0].split("!", 1)[0]
    return "\n".join(lines)

def page_reverse_rate():
    st.title("🔁 Reverse rate constants")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet.")
        return

    mech = st.selectbox("Mechanism", list(models.keys()), key="rr_mech")
    model = models[mech]
    all_species = sorted(model.spe)

    c1, c2 = st.columns(2)
    with c1:
        t_min = st.number_input("T_fit_range min (K)", value=300.0, key="rr_tmin")
    with c2:
        t_max = st.number_input("T_fit_range max (K)", value=2500.0, key="rr_tmax")

    ca, cb, cc = st.columns([4, 1, 4])
    with ca:
        list1 = st.multiselect("Species list 1 (same side)", all_species, key="rr_side1")
    with cb:
        st.markdown("<h3 style='text-align:center'>⇔</h3>", unsafe_allow_html=True)
    with cc:
        list2 = st.multiselect("Species list 2 (other side)", all_species, key="rr_side2")

    # results container, refreshed on every widget change (no search button)
    with st.container(border=True):
        st.markdown("**Matching reactions**")
        if not list1:
            st.caption("Select at least one species in list 1.")
            matches = []
        else:
            matches = []
            for r in model.rea:
                react = {getattr(s, "species", str(s)) for s in r.species[0]}
                prod = {getattr(s, "species", str(s)) for s in r.species[1]}
                if all(s in react for s in list1):
                    other = prod
                elif all(s in prod for s in list1):
                    other = react
                else:
                    continue
                if all(s in other for s in list2):
                    matches.append(r)
            st.caption(f"{len(matches)} matching reactions")
            for i, r in enumerate(matches):
                col_txt, col_add = st.columns([12, 1])
                with col_txt:
                    st.code(format_reaction(r), language="text")
                with col_add:
                    if st.button("➕", key=f"rr_add_{i}"):
                        st.session_state.setdefault("rr_selected", []).append(r)

    st.divider()
    with st.container(border=True):
        st.markdown("**Selected reactions**")
        selected = st.session_state.get("rr_selected", [])
        if not selected:
            st.caption("No reaction selected yet.")
        for r in selected:
            st.write(r.print_reaction(path='return', pr=False, max_len_name=20))
