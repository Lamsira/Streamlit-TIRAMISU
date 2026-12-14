import streamlit as st
import read_model_new_streamlit as rmn
import make_translation_streamlit as mt
import add_and_write_mechanism_streamlit as awm


def page_generate_transport():
    st.title("🚚 Generate transport data")
    st.caption("""Generates Lennard-Jones parameters (Wang & Frenklach 1994 estimation) for species missing transport data.  
               ⚠️ For light molecules (H2, H, CH4...) this estimation is very approximate;  
               prefer known transport data at least for the core reactions.
               
                *Ref: Transport properties of PAH: H. Wang, M. Frenklach,
                « Transport properties of polycyclic aromatic hydrocarbons for flame modeling »,
                Combust. Flame 96 (1994) 163-170.  
                [DOI : 10.1016/0010-2180(94)90167-8](https://doi.org/10.1016/0010-2180(94)90167-8)*
            """)
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    model = models[st.selectbox("Mechanism", list(models.keys()), key="gt_mech")]
    trans = getattr(model, "trans", None) or {}
    missing = [s for s in model.spe if s not in trans]

    st.markdown(f"**{len(model.spe)} species**, **{len(model.spe) - len(missing)} with transport**, **{len(missing)} missing**")
    if missing:
        with st.expander("Missing species"):
            st.write(", ".join(missing))

    scope = st.radio("Generate for:", ["Only missing species", "All species (overwrite)"], key="gt_scope")
    if st.button("⚙️ Generate transport data", key="gt_run"):
        targets = model.spe if scope.startswith("All") else missing
        if not targets:
            st.info("Nothing to generate: all species already have transport data.")
            return
        if not hasattr(model, "trans") or model.trans is None:
            model.trans = {}
        progress = st.progress(0)
        for i, spe in enumerate(targets):
            model.create_transport(spe)
            progress.progress((i + 1) / len(targets))
        st.success(f"Transport data generated for {len(targets)} species.")
        st.rerun()
