"""QML-facing model of the simulation control window (fault injection, virtual buttons)."""

from __future__ import annotations

from PyQt5.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from photobox.devices.sim.faults import SIM_FAULTS, FaultSwitch


class SimControl(QObject):
    faultsChanged = pyqtSignal()

    def __init__(self, faults: FaultSwitch, parent=None):
        super().__init__(parent)
        self._faults = faults
        faults.subscribe(self.faultsChanged.emit)

    @pyqtProperty("QVariantList", notify=faultsChanged)
    def faults(self) -> list:
        return [{"device": dev, "id": error_id, "label": label,
                 "active": self._faults.is_active(error_id)}
                for dev, error_id, label in SIM_FAULTS]

    @pyqtSlot(str, bool)
    def setFault(self, error_id: str, active: bool) -> None:
        self._faults.set(error_id, active)
