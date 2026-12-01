from core.execution_state.detectors.generated_data_detector import (
    GeneratedDataDetector
)
from core.execution_state.detectors.modal_detector import ModalDetector
from core.execution_state.detectors.navigation_detector import NavigationDetector
from core.execution_state.detectors.spinner_detector import SpinnerDetector
from core.execution_state.detectors.toast_detector import ToastDetector
from core.execution_state.detectors.validation_detector import ValidationDetector


class DetectorRegistry:

    @staticmethod
    def get_detectors():

        return [

            # Page state
            NavigationDetector(),

            # Loading
            SpinnerDetector(),

            # UI
            ModalDetector(),
            ToastDetector(),

            # Validation
            ValidationDetector(),

            # Generated application data
            GeneratedDataDetector(),

            # Browser
            #PopupDetector(),
            #DownloadDetector()

        ]