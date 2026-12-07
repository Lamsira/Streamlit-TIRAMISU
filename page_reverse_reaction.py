import streamlit as st
import read_model_new_streamlit as rmn
import make_translation_streamlit as mt
import add_and_write_mechanism_streamlit as awm
from tiramisu_common import *


def page_reverse_rate():
    st.title("🔁 Reverse rate constants")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    mech_name = st.selectbox("Mechanism", list(models.keys()), key="rr_mech")
    model = models[mech_name]

    col_t1, col_t2 = st.columns(2)
    with col_t1:
        st.number_input("T_fit_range min (K)", value=300.0, key="rr_tmin")
    with col_t2:
        st.number_input("T_fit_range max (K)", value=2500.0, key="rr_tmax")

    species = [str(s) for s in model.spe]
    col_l, col_arrow, col_r = st.columns([3, 1, 3])
    with col_l:
        side1 = st.multiselect("Species — side 1", species, key="rr_side1")
    with col_arrow:
        st.markdown("<h3 style='text-align:center'>⇄</h3>", unsafe_allow_html=True)
    with col_r:
        side2 = st.multiselect("Species — side 2", species, key="rr_side2")

    def side_of(rea):
        return (set(str(x) for x in rea.species[0]), set(str(x) for x in rea.species[1]))

    def matches(rea):
        reac, prod = side_of(rea)
        if not side1:
            return False
        if not side2:
            # all of side1 on the SAME side (reactants or products)
            return all(s in reac for s in side1) or all(s in prod for s in side1)
        # side1 anywhere, side2 on the OPPOSITE side
        return (any(s in reac for s in side1) and any(s in prod for s in side2)) or \
               (any(s in prod for s in side1) and any(s in reac for s in side2))

    found = [r for r in model.rea if matches(r)]

    with st.container(border=True):
        st.markdown(f"**Matching reactions: {len(found)}**")
        if found:
            labels = {f"{r.identifier or i}: {r}": i for i, r in enumerate(found)}
            sel = st.selectbox("Reaction", list(labels.keys()), key="rr_pick")
            if st.button("➕ add", key="rr_add"):
                st.session_state.setdefault("rr_selected", []).append(found[labels[sel]])
        else:
            st.caption("No reaction matches.")

    with st.container(border=True):
        st.markdown("**Selected reactions**")
        for r in st.session_state.get("rr_selected", []):
            st.write(r)
