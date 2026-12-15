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
    st.title("🛠️ Modify mechanism")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return
    mech_name = st.selectbox("Mechanism", list(models.keys()), key="mm_mech")
    model = models[mech_name]
    st.caption(f"{len(model.spe)} species, {len(model.rea)} reactions. "
               "Changes apply directly to the model in memory.")

    option = st.radio("What do you want to do?",
                      ["➖ Remove species", "➕ Add species",
                       "➖ Remove reactions", "➕ Add a reaction"],
                      horizontal=True, key="mm_option")

    # ---------- 1. Remove species ----------
    if option == "➖ Remove species":
        to_remove = st.multiselect("Species to remove", sorted(model.spe), key="mm_rm_spe")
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
        nasa_txt = st.text_area("NASA polynomial (3 CHEMKIN lines)", key="mm_add_nasa", height=110)
        if st.button("➕ Add species", key="mm_add_btn"):
            if not name:
                st.error("Enter a species name.")
            elif name in model.therm:
                st.error(f"'{name}' already exists in the mechanism.")
            elif not nasa_txt.strip():
                st.error("Paste the NASA polynomial (3 CHEMKIN lines).")
            else:
                try:
                    _add_species_to_model(model, name, nasa_txt)
                except Exception as e:
                    st.error(f"Could not parse NASA polynomial: {e}")
                else:
                    st.success(f"Added species '{name}'.")
                    st.rerun()

    # ---------- 3. Remove reactions ----------
    elif option == "➖ Remove reactions":
        st.caption(f"{len(model.rea)} reactions in the mechanism:")
        for i, r in enumerate(list(model.rea)):
            reac, A, n, Ea, supinfo = parse_reaction(r)
            cols = st.columns([6, 2, 1, 2, 1])
            with cols[0]: st.write(reac)
            with cols[1]: st.write(A)
            with cols[2]: st.write(n)
            with cols[3]: st.write(Ea)
            with cols[4]:
                if st.button("➖", key=f"mm_rm_rea_{i}"):
                    model.reactions[2].pop(i)
                    st.rerun()
            for line in supinfo:
                st.caption(line)

    # ---------- 4. Add a reaction (same UI as the reverse page custom reaction) ----------
    else:
        sizes = {"a=b": (1, 1), "a+b=c": (2, 1), "a=c+d": (1, 2), "a+b=c+d": (2, 2),
                 "a+b+c=d": (3, 1), "a+b=c+d+e": (2, 3), "a+b+c=d+e": (3, 2),
                 "a+b+c=d+e+f": (3, 3)}
        size = st.selectbox("Size", list(sizes.keys()), key="mm_size")
        nl, nr = sizes[size]
        letters = [chr(ord("a") + k) for k in range(nl + nr)]
        left, right = letters[:nl], letters[nl:]
        st.caption(f"{' + '.join(left)} <=> {' + '.join(right)}")
        cA, cn, cEa = st.columns(3)
        with cA:
            cr_A = st.text_input("A", value="1.0e13", key="mm_A")
        with cn:
            cr_n = st.text_input("n", value="0.0", key="mm_n")
        with cEa:
            cr_Ea = st.text_input("Ea (cal/mol)", value="10000", key="mm_Ea")
        st.caption("NASA polynomials (3 CHEMKIN lines per species, mandatory):")
        nasa_txt = {sp: st.text_area(f"NASA — {sp}", key=f"mm_nasa_{sp}", height=80)
                    for sp in letters}
        if st.button("➕ Add reaction", key="mm_add_rea"):
            if any(not t.strip() for t in nasa_txt.values()):
                st.error("Provide a NASA polynomial for every species of the reaction.")
            else:
                try:
                    float(cr_A); float(cr_n); float(cr_Ea)
                except ValueError:
                    st.error("A, n and Ea must be numbers.")
                else:
                    try:
                        r = CustomReaction(left, right, cr_A, cr_n, cr_Ea)
                        model.reactions[2].append(r)
                        for sp, txt in nasa_txt.items():
                            _add_species_to_model(model, sp, txt)
                    except Exception as e:
                        st.error(f"Could not add the reaction: {e}")
                    else:
                        st.success(f"Added reaction {' + '.join(left)} <=> {' + '.join(right)}.")
                        st.rerun()
