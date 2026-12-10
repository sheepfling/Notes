"""Trial-level NIS and position NEES for the fictional orbital coast."""

from __future__ import annotations

import argparse
import csv
import json
from itertools import product
from pathlib import Path
from typing import Final

import numpy as np
from numpy.typing import NDArray
from orbital_coast import (
    DT,
    LENGTH_KM,
    MODELS,
    STEPS,
    TIME_S,
    intensities,
    observe,
    reference,
    replay,
)

Array = NDArray[np.float64]
CASES: Final = tuple(
    product((0.005, 0.04, 0.065), (0.3, 1.0, 3.0), ("regular", "gaps", "later"))
)
WINDOWS: Final = (
    ("all", slice(None)),
    ("lap 1", slice(0, 90)),
    ("lap 2", slice(90, 180)),
    ("lap 3", slice(180, 270)),
)


def position_nees(error: Array, covariance: Array) -> Array:
    """Use the marginal 3D position covariance, not a full-state comparison."""
    return np.sum(
        error * np.linalg.solve(covariance, error[..., None])[..., 0], axis=-1
    )


def summarize(trial_means: Array, indices: NDArray[np.int64]) -> dict[str, float]:
    # The resampling unit is a whole run, never an individual observation.
    low, high = np.quantile(trial_means[indices].mean(axis=1), (0.025, 0.975))
    return {"mean": float(trial_means.mean()), "low": float(low), "high": float(high)}


def epoch_metrics(
    error: Array, covariances: Array, nis: Array, nees: Array, mask: NDArray[np.bool_]
) -> dict[str, list[object]]:
    """Across-trial statistics at each coast epoch; missing NIS stays null."""
    error_km = np.linalg.norm(error, axis=-1) * LENGTH_KM
    return {
        "elapsed_min": (
            np.arange(1, len(mask) + 1, dtype=float) * DT * TIME_S / 60
        ).tolist(),
        "fix_present": mask.tolist(),
        "rmse_km": np.sqrt(np.mean(error_km**2, axis=0)).tolist(),
        "p90_error_km": np.quantile(error_km, 0.9, axis=0).tolist(),
        "reported_rms_km": (
            np.sqrt(np.mean(np.trace(covariances, axis1=-2, axis2=-1), axis=0))
            * LENGTH_KM
        ).tolist(),
        "mean_nis_per_dimension": [
            float(nis[:, k].mean()) if present else None
            for k, present in enumerate(mask)
        ],
        "mean_position_nees_per_dimension": nees.mean(axis=0).tolist(),
    }


def run(
    trials: int,
    *,
    cases: tuple[tuple[float, float, str], ...] = CASES,
) -> dict[str, object]:
    times = np.arange(-1, STEPS + 1, dtype=float) * DT
    scales = intensities(times)
    indices = np.random.default_rng(20_003).integers(0, trials, size=(2000, trials))
    rows: list[dict[str, object]] = []
    trial_rows: list[dict[str, object]] = []
    epoch_groups: list[dict[str, object]] = []
    for eccentricity, sigma_km, schedule in cases:
        positions = reference(times, eccentricity)
        sigma = sigma_km / LENGTH_KM
        streams = [
            observe(
                positions,
                sigma,
                seed,
                gaps=schedule != "regular",
                gap_shift=30 if schedule == "later" else 0,
            )
            for seed in range(trials)
        ]
        mask = streams[0].available
        for model, q in zip(MODELS, scales, strict=True):
            traces = [replay(stream, model, sigma, q) for stream in streams]
            error = np.stack([trace.prior - positions[2:] for trace in traces])
            covariances = np.stack([trace.position_covariance for trace in traces])
            nis = np.stack([trace.nis for trace in traces]) / 3
            nees = position_nees(error, covariances) / 3
            epoch_groups.append(
                {
                    "eccentricity": eccentricity,
                    "sigma_km": sigma_km,
                    "schedule": schedule,
                    "model": model,
                    "columns": epoch_metrics(error, covariances, nis, nees, mask),
                }
            )
            for window, segment in WINDOWS:
                has_fix = mask[segment]
                if not has_fix.any():
                    raise ValueError("every exported lap must have at least one fix")
                nis_avg = nis[:, segment][:, has_fix].mean(axis=1)
                nees_avg = nees[:, segment].mean(axis=1)
                nees_gap = (
                    nees[:, segment][:, ~has_fix].mean(axis=1)
                    if (~has_fix).any()
                    else None
                )
                r2 = np.sum(error[:, segment] ** 2, axis=-1) * LENGTH_KM**2
                shared = {
                    "eccentricity": eccentricity,
                    "sigma_km": sigma_km,
                    "schedule": schedule,
                    "model": model,
                    "window": window,
                }
                rows.append(
                    {
                        **shared,
                        "trials": trials,
                        "prediction_rows": int(has_fix.size),
                        "fix_rows": int(has_fix.sum()),
                        "position_rmse_km": float(np.sqrt(r2.mean())),
                        "nis": summarize(nis_avg, indices),
                        "nees": summarize(nees_avg, indices),
                        "gap_nees": None
                        if nees_gap is None
                        else summarize(nees_gap, indices),
                    }
                )
                for seed, (n, e, r2_mean) in enumerate(
                    zip(nis_avg, nees_avg, r2.mean(axis=1), strict=True)
                ):
                    trial_rows.append(
                        {
                            **shared,
                            "seed": seed,
                            "nis_per_dimension": float(n),
                            "position_nees_per_dimension": float(e),
                            "gap_position_nees_per_dimension": None
                            if nees_gap is None
                            else float(nees_gap[seed]),
                            "position_mse_km2": float(r2_mean),
                        }
                    )
    return {"summaries": rows, "trials": trial_rows, "epochs": epoch_groups}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=64)
    parser.add_argument(
        "--template", type=Path, help="embed results in the offline companion"
    )
    args = parser.parse_args()
    if not 8 <= args.trials <= 256:
        parser.error("use 8..256 independent readout trials per case")
    result = run(args.trials)
    args.out.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(
        {"summaries": result["summaries"], "epochs": result["epochs"]},
        separators=(",", ":"),
        allow_nan=False,
    )
    (args.out / "coast-scenario-data.json").write_text(payload + "\n", encoding="utf-8")
    if args.template is not None:
        source = args.template.read_text(encoding="utf-8")
        marker = "/* COAST_DATA */[]"
        if source.count(marker) != 1:
            parser.error("HTML template must have exactly one coast data marker")
        (args.out / "Friendship-7.html").write_text(
            source.replace(marker, payload.replace("<", "\\u003c")),
            encoding="utf-8",
        )
    epochs = result["epochs"]
    assert isinstance(epochs, list)
    with (args.out / "coast-epochs.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        for group_index, group in enumerate(epochs):
            columns = group["columns"]
            keys = tuple(key for key in group if key != "columns")
            if group_index == 0:
                writer.writerow((*keys, *columns))
            for values in zip(*columns.values(), strict=True):
                writer.writerow((*(group[key] for key in keys), *values))
    rows = result["trials"]
    assert isinstance(rows, list)
    with (args.out / "coast-trials.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=tuple(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
