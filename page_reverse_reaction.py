import streamlit as st
import read_model_new_streamlit as rmn
import make_translation_streamlit as mt
import add_and_write_mechanism_streamlit as awm
from tiramisu_common import *


def page_reverse_rate():
    st.title("🔁 Reverse rate constants")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet.")
        return

    mech = st.selectbox("Mechanism", list(models.keys()), key="rr_mech")
    model = models[mech]

    # T_fit_range
    c1, c2 = st.columns(2)
    with c1:
        t_min = st.number_input("T_fit_range min (K)", value=300.0, key="rr_tmin")
    with c2:
        t_max = st.number_input("T_fit_range max (K)", value=2500.0, key="rr_tmax")

    # two species lists with <=> between
    ca, cb, cc = st.columns([4, 1, 4])
    with ca:
        side1 = st.text_input("Species list 1 (same side, comma separated)", key="rr_side1",
                              help="All species must appear on the SAME side of the reaction.")
    with cb:
        st.markdown("<h3 style='text-align:center'>⇔</h3>", unsafe_allow_html=True)
    with cc:
        side2 = st.text_input("Species list 2 (other side, comma separated)", key="rr_side2",
                              help="All species must appear on the OPPOSITE side. Empty = no constraint.")

    def parse(txt):
        return [s.strip() for s in txt.split(",") if s.strip()]

    list1, list2 = parse(side1), parse(side2)

    if st.button("🔍 Search reactions", key="rr_search"):
        if not list1:
            st.warning("Fill at least species list 1.")
        else:
            matches = []
            for r in model.rea:
                react = {s.species if hasattr(s, "species") else str(s) for s in r.species[0]}
                prod = {s.species if hasattr(s, "species") else str(s) for s in r.species[1]}
                if all(s in react for s in list1) or all(s in prod for s in list1):
                    other = prod if all(s in react for s in list1) else react
                    if all(s in other for s in list2):
                        matches.append(r)
            st.session_state["rr_matches"] = matches
            st.session_state["rr_selected"] = st.session_state.get("rr_selected", [])

    matches = st.session_state.get("rr_matches", [])
    st.write(f"{len(matches)} matching reactions")
    for i, r in enumerate(matches):
        col_txt, col_add = st.columns([6, 1])
        with col_txt:
            st.write(r.print_reaction(path='return', pr=False, max_len_name=20))
        with col_add:
            if st.button("➕", key=f"rr_add_{i}"):
                st.session_state["rr_selected"].append(r)

    st.divider()
    with st.container(border=True):
        st.markdown("**Selected reactions**")
        for r in st.session_state.get("rr_selected", []):
            st.write(r.print_reaction(path='return', pr=False, max_len_name=20))
