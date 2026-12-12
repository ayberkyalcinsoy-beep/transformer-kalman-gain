"""The final report and its numbers (Phase 8).

The report is written as HTML with placeholders such as
``{{rmse final_v2 test_a "IMM, CV + CT (7 modes)" overall}}``. Every placeholder is filled
from a run record (results/runs/<run>/metrics.json) or another committed result file, so no
number in the report is typed by hand. The filled HTML is rendered to PDF by a Chromium
browser in headless mode.
"""

from kalman_tracking.report.template import Filler, Record, decimal_comma, tie_units
from kalman_tracking.report.values import ReportError, Sources, format_number, lookup

__all__ = ["Filler", "Record", "decimal_comma", "tie_units", "ReportError", "Sources", "format_number", "lookup"]
