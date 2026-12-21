"""Capability imputation: predict how a model would score on benchmarks/categories it was never tested on.

Low-rank matrix completion over the model × task matrix (benchmarks in logit space plus Arena
ratings), each column z-scored. Alternating least squares with ridge regularisation. Rank and λ are
chosen by cross-validation. Use-case scores (coding, math, writing…) average the observed-or-imputed
z-scores of their columns.
"""
from __future__ import annotations

import itertools
import warnings

import numpy as np
import pandas as pd

USE_CASES = {
    "coding": ["arena:coding", "arena:webdev", "arena:industry_software", "bench:SWE-Bench verified",
               "bench:Terminal Bench", "bench:CursorBench", "bench:DeepSWE", "bench:SciCode",
               "bench:Aider polyglot", "bench:FrontierCode", "bench:MirrorCode", "bench:WeirdML"],
    "math": ["arena:math", "bench:OTIS Mock AIME 2024-2025", "bench:FrontierMath-Tiers-1-3-v2-Private",
             "bench:FrontierMath-Tier-4-v2-Private", "bench:ProofBench", "bench:MATH level 5"],
    "reasoning": ["arena:hard_prompts", "arena:expert", "bench:GPQA diamond", "bench:HLE",
                  "bench:ARC-AGI-2", "bench:ARC-AGI", "bench:SimpleBench", "bench:CritPt",
                  "bench:Mystery Game Puzzles"],
    "writing": ["arena:creative_writing", "arena:longer_query", "arena:multi_turn",
                "bench:Lech Mazur Writing"],
    "agents": ["bench:APEX-Agents", "bench:Terminal Bench", "bench:OSWorld", "bench:DeepSWE",
               "bench:Vending-Bench 2"],
    "knowledge": ["bench:SimpleQA Verified", "arena:expert", "arena:industry_medicine",
                  "arena:industry_legal"],
    "multilingual": ["arena:non_english", "arena:chinese"],
    "vision": ["arena:vision"],
    "instruction_following": ["arena:instruction_following", "arena:multi_turn"],
    "general": ["arena:overall"],
}


def standardise(m: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    mu, sd = m.mean(), m.std().replace(0, 1)
    return (m - mu) / sd, mu, sd


def als(z: np.ndarray, mask: np.ndarray, k: int, lam: float, iters: int = 60, seed: int = 0,
        bias_lam: float = 0.1):
    """Ridge ALS with a lightly-penalised row bias: z_ij ≈ b_i + c_j + u_i·v_j.

    The row bias is the model's "general ability". With few observations, plain ridge shrinks a new
    model towards the column mean (an average model). Penalising the bias lightly shrinks it towards
    the model's own mean instead, which is a much better prior (see new_model_test).
    Returns (U, V) with a bias column folded in, so that z ≈ U @ V.T.
    """
    rng = np.random.default_rng(seed)
    n, p = z.shape
    U = np.hstack([np.zeros((n, 1)), rng.normal(0, 0.1, (n, k))])        # [b_i, u_i]
    V = np.hstack([np.zeros((p, 1)), rng.normal(0, 0.1, (p, k))])        # [c_j, v_j]
    zf = np.where(mask, z, 0.0)
    pen_u = np.diag([bias_lam] + [lam] * k)
    pen_v = np.diag([bias_lam] + [lam] * k)
    for _ in range(iters):
        for i in range(n):
            o = mask[i]
            if not o.any():
                U[i] = 0
                continue
            X = np.hstack([np.ones((o.sum(), 1)), V[o, 1:]])              # design: [1, v_j]
            U[i] = np.linalg.solve(X.T @ X + pen_u, X.T @ (zf[i, o] - V[o, 0]))
        for j in range(p):
            o = mask[:, j]
            if not o.any():
                V[j] = 0
                continue
            X = np.hstack([np.ones((o.sum(), 1)), U[o, 1:]])
            V[j] = np.linalg.solve(X.T @ X + pen_v, X.T @ (zf[o, j] - U[o, 0]))
    # fold biases: z ≈ b_i·1 + 1·c_j + u_i·v_j
    Uf = np.hstack([U[:, :1], np.ones((n, 1)), U[:, 1:]])
    Vf = np.hstack([np.ones((p, 1)), V[:, :1], V[:, 1:]])
    return Uf, Vf


def _rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


def cross_validate(z: np.ndarray, mask: np.ndarray, ks=(0, 1, 2, 3), lams=(0.5, 1.0, 3.0),
                   folds: int = 5, seed: int = 0) -> pd.DataFrame:
    """K-fold over observed entries. Includes column-mean and row-mean baselines for comparison."""
    rng = np.random.default_rng(seed)
    obs = np.argwhere(mask)
    fold = rng.integers(0, folds, len(obs))
    rows = []
    for f in range(folds):
        test = obs[fold == f]
        train_mask = mask.copy()
        train_mask[test[:, 0], test[:, 1]] = False
        truth = z[test[:, 0], test[:, 1]]
        # baselines: column mean (0 after z-scoring, but recompute on train) and row mean
        # a model whose scores all fall in the test fold has no row mean: nan → 0 below, so silence it
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            col_mean = np.nanmean(np.where(train_mask, z, np.nan), axis=0)
            row_mean = np.nanmean(np.where(train_mask, z, np.nan), axis=1)
        rows.append(("column_mean", 0, 0, f, _rmse(truth, np.nan_to_num(col_mean[test[:, 1]]))))
        rows.append(("row_mean", 0, 0, f, _rmse(truth, np.nan_to_num(row_mean[test[:, 0]]))))
        for k, lam in itertools.product(ks, lams):
            U, V = als(z, train_mask, k, lam, iters=40)
            pred = (U @ V.T)[test[:, 0], test[:, 1]]
            rows.append(("als", k, lam, f, _rmse(truth, pred)))
    r = pd.DataFrame(rows, columns=["method", "k", "lam", "fold", "rmse"])
    return r.groupby(["method", "k", "lam"], as_index=False)["rmse"].agg(["mean", "std"]).reset_index()


def new_model_test(z: pd.DataFrame, mask: np.ndarray, release: pd.Series, k: int, lam: float,
                   keep: int = 3, recent_days: int = 180, groups: int = 10, seed: int = 0) -> dict:
    """Realistic test: a recent model reveals only `keep` results, and we predict the rest.

    Recent models are hidden a few at a time (in `groups` folds), so the other recent models still
    define the newest benchmarks. This mirrors a single new release arriving.
    """
    rng = np.random.default_rng(seed)
    rel = pd.to_datetime(release, errors="coerce")
    cutoff = rel.max() - pd.Timedelta(days=recent_days)
    recent = np.array([i for i, cid in enumerate(z.index)
                       if rel.get(cid, pd.NaT) >= cutoff and mask[i].sum() >= keep + 3])
    if len(recent) == 0:
        return {"n_models": 0}
    Z = z.to_numpy()
    fold = rng.permutation(len(recent)) % groups
    truth, pred, rowm = [], [], []
    for g in range(groups):
        tm = mask.copy()
        held = []
        for i in recent[fold == g]:
            cols = np.flatnonzero(mask[i])
            hide = rng.choice(cols, size=len(cols) - keep, replace=False)
            tm[i, hide] = False
            held += [(i, j) for j in hide]
        held = np.array(held)
        U, V = als(np.nan_to_num(Z), tm, k, lam, iters=40)
        truth.append(Z[held[:, 0], held[:, 1]])
        pred.append((U @ V.T)[held[:, 0], held[:, 1]])
        with np.errstate(all="ignore"):
            rowm.append(np.nanmean(np.where(tm, Z, np.nan), axis=1)[held[:, 0]])
    truth, pred, rowm = map(np.concatenate, (truth, pred, rowm))
    return {
        "n_models": len(recent), "n_predictions": len(truth), "kept_per_model": keep,
        "rmse_model": _rmse(truth, pred), "rmse_row_mean": _rmse(truth, rowm),
        "rmse_column_mean": _rmse(truth, np.zeros_like(truth)),
        "spearman": float(pd.Series(truth).corr(pd.Series(pred), method="spearman")),
    }


def fit(m: pd.DataFrame, release: pd.Series | None = None) -> dict:
    """Fit on the full matrix. Returns imputed z-scores, per-column CV error and use-case scores."""
    z, mu, sd = standardise(m)
    mask = z.notna().to_numpy()
    zn = z.to_numpy()
    cv = cross_validate(np.nan_to_num(zn), mask)
    best = cv[cv["method"] == "als"].sort_values("mean").iloc[0]
    k, lam = int(best["k"]), float(best["lam"])
    U, V = als(np.nan_to_num(zn), mask, k, lam, iters=80)
    zhat = pd.DataFrame(U @ V.T, index=z.index, columns=z.columns)
    filled = z.where(mask, zhat)                          # observed values kept as they are

    # Per-column error, from a held-out refit with the chosen hyper-parameters
    rng = np.random.default_rng(1)
    obs = np.argwhere(mask)
    test = obs[rng.random(len(obs)) < 0.2]
    tm = mask.copy()
    tm[test[:, 0], test[:, 1]] = False
    U2, V2 = als(np.nan_to_num(zn), tm, k, lam)
    err = pd.DataFrame({"col": z.columns[test[:, 1]],
                        "e": zn[test[:, 0], test[:, 1]] - (U2 @ V2.T)[test[:, 0], test[:, 1]]})
    col_rmse = err.groupby("col")["e"].apply(lambda e: float(np.sqrt(np.mean(e ** 2))))

    uc = {}
    for name, cols in USE_CASES.items():
        cols = [c for c in cols if c in filled.columns]
        if cols:
            uc[name] = filled[cols].mean(axis=1)
    use_cases = pd.DataFrame(uc)

    return {
        "k": k, "lam": lam, "cv": cv, "z_observed": z, "z_filled": filled,
        "observed_mask": pd.DataFrame(mask, index=z.index, columns=z.columns),
        "col_rmse": col_rmse, "mean": mu, "sd": sd, "use_cases": use_cases,
        "loadings": pd.DataFrame(V, index=z.columns), "factors": pd.DataFrame(U, index=z.index),
        "n_observed": int(mask.sum()), "density": float(mask.mean()),
        "new_model_test": new_model_test(z, mask, release, k, lam) if release is not None else {},
        # Predicting Arena preference from benchmarks alone (a model not on Arena yet)
        "arena_from_benchmarks": (cross_source_error(z, mask, k, lam)
                                  if "arena:overall" in z.columns else {}),
    }


def cross_source_error(z: pd.DataFrame, mask: np.ndarray, k: int, lam: float, target: str = "arena:overall",
                       hide_prefix: str = "arena:", min_other: int = 3, folds: int = 5, seed: int = 0) -> dict:
    """Error of predicting `target` for a model with NO columns starting with `hide_prefix`
    (a model that is not on Arena yet, predicted from benchmarks alone)."""
    rng = np.random.default_rng(seed)
    cols = np.array([c.startswith(hide_prefix) for c in z.columns])
    t = list(z.columns).index(target)
    elig = np.flatnonzero(mask[:, t] & (mask[:, ~cols].sum(axis=1) >= min_other))
    fold = rng.permutation(len(elig)) % folds
    Z = np.nan_to_num(z.to_numpy())
    truth, pred = [], []
    for f in range(folds):
        rows = elig[fold == f]
        tm = mask.copy()
        tm[np.ix_(rows, np.flatnonzero(cols))] = False
        U, V = als(Z, tm, k, lam, iters=40)
        truth.append(Z[rows, t])
        pred.append((U @ V.T)[rows, t])
    truth, pred = np.concatenate(truth), np.concatenate(pred)
    return {"n": len(truth), "rmse": _rmse(truth, pred), "bias": float(np.mean(truth - pred)),
            "spearman": float(pd.Series(truth).corr(pd.Series(pred), method="spearman"))}
