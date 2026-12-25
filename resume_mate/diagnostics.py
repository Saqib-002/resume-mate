"""Local diagnostics for windowed desktop builds."""
import faulthandler
import logging
import sys

from .settings import DEFAULT_DATA_DIR

_fault_stream = None


def configure_diagnostics():
    global _fault_stream
    log_path = DEFAULT_DATA_DIR / "resume-mate.log"
    logging.basicConfig(filename=log_path, encoding="utf-8", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        _fault_stream = (DEFAULT_DATA_DIR / "crash.log").open("a", encoding="utf-8")
        faulthandler.enable(_fault_stream, all_threads=True)
    except (OSError, RuntimeError):
        logging.exception("Could not enable crash diagnostics")

    def report_exception(exception_type, value, traceback):
        logging.getLogger("uncaught").critical("Unhandled exception", exc_info=(exception_type, value, traceback))

    sys.excepthook = report_exception
