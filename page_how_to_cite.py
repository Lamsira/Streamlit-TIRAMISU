# -*- coding: utf-8 -*-
import streamlit as st
from tiramisu_common import *
BIB_ARTICLE = """@article{fages2025tiramisu,
  author  = {Fages, Timothée and Veillet, Roméo and Fournet, René and Sirjean, Baptiste and Glaude, Pierre-Alexandre},
  title   = {An automatic merging method for large kinetic mechanisms: Application to a surrogate fuel combustion model},
  journal = {Chemical Engineering Science},
  volume  = {302},
  pages   = {120870},
  year    = {2025},
  doi     = {10.1016/j.ces.2024.120870}
}"""

def page_how_to_cite():
    render_header()
    st.title("📖 How to cite")
    st.caption("If you use this application or mechanisms produced with it in your work, "
               "please cite the references below.")

    st.markdown("### 1. Citing TIRAMISU")
    st.write("Fages, T., Veillet, R., Fournet, R., Sirjean, B., Glaude, P.-A., "
             "*An automatic merging method for large kinetic mechanisms: Application to a surrogate fuel combustion model*, "
             "Chemical Engineering Science, 302, 120870 (2025). "
             "https://doi.org/10.1016/j.ces.2024.120870")
    st.markdown("**BibTeX:**")
    st.code(BIB_ARTICLE, language="bibtex")

