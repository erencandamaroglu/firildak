"""Arka plan işleri: QThreadPool, ilerleme, iptal."""
from __future__ import annotations

import logging
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal

log = logging.getLogger(__name__)


class Cancelled(Exception):
    pass


@dataclass
class JobResult:
    paths: list[Path] = field(default_factory=list)
    clipboard: str | None = None
    message: str | None = None


class Job(QObject):
    progressChanged = pyqtSignal(float)  # 0..1, <0 belirsiz
    statusChanged = pyqtSignal(str)
    finished = pyqtSignal(object)  # JobResult
    failed = pyqtSignal(str)
    cancelledSig = pyqtSignal()

    def __init__(self, title: str, fn: Callable[["Job"], JobResult | list | str | None]) -> None:
        super().__init__()
        self.title = title
        self.fn = fn
        self.cancelled = False
        self.state = "queued"  # queued | running | done | failed | cancelled
        self.progress = -1.0
        self.status = "Sırada"
        self.result: JobResult | None = None
        self.error = ""
        self.started_at = 0.0

    # ---- worker thread'inden çağrılır
    def set_progress(self, value: float) -> None:
        if self.cancelled:
            raise Cancelled()
        self.progress = max(0.0, min(1.0, value))
        self.progressChanged.emit(self.progress)

    def set_status(self, text: str) -> None:
        self.status = text
        self.statusChanged.emit(text)

    def check(self) -> None:
        if self.cancelled:
            raise Cancelled()

    def cancel(self) -> None:
        self.cancelled = True


class _Runner(QRunnable):
    def __init__(self, job: Job) -> None:
        super().__init__()
        self.job = job
        self.setAutoDelete(True)

    def run(self) -> None:
        job = self.job
        if job.cancelled:
            job.state = "cancelled"
            job.cancelledSig.emit()
            return
        job.state = "running"
        job.started_at = time.monotonic()
        job.set_status("Çalışıyor…")
        try:
            raw = job.fn(job)
            if isinstance(raw, JobResult):
                res = raw
            elif isinstance(raw, (list, tuple)):
                res = JobResult(paths=[Path(p) for p in raw])
            elif isinstance(raw, (str, Path)) and Path(raw).exists():
                res = JobResult(paths=[Path(raw)])
            elif isinstance(raw, str):
                res = JobResult(message=raw)
            else:
                res = JobResult()
            job.result = res
            job.state = "done"
            job.progress = 1.0
            job.finished.emit(res)
        except Cancelled:
            job.state = "cancelled"
            job.cancelledSig.emit()
        except Exception as e:  # noqa: BLE001
            log.error("İş başarısız: %s\n%s", job.title, traceback.format_exc())
            job.state = "failed"
            job.error = str(e) or e.__class__.__name__
            job.failed.emit(job.error)


class JobManager(QObject):
    jobAdded = pyqtSignal(object)
    jobFinished = pyqtSignal(object)  # Job (başarılı ya da değil)

    def __init__(self) -> None:
        super().__init__()
        self.pool = QThreadPool()
        self.pool.setMaxThreadCount(3)
        self.jobs: list[Job] = []

    def submit(self, title: str, fn: Callable[[Job], object]) -> Job:
        job = Job(title, fn)
        job.finished.connect(lambda _r, j=job: self.jobFinished.emit(j))
        job.failed.connect(lambda _e, j=job: self.jobFinished.emit(j))
        job.cancelledSig.connect(lambda j=job: self.jobFinished.emit(j))
        self.jobs.insert(0, job)
        del self.jobs[50:]
        self.jobAdded.emit(job)
        self.pool.start(_Runner(job))
        return job

    def active(self) -> list[Job]:
        return [j for j in self.jobs if j.state in ("queued", "running")]

    def cancel_all(self) -> None:
        for j in self.active():
            j.cancel()


def per_file(files: list[Path], fn: Callable[[Path, Job, Callable[[float], None]], Path | list | None]):
    """Her dosya için fn çalıştıran ve toplam ilerlemeyi hesaplayan iş fonksiyonu üretir."""

    def work(job: Job) -> JobResult:
        outs: list[Path] = []
        errors: list[str] = []
        n = len(files)
        for i, src in enumerate(files):
            job.check()
            if n > 1:
                job.set_status(f"{i + 1}/{n}: {src.name}")
            else:
                job.set_status(src.name)

            def sub(p: float, i=i) -> None:
                job.set_progress((i + max(0.0, min(1.0, p))) / n)

            sub(0)
            try:
                r = fn(src, job, sub)
            except Cancelled:
                raise
            except Exception as e:  # noqa: BLE001
                if n == 1:
                    raise
                log.exception("Dosya işlenemedi: %s", src)
                errors.append(f"{src.name}: {e}")
                continue
            if isinstance(r, (list, tuple)):
                outs.extend(Path(p) for p in r)
            elif r:
                outs.append(Path(r))
            sub(1)
        msg = None
        if errors:
            msg = f"{len(errors)} dosya başarısız:\n" + "\n".join(errors[:5])
            if not outs:
                raise RuntimeError(msg)
        return JobResult(paths=outs, message=msg)

    return work
