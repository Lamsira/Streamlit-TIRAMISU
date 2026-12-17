import streamlit as st
import altair as alt
import numpy as np
import pandas as pd
from scipy.interpolate import interp1d
from page_reverse_reaction import parse_reaction, parse_plog_lines, calc_krev
from tiramisu_common import render_header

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
    
def _kp_curve(model, r, shared_T, nasa=None):
    R = 1.987
    base_temp = [300, 3000, 1000]
    reactants = [getattr(s, "species", str(s)).lower() for s, c in zip(r.species[0], r.coef[0]) for _ in range(int(c))]
    products  = [getattr(s, "species", str(s)).lower() for s, c in zip(r.species[1], r.coef[1]) for _ in range(int(c))]
    
    def therm_of(sp):
        if nasa and nasa.get("species", "").lower() == sp and nasa.get("poly"):
            return model.NASA_to_therm(nasa["poly"], base_temp)
        return model.therm[sp]

    rG = [interp1d((d := therm_of(x).plot_data())["T"], d["g"], kind="linear", fill_value="extrapolate")(shared_T) for x in reactants]
    pG = [interp1d((d := therm_of(x).plot_data())["T"], d["g"], kind="linear", fill_value="extrapolate")(shared_T) for x in products]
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
        yield "k∞", float(A) * shared_T ** float(n) * np.exp(-float(Ea) / (R * shared_T))
        for P, vals in groups.items():
            k = sum(A_p * shared_T ** n_p * np.exp(-Ea_p / (R * shared_T)) for A_p, n_p, Ea_p in vals)
            yield f"P={P:.2e}", k
    else:
        yield "k∞", float(A) * shared_T ** float(n) * np.exp(-float(Ea) / (R * shared_T))

def _collision_limit_curve(spA, spB, T, model):
    """k_coll(T) en cm3/mol/s, théorie des sphères dures, sigma = lj_cd (Angstrom)."""
    kB, NA = 1.380649e-23, 6.02214076e23
    sig = (model.trans[spA].lj_cd + model.trans[spB].lj_cd) / 2 * 1e-10   # Å -> m
    mA = model.therm[spA].molecular_mass() * 1e-3 / NA                      # kg
    mB = model.therm[spB].molecular_mass() * 1e-3 / NA
    mu = mA * mB / (mA + mB)
    return NA * sig**2 * np.sqrt(8 * np.pi * kB * T / mu) * 1e6  

def _side_pair(r, side):
    """Les deux espèces (avec multiplicité) du côté bimoléculaire."""
    flat = [s for s, c in zip(r.species[side], r.coef[side]) for _ in range(int(c))]
    return getattr(flat[0], "species", str(flat[0])), getattr(flat[1], "species", str(flat[1]))

def _transport_status(model):
    """Return (complete, missing_species_list)."""
    trans = getattr(model, "trans", None)
    if not trans:
        return False, list(model.spe)
    missing = [s for s in model.spe if s not in trans]
    return len(missing) == 0, missing
    
def page_collision_limit():
    render_header()
    st.title("💥 Collision limit diagnostic")
    st.markdown(
        """
        **Check bimolecular rate constants against the collision limit.**

        For each bimolecular reaction of a loaded mechanism, the forward and/or
        reverse k(T) (including PLOG branches) is compared to a collision limit:
        either a fixed value or a hard-sphere estimate computed from transport
        data. Reactions whose k(T) exceeds the limit anywhere in
        the chosen T range are flagged and plotted (log-scale k vs T, limit as a
        dashed red line), since such rates are physically unrealistic.
        Negative rate constants are also detected and plotted (linear scale).
        """
    )
    st.caption("Checks bimolecular rate constants (forward and/or reverse) against a collision limit.")
    models = st.session_state.get("models", {})
    if not models:
        st.info("No mechanism compiled yet. Go to TIRAMISU, add mechanisms and press ⚙️ Process files.")
        return

    model = models[st.selectbox("Mechanism", list(models.keys()), key="cl_mech")]

    trans_ok, trans_missing = _transport_status(model)
    if not trans_ok:
        st.warning(
            f"Transport data incomplete for {len(trans_missing)} species: {', '.join(trans_missing[:10])}"
            + (" ..." if len(trans_missing) > 10 else "")
            + ". Add them manually, or generate them in the **generate transport** page. "
              "Note: generated transport data for light molecules is very approximate; "
              "prefer known transport data at least for the core reactions.")

    c1, c2, c3 = st.columns(3)
    with c1:
        t_min = st.number_input("T_fit_range min (K)", value=300.0, key="cl_tmin")
    with c2:
        t_max = st.number_input("T_fit_range max (K)", value=2500.0, key="cl_tmax")
    with c3:
        limit = st.number_input("Collision limit (cm³ mol⁻¹ s⁻¹)", value=1.0e15, format="%.3e", key="cl_limit")

    modes = ["Fixed value"] + (["Computed (hard-sphere)"] if trans_ok else [])
    mode = st.selectbox("Collision limit mode", modes, key="cl_mode")
    if mode == "Computed (hard-sphere)" and not trans_ok:
        st.error("Computed (hard-sphere) is disabled: transport data missing (see warning above).")
        st.stop()

    if st.button("🧪 Bimolecular rate constant diagnostic", key="cl_run"):
        if t_min >= t_max:
            st.error("T_fit_range min must be < max.")
            st.stop()
        shared_T = np.linspace(t_min, t_max, 500)
        flagged = []
        neg_flagged = []
        for r in model.rea:
            reac, _, _, _, supinfo = parse_reaction(r)
            mol = [_molecularity(r, 0), _molecularity(r, 1)]
            fwd_bimol = _is_bimol(r, 0)
            rev_bimol = _is_bimol(r, 1)

            fwd_curves = list(_k_forward_curves(r, supinfo, shared_T))
            Kp = _kp_curve(model, r, shared_T)
            rev_curves = [(label, calc_krev(mol, shared_T, k, Kp)) for label, k in fwd_curves]

            # négatifs : toutes réactions, toutes directions, toutes branches PLOG
            neg_hits = ([("forward", label, k) for label, k in fwd_curves if np.any(k < 0)]
                        + [("reverse", label, k) for label, k in rev_curves if np.any(k < 0)])
            if neg_hits:
                neg_flagged.append((reac, shared_T, neg_hits, mol))
            
            if not (fwd_bimol or rev_bimol):
                continue

            # limite de collision pour cette réaction
            if mode == "Computed (hard-sphere)":
                if fwd_bimol:
                    spA, spB = _side_pair(r, 0)
                    lim_fwd = _collision_limit_curve(spA, spB, shared_T, model)
                if rev_bimol:
                    spA, spB = _side_pair(r, 1)
                    lim_rev = _collision_limit_curve(spA, spB, shared_T, model)
            else:
                lim_fwd = lim_rev = np.full_like(shared_T, limit, dtype=float)

            curves = {}
            if fwd_bimol:
                curves["forward"] = [(label, k, lim_fwd) for label, k in _k_forward_curves(r, supinfo, shared_T)]
            if rev_bimol:
                Kp = _kp_curve(model, r, shared_T)
                curves["reverse"] = [(label, calc_krev(mol, shared_T, k, Kp), lim_rev)
                                     for label, k in _k_forward_curves(r, supinfo, shared_T)]
            hits = [(d, label, k, lim) for d, lst in curves.items() for label, k, lim in lst if np.any(k > lim)]
            if hits:
                flagged.append((reac, shared_T, hits, mol))
            neg_hits = [(d, label, k) for d, lst in curves.items() for label, k, lim in lst if np.any(k < 0)]
            if neg_hits:
                neg_flagged.append((reac, shared_T, neg_hits, mol))

        # --- Résultats : d'abord la limite de collision, puis les valeurs négatives en dessous ---
        if flagged:
            st.warning(f"{len(flagged)} reaction(s) exceed the collision limit.")
        else:
            st.success("No bimolecular rate constant exceeds the collision limit.")
        if neg_flagged:
            st.warning(f"{len(neg_flagged)} reaction(s) have negative rate constant values.")
        else:
            st.success("No negative rate constant values.")

        # --- Plots des dépassements de limite de collision (échelle log) ---
        for reac, T, hits, mol in flagged:
            st.subheader(f"{reac}")
            for direction in ("forward", "reverse"):
                dhits = [h for h in hits if h[0] == direction]
                if not dhits:
                    continue
                st.markdown(f"**{direction.capitalize()} direction**")
                rows, lim_rows = [], []
                for _, label, k, lim in dhits:
                    for Ti, ki, li in zip(T, k, lim):
                        if direction == "reverse":
                            rows.append({"T": Ti, "k_val": ki, "k fit": label})
                            lim_rows.append({"T": Ti, "k_coll": li, "k fit": label})
                        else:
                            rows.append({"T": Ti, "k_val": ki, "k": label})
                            lim_rows.append({"T": Ti, "k_coll": li, "k": label})
                df = pd.DataFrame(rows)
                df_lim = pd.DataFrame(lim_rows)
                chart = alt.Chart(df).mark_line().encode(
                    x="T:Q",
                    y=alt.Y("k_val:Q", scale=alt.Scale(type="log"), title="k (cm³ mol⁻¹ s⁻¹)", axis=alt.Axis(format=".1e")),
                    color="k fit:N" if direction == "reverse" else "k:N")
                lim_chart = alt.Chart(df_lim).mark_line(strokeDash=[5, 3], color="red", opacity=0.7).encode(
                    x="T:Q", y=alt.Y("k_coll:Q", scale=alt.Scale(type="log")))
                st.altair_chart(chart + lim_chart, width="stretch")

        # --- Plots des valeurs négatives (échelle linéaire obligatoire, le log ne gère pas k < 0) ---
        for reac, T, hits, mol in neg_flagged:
            st.subheader(f"{reac} — negative k")
            for direction in ("forward", "reverse"):
                dhits = [h for h in hits if h[0] == direction]
                if not dhits:
                    continue
                st.markdown(f"**{direction.capitalize()} direction**")
                rows = []
                for _, label, k in dhits:
                    for Ti, ki in zip(T, k):
                        rows.append({"T": Ti, "k_val": ki, "k fit": label})
                df = pd.DataFrame(rows)
                chart = alt.Chart(df).mark_line().encode(
                    x="T:Q",
                    y=alt.Y("k_val:Q", title="k (cm³ mol⁻¹ s⁻¹)", axis=alt.Axis(format=".1e")),
                    color="k fit:N")
                st.altair_chart(chart, width="stretch")
