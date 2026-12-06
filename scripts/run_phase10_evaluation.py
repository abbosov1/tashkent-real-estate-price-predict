"""Execute Phase 10 final test evaluation and build executed 05_model_evaluation.ipynb."""

from __future__ import annotations

import json

import nbformat
from nbclient import NotebookClient

from src.config import PROJECT_ROOT
from src.models.evaluation import run_final_test_evaluation


def main() -> None:
    payload = run_final_test_evaluation()

    nb = nbformat.v4.new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb.cells = [
        nbformat.v4.new_markdown_cell(
            "# 05 — Final Locked-Test Model Evaluation, Error Analysis, Explainability & Uncertainty\n\n"
            "Evaluates the Phase 9 selected champion model once on the untouched `data/processed/test.parquet` (`n=301`), "
            "compares against baselines, inspects subgroup errors across all 12 Tashkent districts and price tiers, "
            "and examines the 10 largest prediction residuals."
        ),
        nbformat.v4.new_code_cell(
            "import json\nimport pandas as pd\nfrom IPython.display import Image, display\n"
            "from src.config import DATA_REPORTS_DIR, FIGURES_DIR\n\n"
            "ev = json.loads((DATA_REPORTS_DIR / 'final_test_evaluation.json').read_text())\n"
            "print('Champion Model:', ev['champion_model'])\n"
            "print('Acceptance Decision:', ev['acceptance_decision'])\n"
            "print('Locked Test Metrics:', ev['test_metrics'])\n"
            "pd.DataFrame(ev['by_district'])"
        ),
        nbformat.v4.new_code_cell(
            "print('=== Performance by Price Segment ===')\n"
            "display(pd.DataFrame(ev['by_price_segment']))\n"
            "print('=== Worst 10 Individual Test Errors ===')\n"
            "display(pd.DataFrame(ev['worst_10_errors']))"
        ),
        nbformat.v4.new_code_cell(
            "for img in sorted((FIGURES_DIR / 'evaluation').glob('*.png')):\n"
            "    display(Image(filename=str(img), width=850))"
        ),
    ]
    nb_path = PROJECT_ROOT / "notebooks" / "05_model_evaluation.ipynb"
    NotebookClient(
        nb,
        timeout=180,
        kernel_name="python3",
        resources={"metadata": {"path": str(PROJECT_ROOT)}},
    ).execute()
    nbformat.write(nb, nb_path)
    print(json.dumps(payload["test_metrics"], indent=2))


if __name__ == "__main__":
    main()
