# -*- coding: utf-8 -*-
import streamlit as st


BIB_ARTICLE = """@article{fages2026tiramisu,
  author  = {Fages, Timothée and Veillet, Roméo and Fournet, René and Sirjean, Baptiste and Glaude, Pierre-Alexandre},
  title   = {An automatic merging method for large kinetic mechanisms: application to a surrogate fuel combustion model},
  journal = {<journal TBD>},
  year    = {2026},
  note    = {Université de Lorraine, CNRS, LRGP, Nancy, France}
}"""

def page_how_to_cite():
    st.title("📖 How to cite")
    st.caption("If you use this application or mechanisms produced with it in your work, "
               "please cite the references below.")

    st.markdown("### 1. Citing TIRAMISU")
    st.write("Fages, T., Veillet, R., Fournet, R., Sirjean, B., Glaude, P.-A., "
             "*An automatic merging method for large kinetic mechanisms: application to a surrogate fuel combustion model*, "
             "Université de Lorraine, CNRS, LRGP, Nancy, France (2026).")
    st.write("Code: [gitlab.univ-lorraine.fr/fages1/lrgp-tiramisu](https://gitlab.univ-lorraine.fr/fages1/lrgp-tiramisu)")
    st.markdown("**BibTeX:**")
    st.code(BIB_ARTICLE, language="bibtex")

