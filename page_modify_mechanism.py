# -*- coding: utf-8 -*-
import streamlit as st
import re
import read_model_new_streamlit as rmn
from tiramisu_common import *


class CustomReaction:
    """Minimal custom reaction compatible with parse_reaction / print_reaction."""
    def __init__(self, left, right, A, n, Ea):
        self.species = [list(left), list(right)]
        self.coef = [[1] * len(left), [1] * len(right)]
        self.reaction_types = []
        self._line = f"{' + '.join(left)} <=> {' + '.join(right)}   {A} {n} {Ea}"

    def print_reaction(self, return_str=False, pr=True):
        return self._line if return_str else None


def parse_reaction(r):
    """Return (reaction, A, n, Ea, supinfo_lines) from print_reaction(return_str=True)."""
    lines = str(r.print_reaction(return_str=True, pr=False)).splitlines()
    parts = lines[0].split("!", 1)[0].split()
    return " ".join(parts[:-3]), parts[-3], parts[-2], parts[-1], lines[1:]


def _add_species_to_model(model, name, nasa_txt):
    """Parse a 3-line CHEMKIN NASA polynomial and add the species to the model."""
    th = model.NASA_to_therm(nasa_txt, [300, 3000, 1000])
    model.therm[name] = th
    if name not in model.reactions[1]:
        model.reactions[1].append(name)
    model.isomer_groups = model.get_isomers()

def page_modify_mechanism():
    render_header()
    st.title("✏️ Modify mechanism")
    st.markdown(
    """
    **Modify the loaded mechanism.**
    
    Edit the mechanism compiled in the TIRAMISU tab:
    remove or add species (NASA polynomial required), remove reactions,
    or add new reactions (stoichiometry, species, A, n, Ea).
    """
    )
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return
    mech_name = st.selectbox("Mechanism", list(models.keys()), key="mm_mech")
    model = models[mech_name]
    all_species = sorted(model.spe)
    st.caption(f"{len(model.spe)} species, {len(model.rea)} reactions. "
               "Changes apply directly to the model in memory.")

    option = st.radio("What do you want to do?",
                      ["➖ Remove species", "➕ Add species",
                       "➖ Remove reactions", "➕ Add a reaction"],
                      horizontal=True, key="mm_option")

    # ---------- 1. Remove species ----------
    if option == "➖ Remove species":
        to_remove = st.multiselect("Species to remove", all_species, key="mm_rm_spe")
        if st.button("➖ Remove selected species", key="mm_rm_spe_btn"):
            if not to_remove:
                st.warning("Select at least one species.")
            else:
                removed = set(to_remove)
                kept_rea, dropped = [], 0
                for r in model.rea:
                    sp = {getattr(s, "species", str(s)) for side in r.species for s in side}
                    if sp & removed:
                        dropped += 1
                    else:
                        kept_rea.append(r)
                model.reactions[2] = kept_rea
                model.reactions[1] = [s for s in model.spe if s not in removed]
                for s in removed:
                    model.therm.pop(s, None)
                model.isomer_groups = model.get_isomers()
                st.success(f"Removed {len(removed)} species and {dropped} reactions containing them.")
                st.rerun()

    # ---------- 2. Add species ----------
    elif option == "➕ Add species":
        name = st.text_input("New species name", key="mm_add_name").strip().lower()
        nasa_txt = st.text_area("NASA polynomial (CHEMKIN lines)", key="mm_add_nasa", height=110)
        trans_txt = st.text_area("Transport data (1 CHEMKIN line, optional)", key="mm_add_trans", height=60)
        if st.button("➕ Add species", key="mm_add_btn"):
            if not name:
                st.error("Enter a species name.")
            elif not nasa_txt.strip():
                st.error("Paste the NASA polynomial (CHEMKIN lines).")
            else:
                try:
                    model.therm[name] = model.NASA_to_therm(nasa_txt, [300, 3000, 1000])  
                    if name not in model.reactions[1]:
                        model.reactions[1].append(name)  
                    model.isomer_groups = model.get_isomers()
                    if trans_txt.strip():
                        data = trans_txt.split("!")[0].split()
                        if len(data) != 7:
                            raise ValueError(f"expected 7 fields in transport line, got {len(data)}")
                        comment = trans_txt.split("!")[1].strip() if "!" in trans_txt else ""
                        model.trans[name] = rmn.Transport(
                            name, float(data[1]), float(data[2]), float(data[3]),
                            float(data[4]), float(data[5]), float(data[6]), comment)
                    elif hasattr(model, "trans"):
                        model.create_transport(name)  
                    st.success(f"Species '{name}' added/updated.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not add species: {e}")


    # ---------- 3. Remove reactions (same selection as the reverse page) ----------
    elif option == "➖ Remove reactions":
        ca, cb, cc = st.columns([4, 1, 4])
        with ca:
            list1 = st.multiselect("Species list 1 (same side)", all_species, key="mm_side1")
        with cb:
            st.markdown("<h3 style='text-align:center'>⇔</h3>", unsafe_allow_html=True)
        with cc:
            list2 = st.multiselect("Species list 2 (other side)", all_species, key="mm_side2")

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
            reac, A, n, Ea, supinfo = parse_reaction(r)
            cols = st.columns([6, 2, 1, 2, 1])
            with cols[0]: st.write(reac)
            with cols[1]: st.write(A)
            with cols[2]: st.write(n)
            with cols[3]: st.write(Ea)
            with cols[4]:
                if st.button("➖", key=f"mm_rm_rea_{i}"):
                    model.reactions[2].remove(r)
                    st.rerun()
            for line in supinfo:
                st.caption(line)

    # ---------- 4. Add a reaction (species chosen from the mechanism, no NASA needed) ----------
    else:
        sizes = {"a=b": (1, 1), "a+b=c": (2, 1), "a=c+d": (1, 2), "a+b=c+d": (2, 2),
                 "a+b+c=d": (3, 1), "a+b=c+d+e": (2, 3), "a+b+c=d+e": (3, 2),
                 "a+b+c=d+e+f": (3, 3)}
        size = st.selectbox("Size", list(sizes.keys()), key="mm_size")
        nl, nr = sizes[size]

        left = []
        for i, c in enumerate(st.columns(nl)):
            with c:
                left.append(st.selectbox(f"Reactant {i+1}", all_species, key=f"mm_l{i}"))
        right = []
        for i, c in enumerate(st.columns(nr)):
            with c:
                right.append(st.selectbox(f"Product {i+1}", all_species, key=f"mm_r{i}"))

        st.caption(f"{' + '.join(left)} <=> {' + '.join(right)}")
        cA, cn, cEa = st.columns(3)
        with cA:
            cr_A = st.text_input("A", value="1.0e13", key="mm_A")
        with cn:
            cr_n = st.text_input("n", value="0.0", key="mm_n")
        with cEa:
            cr_Ea = st.text_input("Ea (cal/mol)", value="10000", key="mm_Ea")

        if st.button("➕ Add reaction", key="mm_add_rea"):
            try:
                float(cr_A); float(cr_n); float(cr_Ea)
            except ValueError:
                st.error("A, n and Ea must be numbers.")
            else:
                r = CustomReaction(left, right, cr_A, cr_n, cr_Ea)
                if any(r == x for x in model.rea):
                    st.warning("This reaction already exists in the mechanism.")
                else:
                    model.reactions[2].append(r)
                    st.success(f"Added reaction {' + '.join(left)} <=> {' + '.join(right)}.")
                    st.rerun()
