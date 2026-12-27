"""Frozen day-90 landmark experiment. No individual scores leave memory."""

import csv
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from acquire import ROOT


def require_separation(last_label, first_decision):
    if last_label >= first_decision:
        raise ValueError("Training labels would not have been available at scoring time")


def scores(y, p):
    return {
        k: round(float(v), 6)
        for k, v in {
            "mean_prediction": p.mean(),
            "brier": brier_score_loss(y, p),
            "roc_auc": roc_auc_score(y, p),
            "average_precision": average_precision_score(y, p),
        }.items()
    }


def write_calibration(path: Path, y, probabilities) -> None:
    """Fixed probability bands, not test-set quantiles; empty bands are not zero rates."""
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["probability_band", "buyers", "returns", "mean_prediction", "observed_rate"]
        )
        for lo, hi in ((0, 0.2), (0.2, 0.3), (0.3, 0.4), (0.4, 0.5), (0.5, 1)):
            mask = (probabilities >= lo) & (
                (probabilities < hi) if hi < 1 else (probabilities <= hi)
            )
            n = int(mask.sum())
            writer.writerow(
                [
                    f"[{lo:.1f},{hi:.1f}" + ("]" if hi == 1 else ")"),
                    n,
                    int(y[mask].sum()),
                    f"{probabilities[mask].mean():.6f}" if n else "",
                    f"{y[mask].mean():.6f}" if n else "",
                ]
            )


def experiment(con, calibration_path: Path | None = None):
    con.execute((ROOT / "landmark.sql").read_text())
    n, unique, missing, returns = con.execute("""select count(*), count(distinct customer_id),
        count(*) filter(where breadth=0), sum(returned) from landmarks""").fetchone()
    expected = con.execute("""select sum(a.buyers-a.repeaters),sum(b.repeaters-a.repeaters)
        from windows a join windows b using(cohort) where a.days=90 and b.days=180""").fetchone()
    if n != unique or (n, returns) != expected:
        raise ValueError("Day-90 cohort mismatch")
    last, first = con.execute("""select max(label_ready_at) filter(where split='train'),
        min(decision_at) filter(where split='test') from landmarks""").fetchone()
    require_separation(last, first)

    def sample(split):
        rows = con.execute(
            """select cohort,breadth,returned from landmarks
            where split=? order by cohort,customer_id""",
            [split],
        ).fetchall()
        months, breadth, y = zip(*rows, strict=True)
        return np.array(months), np.log1p(np.array(breadth).reshape(-1, 1)), np.array(y)

    _, x_train, y_train = sample("train")
    months, x_test, y_test = sample("test")
    baseline = np.full(len(y_test), y_train.mean())
    model = LogisticRegression(solver="lbfgs", max_iter=500)
    model.fit(x_train, y_train)
    probability = model.predict_proba(x_test)[:, 1]
    if calibration_path is not None:
        write_calibration(calibration_path, y_test, probability)
    # Paired error differences; resample entire entry months, not individual rows.
    difference = (probability - y_test) ** 2 - (baseline - y_test) ** 2
    blocks = []
    monthly = []
    for month in sorted(set(months)):
        mask = months == month
        blocks.append((difference[mask].sum(), mask.sum()))
        monthly.append(
            dict(
                cohort=str(month),
                buyers=int(mask.sum()),
                returns=int(y_test[mask].sum()),
                forecast=round(float(probability[mask].mean()), 6),
                brier_delta=round(float(difference[mask].mean()), 6),
            )
        )
    rng = np.random.default_rng(42)
    samples = np.array(blocks)[rng.integers(len(blocks), size=(10000, len(blocks)))].sum(axis=1)
    low, high = np.quantile(samples[:, 0] / samples[:, 1], [0.025, 0.975])
    return dict(
        train_buyers=len(y_train),
        train_returns=int(y_train.sum()),
        test_buyers=len(y_test),
        test_returns=int(y_test.sum()),
        excluded=n - len(y_train) - len(y_test),
        zero_breadth=int(missing),
        last_train_label=str(last),
        first_test_decision=str(first),
        baseline=scores(y_test, baseline),
        logistic=scores(y_test, probability),
        brier_delta=round(float(difference.mean()), 6),
        block_range=[round(float(low), 6), round(float(high), 6)],
        months=monthly,
    )
