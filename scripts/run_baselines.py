"""Execute Phase 7 baselines and build executed notebooks/03_baseline_models.ipynb."""

from __future__ import annotations

import json

import nbformat
from nbclient import NotebookClient

from src.config import PROJECT_ROOT
from src.models.baselines import train_and_evaluate_baselines


def main() -> None:
    summary = train_and_evaluate_baselines()

    nb = nbformat.v4.new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb.cells = [
        nbformat.v4.new_markdown_cell(
            "# 03 — Baseline Machine Learning Models\n\n"
            "Establishes leakage-free Scikit-learn baseline pipelines (`Mean Dummy`, `Median Dummy`, `Linear Regression`, and `Log-Target Ridge`) "
            "fit strictly on `data/processed/train.parquet` and evaluated on `data/processed/val.parquet`."
        ),
        nbformat.v4.new_code_cell(
            "import json\nimport pandas as pd\nfrom IPython.display import Image, display\n"
            "from src.config import DATA_REPORTS_DIR, FIGURES_DIR\n\n"
            "res = json.loads((DATA_REPORTS_DIR / 'baseline_results.json').read_text())\n"
            "rows = [{'model': r['model_name'], **r['val_metrics'], 'train_sec': r['training_duration_sec']} for r in res['results']]\n"
            "pd.DataFrame(rows)"
        ),
        nbformat.v4.new_code_cell(
            "for img in sorted((FIGURES_DIR / 'baselines').glob('*.png')):\n"
            "    display(Image(filename=str(img), width=820))"
        ),
    ]
    nb_path = PROJECT_ROOT / "notebooks" / "03_baseline_models.ipynb"
    NotebookClient(nb, timeout=120, kernel_name="python3", resources={"metadata": {"path": str(PROJECT_ROOT)}}).execute()
    nbformat.write(nb, nb_path)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
