"""Phase 4 tests: verify EDA notebook execution, 10 generated figures, and EDA report."""

from __future__ import annotations

import json

import nbformat

from src.config import DATA_REPORTS_DIR, FIGURES_DIR, PROJECT_ROOT, REPORTS_DIR


def test_eda_charts_and_summary_exist_and_populated() -> None:
    eda_fig_dir = FIGURES_DIR / "eda"
    expected_charts = [
        "01_price_histogram.png",
        "02_price_boxplot.png",
        "03_price_per_sqm_distribution.png",
        "04_district_price_comparison.png",
        "05_area_vs_price_scatter.png",
        "06_rooms_vs_price.png",
        "07_building_type_comparison.png",
        "08_correlation_heatmap.png",
        "09_missing_values_chart.png",
        "10_geographic_price_map.png",
    ]
    for cname in expected_charts:
        cpath = eda_fig_dir / cname
        assert cpath.is_file(), f"Missing EDA chart: {cpath}"
        assert cpath.stat().st_size > 10_000, f"Chart unexpectedly small: {cpath}"

    summary_path = DATA_REPORTS_DIR / "eda_summary.json"
    report_path = REPORTS_DIR / "eda_report.md"
    assert summary_path.is_file()
    assert report_path.is_file()

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["total_records"] >= 1500
    assert summary["num_districts"] == 12
    assert len(summary["generated_charts"]) == 10

    report_text = report_path.read_text(encoding="utf-8")
    assert "Potential Data Leakage & Sampling Bias Warnings" in report_text
    assert str(int(summary["total_records"])) in report_text.replace(",", "")


def test_eda_notebook_is_executed_with_outputs() -> None:
    nb_path = PROJECT_ROOT / "notebooks" / "01_exploratory_data_analysis.ipynb"
    assert nb_path.is_file(), "01_exploratory_data_analysis.ipynb must exist"
    nb = nbformat.read(nb_path, as_version=4)
    code_cells = [c for c in nb.cells if c.cell_type == "code"]
    assert len(code_cells) >= 4
    for idx, cell in enumerate(code_cells):
        assert cell.get("execution_count") is not None, f"Code cell {idx} was not executed"
        assert len(cell.get("outputs", [])) > 0, f"Code cell {idx} produced no outputs"
