"""Create detector comparison and agreement figures."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"


def main() -> None:
    comparison = pd.read_csv(TABLES / "detector_comparison.csv")
    agreement = pd.read_csv(TABLES / "detector_jaccard.csv", index_col=0)

    figure, axes = plt.subplots(1, 2, figsize=(15, 6))
    sns.barplot(
        data=comparison,
        x="flagged_percent",
        y="detector",
        color="#176B87",
        ax=axes[0],
    )
    axes[0].set_title("Flagged observations")
    axes[0].set_xlabel("Share of all rows (%)")
    axes[0].set_ylabel("")
    sns.barplot(
        data=comparison,
        x="candidate_intervals",
        y="detector",
        color="#64A6BD",
        ax=axes[1],
    )
    axes[1].set_title("Grouped candidate intervals")
    axes[1].set_xlabel("Interval count")
    axes[1].set_ylabel("")
    figure.tight_layout()
    comparison_path = FIGURES / "detector_comparison.png"
    figure.savefig(comparison_path, dpi=160, bbox_inches="tight")
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(6, 5))
    sns.heatmap(
        agreement,
        annot=True,
        fmt=".2f",
        vmin=0,
        vmax=1,
        cmap="Blues",
        square=True,
        ax=axis,
    )
    axis.set_title("Detector flag Jaccard similarity")
    figure.tight_layout()
    agreement_path = FIGURES / "detector_agreement.png"
    figure.savefig(agreement_path, dpi=160, bbox_inches="tight")
    plt.close(figure)
    print(comparison_path)
    print(agreement_path)


if __name__ == "__main__":
    main()
