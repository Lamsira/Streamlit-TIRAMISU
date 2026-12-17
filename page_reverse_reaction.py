# -*- coding: utf-8 -*-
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
import re

def calc_krev(size, shared_T, k1, Kp):
    R = 8.31446261815324 * 1e1  
    dnu = size[1] - size[0]
    return (k1 / Kp) * (R * shared_T) ** dnu

def lnk_calc(T, A, b, E):
    R = 1.987
    with np.errstate(invalid="ignore"):
        return np.log(A * (T ** b) * np.exp(-E / (R * T)))

def _fit_krev(shared_T, krev, two_param=False):
    R = 1.987
    if not np.all(np.isfinite(krev)) or np.any(krev <= 0):
        return None
    lnkrev = np.log(krev)
    if two_param:
        def lnk2(T, A, E):
            return np.log(A) - E / (R * T)
        best = None
        for p0 in ([1e13, 10000], [1e10, 50000], [1e15, 5000], [1e8, 80000], [1, 1000]):
            try:
                popt, _ = curve_fit(lnk2, shared_T, lnkrev, p0=p0, maxfev=100000)
                k_fit = np.exp(lnk2(shared_T, *popt))
                err = np.sqrt(np.sum((krev - k_fit) ** 2) / len(k_fit)) / np.mean(krev)
                if best is None or err < best[0]:
                    best = (err, popt)
            except Exception:
                continue
        if best is None:
            return None
        err, (A_f, Ea_f) = best
        return np.exp(lnk2(shared_T, A_f, Ea_f)), A_f, 0.0, Ea_f, err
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
    if best is None:
        return None
    err, (A_f, n_f, Ea_f) = best
    return np.exp(lnk_calc(shared_T, A_f, n_f, Ea_f)), A_f, n_f, Ea_f, err


class CustomReaction:
    """Minimal custom reaction compatible with parse_reaction / compute_reverse."""
    def __init__(self, left, right, A, n, Ea):
        self.species = [list(left), list(right)]
        self.coef = [[1] * len(left), [1] * len(right)]
        self.reaction_types = []
        self._line = f"{' + '.join(left)}={' + '.join(right)}   {A} {n} {Ea}"

    def print_reaction(self, return_str=False, pr=True):
        return self._line if return_str else None


class MiniModel:
    """Minimal model for custom reactions: compute_reverse only uses .therm and .NASA_to_therm."""
    def __init__(self, therm=None):
        self.therm = therm if therm is not None else {}

    def NASA_to_therm(self, NASA, base_temp):
        return rmn.Model.NASA_to_therm(self, NASA, base_temp)

def compute_reverse(model, r, t_min, t_max, mods=None, nasa=None, two_param=False):
    R = 1.987
    _, A, n, Ea, supinfo = parse_reaction(r)

    reactants = [getattr(s, "species", str(s)).lower() for s, c in zip(r.species[0], r.coef[0]) for _ in range(int(c))]
    products  = [getattr(s, "species", str(s)).lower() for s, c in zip(r.species[1], r.coef[1]) for _ in range(int(c))]
    base_temp = [300, 3000, 1000]

    def therm_of(sp):
        if nasa and isinstance(nasa, dict):
            if nasa.get("species", "").lower() == sp and nasa.get("poly"):
                return model.NASA_to_therm(nasa["poly"], base_temp)
            if nasa.get(sp):
                return model.NASA_to_therm(nasa[sp], base_temp)
        return model.therm[sp]

    shared_T = np.linspace(t_min, t_max, 500)
    rG = [interp1d((d := therm_of(x).plot_data())["T"], d["g"], kind="linear", fill_value="extrapolate")(shared_T) for x in reactants]
    pG = [interp1d((d := therm_of(x).plot_data())["T"], d["g"], kind="linear", fill_value="extrapolate")(shared_T) for x in products]
    ΔrG = sum(pG) - sum(rG)
    Kp = np.exp(-ΔrG / (R * shared_T))
    size = [len(reactants), len(products)]

    plog_entries = parse_plog_lines(supinfo) if "plog" in str(r.reaction_types).lower() else []
    if plog_entries:
        from collections import defaultdict
        base_A, base_n, base_Ea = float(A), float(n), float(Ea)
        if mods and "A" in mods:
            base_A, base_n, base_Ea = float(mods["A"]), float(mods["n"]), float(mods["Ea"])

        plog_vals = []
        for j, (P, A_p, n_p, Ea_p) in enumerate(plog_entries):
            if mods and "plog" in mods and j in mods["plog"]:
                m = mods["plog"][j]
                A_p, n_p, Ea_p = float(m["A"]), float(m["n"]), float(m["Ea"])
            plog_vals.append((P, A_p, n_p, Ea_p))
        groups = defaultdict(list)
        for P, A_p, n_p, Ea_p in plog_vals:
            groups[P].append((A_p, n_p, Ea_p))

        entries = [(float("inf"), [(base_A, base_n, base_Ea)])] + list(groups.items())
        results = []
        for P, vals in entries:
            k1 = sum(A_p * shared_T ** n_p * np.exp(-Ea_p / (R * shared_T))
                     for A_p, n_p, Ea_p in vals)
            krev = calc_krev(size, shared_T, k1, Kp)
            k_fit, A_f, n_f, Ea_f, err = _fit_krev(shared_T, krev, two_param=two_param)
            if fit is None:
                results.append({"P": P, "krev": krev, "k_fwd": k1, "k_fit": None,
                                "A": None, "n": None, "Ea": None, "err": None, "fit_failed": True})
            else:
                k_fit, A_f, n_f, Ea_f, err = fit
                results.append({"P": P, "krev": krev, "k_fwd": k1, "k_fit": k_fit,
                                "A": A_f, "n": n_f, "Ea": Ea_f, "err": err, "fit_failed": False})
        return shared_T, results

    if mods and "A" in mods:
        A, n, Ea = float(mods["A"]), float(mods["n"]), float(mods["Ea"])
    else:
        A, n, Ea = float(A), float(n), float(Ea)
    k1 = A * shared_T ** n * np.exp(-Ea / (R * shared_T))
    krev = calc_krev(size, shared_T, k1, Kp)
    fit = _fit_krev(shared_T, krev, two_param=two_param)
    if fit is None:
        return shared_T, [{"P": None, "krev": krev, "k_fwd": k1, "k_fit": None,
                           "A": None, "n": None, "Ea": None, "err": None, "fit_failed": True}]
    k_fit, A_f, n_f, Ea_f, err = fit
    return shared_T, [{"P": None, "krev": krev, "k_fwd": k1, "k_fit": k_fit,
                       "A": A_f, "n": n_f, "Ea": Ea_f, "err": err, "fit_failed": False}]


def format_reverse_reaction(reac, results):
    parts = re.split(r"<=>|=>|->|=", reac)
    left, right = parts[0].strip(), parts[1].strip()
    rev = f"{right}={left}"
    base = next((x for x in results if x["P"] in (None, float("inf"))), results[0])
    base = next((x for x in results if x["P"] in (None, float("inf"))), results[0])
    if base.get("fit_failed"):
        lines = [f"{rev:<45} ! fit failed"]
    else:
        lines = [f"{rev:<45} {base['A']:.3e} {base['n']:.3f} {base['Ea']:.1f}"]
    for res in results:
        if res["P"] not in (None, float("inf")):
            if res.get("fit_failed"):
                lines.append(f"PLOG / {res['P']:.6e} ! fit failed /")
            else:
                lines.append(f"PLOG / {res['P']:.6e} {res['A']:.3e} {res['n']:.3f} {res['Ea']:.1f} /")
    return "\n".join(lines)


def parse_plog_lines(supinfo):
    entries = []
    for line in supinfo:
        if "plog" in line.lower() and "/" in line:
            nums = line.split("/")[1].split()
            if len(nums) >= 4:
                entries.append(tuple(float(x) for x in nums[:4]))
    return entries


def parse_reaction(r):
    """Return (reaction, A, n, Ea, supinfo_lines) from print_reaction(return_str=True)."""
    lines = str(r.print_reaction(return_str=True, pr=False)).splitlines()
    parts = lines[0].split("!", 1)[0].split()
    return " ".join(parts[:-3]), parts[-3], parts[-2], parts[-1], lines[1:]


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
        for line in supinfo:
            st.caption(line)


def _show_results(shared_T, results, show_forward=False):
    for res in results:
        if res.get("fit_failed"):
            label = f"P={res['P']:.3g}" if res["P"] not in (None, float("inf")) else "base (P=inf)"
            st.warning(f"⚠️ Arrhenius fit failed for {label} — no parameters estimated, branch skipped in the plot.")
    ok = [res for res in results if not res.get("fit_failed")]
    rows = []
    for res in results:
        name = f"P={res['P']}" if res["P"] else "k_rev"
        for T, kr, kf in zip(shared_T, res["krev"], res["k_fit"]):
            rows.append({"T": T, "k": kr, "k fit": name, "type": "data"})
            rows.append({"T": T, "k": kf, "k fit": name, "type": "fit"})
    df = pd.DataFrame(rows)
    chart = alt.Chart(df).mark_line().encode(
        x="T:Q",
        y=alt.Y("k:Q", scale=alt.Scale(type="log"), title="k reverse",
                axis=alt.Axis(format=".1e")),
        color="k fit:N",
        strokeDash=alt.StrokeDash("type:N",
                                  scale=alt.Scale(domain=["data", "fit"], range=[[1, 0], [5, 3]]),
                                  legend=alt.Legend(title="type")))
    col_g, col_s = st.columns(2)
    with col_g:
        st.markdown("**Reverse direction**")
        st.altair_chart(chart, width="stretch")
    with col_s:
        for res in results:
            if res["P"] and res["P"] != float("inf"):
                label = f"P = {res['P']:.3g} bar — "
            elif res["P"]:
                label = "P = inf (base) — "
            else:
                label = ""
            st.success(f"{label}A = {res['A']:.3e}, n = {res['n']:.3f}, "
                       f"Ea = {res['Ea']:.1f} cal/mol — error: {res['err']:.2%}")

    if show_forward:
        rows_f = []
        for res in results:
            name = f"P={res['P']}" if res["P"] else "k_fwd"
            for T, kf in zip(shared_T, res["k_fwd"]):
                rows_f.append({"T": T, "k": kf, "k fit": name})
        df_f = pd.DataFrame(rows_f)
        chart_f = alt.Chart(df_f).mark_line().encode(
            x="T:Q",
            y=alt.Y("k:Q", scale=alt.Scale(type="log"), title="k forward",
                    axis=alt.Axis(format=".1e")),
            color="k fit:N")
        st.markdown("**Forward direction**")
        st.altair_chart(chart_f, width="stretch")


def _selected_container(i, r, reac_key, model, t_min, t_max):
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
                for store in ("rr_mods", "rr_nasa", "rr_results", "rr_full", "rr_mini"):
                    st.session_state.get(store, {}).pop(reac_key, None)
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

        
        if st.checkbox("Use other NASA polynomials", key=f"rr_nasa_chk_{i}"):
            nasa = st.session_state.setdefault("rr_nasa", {}).setdefault(reac_key, {})
            rea_species = sorted({getattr(s, "species", str(s)) for side in r.species for s in side})

            def _switch_sp(i=i, reac_key=reac_key):
                sp = st.session_state[f"rr_nasa_sp_{i}"]
                st.session_state[f"rr_nasa_poly_{i}"] = st.session_state["rr_nasa"][reac_key].get(sp, "")

            cs, cadd = st.columns([2, 1])
            with cs:
                cur_sp = st.selectbox("Species", rea_species, key=f"rr_nasa_sp_{i}", on_change=_switch_sp)
            with cadd:
                st.write("")
                if st.button("➕ Add", key=f"rr_nasa_add_{i}"):
                    nasa[cur_sp] = st.session_state.get(f"rr_nasa_poly_{i}", "")
                    st.rerun()
            st.text_area("NASA polynomial (paste)", key=f"rr_nasa_poly_{i}",
                         value=nasa.get(cur_sp, ""))
            st.caption("Defined polynomials: " + (", ".join(nasa.keys()) if nasa else "none"))

        # --- Compute ---
        c_cb, c_go, c_fwd = st.columns([1, 3, 1])
        with c_cb:
            two_param_i = st.checkbox("2-param fit (A, Ea only)", key=f"rr_2param_{i}")
        with c_go:
            if st.button("🧮 Compute reverse rate constant", key=f"rr_compute_{i}"):
                mods = st.session_state.get("rr_mods", {}).get(reac_key) if st.session_state.get(f"rr_mod_chk_{i}") else None
                nasa = st.session_state.get("rr_nasa", {}).get(reac_key) if st.session_state.get(f"rr_nasa_chk_{i}") else None
                mini = st.session_state.get("rr_mini", {}).get(reac_key)
                model_obj = mini if mini is not None else model
                try:
                    shared_T, results = compute_reverse(model_obj, r, t_min, t_max, mods, nasa, two_param=two_param_i)
                except Exception as e:
                    st.error(f"Computation failed for {reac_key}: {e}")
                else:
                    st.session_state.setdefault("rr_results", {})[reac_key] = [...]
                    st.session_state.setdefault("rr_full", {})[reac_key] = (shared_T, results)
                    
        with c_fwd:
            show_fwd = st.checkbox("Plot forward too", key=f"rr_fwd_{i}")

        full = st.session_state.get("rr_full", {}).get(reac_key)
        if full is not None:
            shared_T, results = full
            _show_results(shared_T, results, show_forward=show_fwd)
            st.code(format_reverse_reaction(reac, results), language="text")


@st.cache_data
def _match_reactions(_reactions, list1, list2):
    matches = []
    for r in _reactions:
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
    return matches

def page_reverse_rate():
    st.title("🔁 Reverse rate constants")
    st.caption("⚠️ Only plain Arrhenius reactions and PLOG are reversed for now. "
               "LOW / TROE / HIGH / Chebyshev or other type of reactions are not supported yet.")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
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

    with st.container(border=True):
        c_title, c_btn = st.columns([4, 1])
        with c_title:
            st.markdown("**Matching reactions**")
        with c_btn:
            if st.button("➕ Add ALL reactions of this mechanism", key="rr_add_all"):
                sel = st.session_state.setdefault("rr_selected", [])
                for r in model.rea:
                    if r not in sel:
                        sel.append(r)
        if not list1:
            st.caption("Select at least one species in list 1.")
            matches = []
        else:
            matches = _match_reactions(model.rea, tuple(list1), tuple(list2))
            st.caption(f"{len(matches)} matching reactions")
            _reaction_table(matches, "rr_add")

        if st.checkbox("➕ Add custom reaction", key="cr_toggle"):
            with st.container(border=True):
                sizes = {"a=b": (1, 1), "a+b=c": (2, 1), "a=c+d": (1, 2), "a+b=c+d": (2, 2),
                         "a+b+c=d": (3, 1), "a+b=c+d+e": (2, 3), "a+b+c=d+e": (3, 2),
                         "a+b+c=d+e+f": (3, 3)}
                size = st.selectbox("Size", list(sizes.keys()), key="cr_size")
                nl, nr = sizes[size]
                letters = [chr(ord("a") + k) for k in range(nl + nr)]
                left, right = letters[:nl], letters[nl:]
                #st.caption(f"{' + '.join(left)} <=> {' + '.join(right)}")
                cA, cn, cEa = st.columns(3)
                with cA:
                    cr_A = st.text_input("A", value="1.0e13", key="cr_A")
                with cn:
                    cr_n = st.text_input("n", value="0.0", key="cr_n")
                with cEa:
                    cr_Ea = st.text_input("Ea (cal/mol)", value="10000", key="cr_Ea")
                st.caption("NASA polynomials (3 CHEMKIN lines per species, mandatory):")
                nasa_txt = {sp: st.text_area(f"NASA — {sp}", key=f"cr_nasa_{sp}", height=80)
                            for sp in letters}
                if st.button("➕ Add custom reaction", key="cr_add"):
                    if any(not t.strip() for t in nasa_txt.values()):
                        st.error("Provide a NASA polynomial for every species of the custom reaction.")
                    else:
                        try:
                            float(cr_A); float(cr_n); float(cr_Ea)
                        except ValueError:
                            st.error("A, n and Ea must be numbers.")
                        else:
                            r = CustomReaction(left, right, cr_A, cr_n, cr_Ea)
                            st.session_state.setdefault("rr_selected", []).append(r)
                            reac_key = f"{parse_reaction(r)[0]}#{id(r)}"
                            mini = MiniModel()
                            for sp, txt in nasa_txt.items():
                                mini.therm[sp] = mini.NASA_to_therm(txt, [300, 3000, 1000])
                            st.session_state.setdefault("rr_mini", {})[reac_key] = mini
                            st.rerun()

    st.divider()
    selected = st.session_state.get("rr_selected", [])
    if not selected:
        with st.container(border=True):
            st.markdown("**Selected reactions**")
            st.caption("No reaction selected yet.")
    else:
        st.markdown("""
            <style>
            div[data-testid="stAlert"] p {
                font-size: 0.8rem;
                margin: 0;
            }
            </style>
            """, unsafe_allow_html=True)
        hc, hcb, hb, hd = st.columns([2, 1, 2, 3])
        with hc:
            st.markdown("**Selected reactions**")
        with hcb:
            two_param_all = st.checkbox("2-param fit (A, Ea only)", key="rr_2param_all",
                                        help="Fit only A and Ea, with n fixed to 0.")
        with hb:
            compute_all = st.button("🧮 Compute ALL reverse rate constants", key="rr_compute_all",
                                   help="Computes the reverse rate constant for every selected reaction. "
                                        "This can take several minutes.")
        with hd:
            c_dl, c_rs = st.columns(2)
            rr_results = st.session_state.get("rr_results", {})
            with c_dl:
                if rr_results:
                    lines = []
                    for r in selected:
                        reac_clean = parse_reaction(r)[0]
                        rk = f"{reac_clean}#{id(r)}"
                        if rk in rr_results:
                            lines.append(format_reverse_reaction(reac_clean, rr_results[rk]))
                    st.download_button("📥 Download reverse rates (.txt)", "\n\n".join(lines),
                                       file_name="reverse_rate_constants.txt", mime="text/plain",
                                       help="Downloads all computed reverse rate constants, "
                                            "reactions written in the reverse direction.")
                else:
                    st.caption("Compute a reaction to enable download.")
            with c_rs:
                if st.button("🔄 Reset", key="rr_reset"):
                    for k in ("rr_selected", "rr_mods", "rr_nasa", "rr_results", "rr_full", "rr_mini"):
                        st.session_state.pop(k, None)
                    st.rerun()
        for i, r in enumerate(list(selected)):
            reac_key = f"{parse_reaction(r)[0]}#{id(r)}"
            _selected_container(i, r, reac_key, model, t_min, t_max)

        if compute_all:
            for i, r in enumerate(list(selected)):
                reac_key = f"{parse_reaction(r)[0]}#{id(r)}"
                mods = st.session_state.get("rr_mods", {}).get(reac_key) if st.session_state.get(f"rr_mod_chk_{i}") else None
                nasa = st.session_state.get("rr_nasa", {}).get(reac_key) if st.session_state.get(f"rr_nasa_chk_{i}") else None
                mini = st.session_state.get("rr_mini", {}).get(reac_key)
                model_obj = mini if mini is not None else model
                with st.spinner(f"Computing {reac_key} ..."):
                    try:
                        shared_T, results = compute_reverse(model_obj, r, t_min, t_max, mods, nasa, two_param=two_param_all)
                    except Exception as e:
                        st.warning(f"⚠️ {reac_key}: computation failed ({e}) — skipped.")
                        continue
                st.session_state.setdefault("rr_results", {})[reac_key] = [
                    {k: v for k, v in res.items() if k not in ("krev", "k_fit")} for res in results]
                st.session_state.setdefault("rr_full", {})[reac_key] = (shared_T, results)
            st.rerun()
