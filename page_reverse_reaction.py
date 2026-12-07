import streamlit as st
import read_model_new_streamlit as rmn
import make_translation_streamlit as mt
import add_and_write_mechanism_streamlit as awm
from tiramisu_common import *
import altair as alt
import numpy as np
import pandas as pd
from scipy.interpolate import interp1d
from scipy.optimize import curve_fit

def calc_krev(size, shared_T, k1, Kp):
    R = 8.31446261815324
    if size in ([1, 2], [2, 3]):
        return (k1 / Kp) * ((R * 1e1) * shared_T)
    elif size in ([2, 1], [3, 2]):
        return (k1 / Kp) * (1 / ((R * 1e1) * shared_T))
    elif size in ([1, 1], [2, 2], [3, 3]):
        return k1 / Kp
    raise Exception(f"size {size} not supported")

def lnk_calc(T, A, b, E):
    R = 1.987
    return np.log(A * (T ** b) * np.exp(-E / (R * T)))

def compute_reverse(model, r, t_min, t_max, mods=None, nasa=None):
    from scipy.interpolate import interp1d
    from scipy.optimize import curve_fit
    R = 1.987
    _, A, n, Ea, _ = parse_reaction(r)
    if mods and "A" in mods:  # "Modify rate constant" prioritaire
        A, n, Ea = float(mods["A"]), float(mods["n"]), float(mods["Ea"])
    else:
        A, n, Ea = float(A), float(n), float(Ea)

    reactants = [str(s).lower() for s in r.species[0]]
    products = [str(s).lower() for s in r.species[1]]
    base_temp = [300, 3000, 1000]

    def therm_of(sp):
        if nasa and nasa.get("species", "").lower() == sp and nasa.get("poly"):
            return model.NASA_to_therm(nasa["poly"], base_temp)
        return model.therm[sp]

    rG = [interp1d(*[d for d in [t.plot_data()["T"], t.plot_data()["g"]]])(np.linspace(t_min, t_max, 500))
          for t in (therm_of(x) for x in reactants)]
    pG = [interp1d(t_.plot_data()["T"], t_.plot_data()["g"])(np.linspace(t_min, t_max, 500))
          for t_ in (therm_of(x) for x in products)]
    shared_T = np.linspace(t_min, t_max, 500)
    k1 = A * shared_T ** n * np.exp(-Ea / (R * shared_T))
    ΔrG = sum(pG) - sum(rG)
    Kp = np.exp(-ΔrG / (R * shared_T))
    krev = calc_krev([len(reactants), len(products)], shared_T, k1, Kp)
    lnkrev = np.log(krev)

    best = None
    for p0 in ([1e13, 0, 10000], [1e10, 1, 50000], [1e15, -1, 5000], [1e8, 2, 80000], [1, 1, 1000]):
        try:
            popt, _ = curve_fit(lnk_calc, shared_T, lnkrev, p0=p0, maxfev=100000)
            k_fit = np.exp(lnk_calc(shared_T, *popt))
            err = np.sqrt(np.sum((krev - k_fit) ** 2) / len(k_fit)) / np.mean(krev)
            if best is None or err < best[0]:
                best = (err, popt)
        except Exception:
            continue
    err, (A_f, n_f, Ea_f) = best
    return shared_T, krev, A_f, n_f, Ea_f, err

def parse_reaction(r):
    """Return (reaction, A, n, Ea, supinfo_lines) from print_reaction(return_str=True)."""
    lines = str(r.print_reaction(return_str=True)).splitlines()
    parts = lines[0].split("!", 1)[0].split()
    return " ".join(parts[:-3]), parts[-3], parts[-2], parts[-1], lines[1:]

def parse_plog_lines(supinfo):
    """Extract (P, A, n, Ea) tuples from PLOG lines in supinfo."""
    entries = []
    for line in supinfo:
        if "plog" in line.lower() and "/" in line:
            nums = line.split("/")[1].split()
            if len(nums) >= 4:
                entries.append(tuple(float(x) for x in nums[:4]))
    return entries
    
def _reaction_table(reactions, key_prefix):
    cols = st.columns([6, 2, 1, 2, 1])
    for c, title in zip(cols, ["**Reaction**", "**A**", "**n**", "**Ea**", ""]):
        with c:
            st.markdown(title)
    for i, r in enumerate(reactions):
        reac, A, n, Ea, supinfo = parse_reaction(r)
        cols = st.columns([6, 2, 1, 2, 1])
        with cols[0]:
            st.write(reac)
        with cols[1]:
            st.write(A)
        with cols[2]:
            st.write(n)
        with cols[3]:
            st.write(Ea)
        with cols[4]:
            if st.button("➕", key=f"{key_prefix}_{i}"):
                st.session_state.setdefault("rr_selected", []).append(r)
        for line in supinfo:  # supinfo lines, unformatted, below the row
            st.caption(line)

def _selected_container(i, r, reac_key, all_species, model, t_min, t_max):
    reac, A, n, Ea, supinfo = parse_reaction(r)
    with st.container(border=True):
        cols = st.columns([6, 2, 1, 2, 1])
        with cols[0]: st.write(reac)
        with cols[1]: st.write(A)
        with cols[2]: st.write(n)
        with cols[3]: st.write(Ea)
        with cols[4]:
            if st.button("➖", key=f"rr_del_{i}"):
                st.session_state["rr_selected"].pop(i)
                st.session_state.get("rr_mods", {}).pop(reac_key, None)
                st.session_state.get("rr_nasa", {}).pop(reac_key, None)
                st.rerun()
        for line in supinfo:
            st.caption(line)

        # --- Modify rate constant ---
        if st.checkbox("Modify rate constant", key=f"rr_mod_chk_{i}"):
            mods = st.session_state.setdefault("rr_mods", {}).setdefault(reac_key, {})
            cA, cn, cEa = st.columns(3)
            with cA:
                mods["A"] = st.text_input("A", value=str(A), key=f"rr_A_{i}")
            with cn:
                mods["n"] = st.text_input("n", value=str(n), key=f"rr_n_{i}")
            with cEa:
                mods["Ea"] = st.text_input("Ea", value=str(Ea), key=f"rr_Ea_{i}")
            # PLOG: editable values, pressure kept as label only
            plog_entries = parse_plog_lines(supinfo) if "plog" in str(r.reaction_types).lower() else []
            if plog_entries:
                st.caption("PLOG entries (P fixed):")
                for j, (P, A_p, n_p, Ea_p) in enumerate(plog_entries):
                    mods.setdefault("plog", {})
                    c1, c2, c3, c4 = st.columns(4)
                    with c1:
                        st.caption(f"P = {P}")
                    with c2:
                        mods["plog"][j] = {"P": P,
                                           "A": st.text_input("A", value=f'{A_p:.3e}', key=f"rr_pA_{i}_{j}")}
                    with c3:
                        mods["plog"][j]["n"] = st.text_input("n", value=str(n_p), key=f"rr_pn_{i}_{j}")
                    with c4:
                        mods["plog"][j]["Ea"] = st.text_input("Ea", value=str(Ea_p), key=f"rr_pEa_{i}_{j}")

        # --- Use other NASA polynomials ---
        if st.checkbox("Use other NASA polynomials", key=f"rr_nasa_chk_{i}"):
            nasa = st.session_state.setdefault("rr_nasa", {}).setdefault(reac_key, {})
            cs, cp = st.columns([1, 2])
            with cs:
                nasa["species"] = st.selectbox("Species", all_species, key=f"rr_nasa_sp_{i}")
            with cp:
                nasa["poly"] = st.text_area("NASA polynomial (paste)", key=f"rr_nasa_poly_{i}")
            st.caption(f"{nasa['species']} : {nasa['poly']}")

        if st.button("🧮 Compute reverse rate constant", key=f"rr_compute_{i}"):
            mods = st.session_state.get("rr_mods", {}).get(reac_key) if st.session_state.get(f"rr_mod_chk_{i}") else None
            nasa = st.session_state.get("rr_nasa", {}).get(reac_key) if st.session_state.get(f"rr_nasa_chk_{i}") else None
            shared_T, krev, A_f, n_f, Ea_f, err = compute_reverse(model, r, t_min, t_max, mods, nasa)
            st.session_state.setdefault("rr_results", {})[reac_key] = (A_f, n_f, Ea_f, err)
            st.line_chart(pd.DataFrame({"k_rev": krev, "fit": np.exp(lnk_calc(shared_T, A_f, n_f, Ea_f))}, index=shared_T))
            st.success(f"A = {A_f:.4e}, n = {n_f:.4f}, Ea = {Ea_f/1000:.2f} kcal/mol — erreur relative : {err:.2%}")
                
def page_reverse_rate():
    st.title("🔁 Reverse rate constants")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    mech = st.selectbox("Mechanism", list(models.keys()), key="rr_mech")
    model = models[mech]
    all_species = sorted(model.spe)

    # T_fit_range
    c1, c2 = st.columns(2)
    with c1:
        t_min = st.number_input("T_fit_range min (K)", value=300.0, key="rr_tmin")
    with c2:
        t_max = st.number_input("T_fit_range max (K)", value=2500.0, key="rr_tmax")

    # two species lists with <=> between (st.pills: no "Select all")
    ca, cb, cc = st.columns([4, 1, 4])
    with ca:
        list1 = st.multiselect("Species list 1 (same side)", all_species, key="rr_side1")
    with cb:
        st.markdown("<h3 style='text-align:center'>⇔</h3>", unsafe_allow_html=True)
    with cc:
        list2 = st.multiselect("Species list 2 (other side)", all_species, key="rr_side2")
                        

    # matching reactions, refreshed on every widget change (no search button)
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
            _reaction_table(matches, "rr_add")

    st.divider()
    selected = st.session_state.get("rr_selected", [])
    if not selected:
        with st.container(border=True):
            st.markdown("**Selected reactions**")
            st.caption("No reaction selected yet.")
    else:
        st.markdown("**Selected reactions**")
        for i, r in enumerate(list(selected)):
            reac_key = parse_reaction(r)[0]  # string de la réaction comme clé stable
            _selected_container(i, r, reac_key, all_species, model, t_min, t_max)
    if st.button("🗑️ Clear selection", key="rr_clear"):
        st.session_state["rr_selected"] = []
