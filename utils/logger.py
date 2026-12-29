import logging
from pathlib import Path

LOGS = Path(__file__).resolve().parent.parent / "logs"


def get_logger(nama):
    LOGS.mkdir(exist_ok=True)
    log = logging.getLogger(nama)
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    format_log = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    for tujuan in (logging.StreamHandler(), logging.FileHandler(LOGS / f"{nama}.log")):
        tujuan.setFormatter(format_log)
        log.addHandler(tujuan)
    return log