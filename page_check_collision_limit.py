import streamlit as st
import altair as alt
import numpy as np
import pandas as pd
from scipy.interpolate import interp1d
from page_reverse_reaction import parse_reaction, parse_plog_lines, calc_krev, lnk_calc

def _molecularity(r, side):
    """Nombre effectif de molécules du côté 0 (réactifs) ou 1 (produits)."""
    return int(sum(r.coef[side]))

def _is_bimol(r, side):
    if _molecularity(r, side) != 2:
        return False
    if getattr(r, "third_body", 0) not in (0, None, "", False):
        sup = " ".join(str(s) for s in r.supinfo).lower()
        types = {str(t).lower() for t in r.reaction_types}
        is_falloff = ("low/" in sup) or ("tcheb/" in sup) or bool(types & {"low", "tcheb", "chebychev", "chebyshev"})
        if not is_falloff:
            return False  # third body actif : trimoléculaire
    return True
    
def _kp_curve(model, r, shared_T, size, nasa=None):
    R = 1.987
    base_temp = [300, 3000, 1000]
    reactants = [getattr(s, "species", str(s)).lower() for s in r.species[0]]
    products = [getattr(s, "species", str(s)).lower() for s in r.species[1]]

    def therm_of(sp):
        if nasa and nasa.get("species", "").lower() == sp and nasa.get("poly"):
            return model.NASA_to_therm(nasa["poly"], base_temp)
        return model.therm[sp]

    rG = [interp1d((d := therm_of(x).plot_data())["T"], d["g"], kind="linear")(shared_T) for x in reactants]
    pG = [interp1d((d := therm_of(x).plot_data())["T"], d["g"], kind="linear")(shared_T) for x in products]
    ΔrG = sum(pG) - sum(rG)
    Kp = np.exp(-ΔrG / (R * shared_T))
    return Kp


def _k_forward_curves(r, supinfo, shared_T):
    """Yield (label, k(T)) for the forward direction: PLOG entries + P=inf base, or plain Arrhenius."""
    R = 1.987
    _, A, n, Ea, _ = parse_reaction(r)
    plog_entries = parse_plog_lines(supinfo) if "plog" in str(r.reaction_types).lower() else []
    if plog_entries:
        from collections import defaultdict
        groups = defaultdict(list)
        for P, A_p, n_p, Ea_p in plog_entries:
            groups[P].append((A_p, n_p, Ea_p))
        yield "P=inf", float(A) * shared_T ** float(n) * np.exp(-float(Ea) / (R * shared_T))
        for P, vals in groups.items():
            k = sum(A_p * shared_T ** n_p * np.exp(-Ea_p / (R * shared_T)) for A_p, n_p, Ea_p in vals)
            yield f"P={P:.3g}", k
    else:
        yield "Arrhenius", float(A) * shared_T ** float(n) * np.exp(-float(Ea) / (R * shared_T))


def page_collision_limit():
    st.title("💥 Collision limit diagnostic")
    st.caption("Checks bimolecular rate constants (forward and/or reverse) against a collision limit.")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    model = models[st.selectbox("Mechanism", list(models.keys()), key="cl_mech")]
    c1, c2, c3 = st.columns(3)
    with c1:
        t_min = st.number_input("T_fit_range min (K)", value=300.0, key="cl_tmin")
    with c2:
        t_max = st.number_input("T_fit_range max (K)", value=2500.0, key="cl_tmax")
    with c3:
        limit = st.number_input("Collision limit (cm³ mol⁻¹ s⁻¹)", value=1.0e15, format="%.3e", key="cl_limit")

    if st.button("🔍 Bimolecular rate constant diagnostic", key="cl_run"):
        shared_T = np.linspace(t_min, t_max, 500)
        flagged = []
        for r in model.rea:
            reac, A, n, Ea, supinfo = parse_reaction(r)
            n_react, n_prod = len(r.species[0]), len(r.species[1])
            mol = [_molecularity(r, 0), _molecularity(r, 1)]
            fwd_bimol = _is_bimol(r, 0)
            rev_bimol = _is_bimol(r, 1)
            if not (fwd_bimol or rev_bimol):
                continue
            curves = {}  # direction -> list of (label, k)
            if fwd_bimol:
                curves["forward"] = list(_k_forward_curves(r, supinfo, shared_T))
            if rev_bimol:
                Kp = _kp_curve(model, r, shared_T, mol)
                rev = []
                for label, k_fwd in _k_forward_curves(r, supinfo, shared_T):
                    krev = calc_krev(mol, shared_T, k_fwd, Kp)
                    rev.append((label, krev))
                curves["reverse"] = rev
            hits = [(d, label, k) for d, lst in curves.items() for label, k in lst if np.any(k > limit)]
            if hits:
                flagged.append((reac, shared_T, hits))

        if not flagged:
            st.success(f"No bimolecular rate constant exceeds {limit:.3e} cm³ mol⁻¹ s⁻¹.")
            return
        st.warning(f"{len(flagged)} reaction(s) exceed the collision limit {limit:.3e} cm³ mol⁻¹ s⁻¹.")
        for reac, T, hits in flagged:
            st.subheader(reac)
            rows = []
            for direction, label, k in hits:
                for Ti, ki in zip(T, k):
                    rows.append({"T": Ti, "k": ki, "direction": f"{direction} ({label})"})
            df = pd.DataFrame(rows)
            df["limit"] = limit
            chart = alt.Chart(df).mark_line().encode(
                x="T:Q",
                y=alt.Y("k:Q", scale=alt.Scale(type="log"), title="k (cm³ mol⁻¹ s⁻¹)"),
                color="direction:N")
            lim = alt.Chart(pd.DataFrame({"limit": [limit]})).mark_rule(color="red", strokeDash=[5, 3]).encode(
                y=alt.Y("limit:Q", scale=alt.Scale(type="log")))
            st.altair_chart(chart + lim, width="stretch")
