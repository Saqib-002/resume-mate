"""Shared editor for the stage of a job."""
from PySide6.QtWidgets import QComboBox

STAGES = ("Queue", "Processing", "Processed", "Email drafted")


def stage_control(job_id, stage, on_change):
    control = QComboBox()
    control.addItems([value for value in STAGES if value != "Processing"])
    if stage not in ("Queue", "Processed", "Email drafted"):
        control.addItem(stage)
    control.setCurrentText(stage)
    # A running worker owns the Processing stage until it finishes.
    control.setEnabled(stage != "Processing")
    control.currentTextChanged.connect(
        lambda value: on_change(job_id, value) if value != stage else None
    )
    return control
