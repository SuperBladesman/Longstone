"""Help > Check for updates: what is new, and an Update button for copies made by the Windows installer."""

from __future__ import annotations

import html
import threading

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton, QTextBrowser, QVBoxLayout

from .. import __version__, updates


class _Job(QObject):
    """Runs one function on a thread that never keeps Longstone from closing."""
    done = Signal(object)
    failed = Signal(str)
    progress = Signal(int, int)

    def start(self, fn):
        threading.Thread(target=self._run, args=(fn,), daemon=True).start()

    def _run(self, fn):
        try:
            try:
                self.done.emit(fn(self))
            except updates.Cancelled:
                pass
            except updates.UpdateError as e:
                self.failed.emit(str(e))
            except Exception as e:
                self.failed.emit(f"Something unexpected went wrong ({type(e).__name__}: {e}).")
        except RuntimeError:            # Longstone closed meanwhile and the signals are gone
            pass


class Notes(QTextBrowser):
    """Release notes from GitHub: text only, so that opening them fetches nothing else."""

    def loadResource(self, kind, url):
        return None


class UpdateDialog(QDialog):
    """Checks on opening. `install` carries the path of a checked installer when the user asks to run it."""
    install = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Check for updates")
        self.setMinimumWidth(560)
        self.release, self.path, self._job = None, "", None
        self._stop = threading.Event()
        lay = QVBoxLayout(self)
        self.lbl = QLabel()
        self.lbl.setWordWrap(True)
        self.lbl.setTextFormat(Qt.RichText)
        self.lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.lbl)
        self.notes = Notes()
        self.notes.setOpenExternalLinks(True)
        self.notes.setMinimumHeight(260)
        lay.addWidget(self.notes, 1)
        self.bar = QProgressBar()
        lay.addWidget(self.bar)
        row = QHBoxLayout()
        self.btn_page = QPushButton("Open the release page")
        self.btn_page.clicked.connect(self._open_page)
        self.btn_copy = QPushButton("Copy the command")
        self.btn_copy.clicked.connect(self._copy)
        self.btn_retry = QPushButton("Try again")
        self.btn_retry.clicked.connect(self.check)
        self.btn_update = QPushButton("Update")
        self.btn_update.clicked.connect(self._update)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        row.addWidget(self.btn_page)
        row.addWidget(self.btn_copy)
        row.addStretch()
        for b in (self.btn_retry, self.btn_update, self.btn_close):
            row.addWidget(b)
        lay.addLayout(row)
        self.check()

    def _show(self, text, *shown, busy=False):
        self.lbl.setText(text)
        for w in (self.notes, self.bar, self.btn_page, self.btn_copy, self.btn_retry, self.btn_update):
            w.setVisible(w in shown)
        if busy:
            self.bar.setRange(0, 0)
        self.adjustSize()

    def _run(self, fn, done, failed):
        job = self._job = _Job()
        job.done.connect(done)
        job.failed.connect(failed)
        job.progress.connect(self._progressed)
        job.start(fn)

    # ---------------------------------------------------------------- check
    def check(self):
        self._show("Asking GitHub for the latest version…", self.bar, busy=True)
        self._run(lambda job: updates.check(), self._checked, self._check_failed)

    def _check_failed(self, message):
        self._show(html.escape(message), self.btn_page, self.btn_retry)

    def _checked(self, release):
        if self._stop.is_set():
            return
        self.release = release
        if release is None:
            self._show("GitHub lists no release of Longstone yet.", self.btn_page)
            return
        if not updates.is_newer(release):
            self._show(f"<b>Longstone {__version__} is up to date.</b>")
            return
        head = f"<b>Longstone {release.version} is available.</b> You have {__version__}."
        self.notes.setMarkdown(release.notes or "This release has no notes.")
        how = updates.installed_as()
        if how == "installer" and release.has_installer:
            size = f"{release.installer_size / 1e6:.0f} MB"
            self._show(f"{head}<br>Update downloads the installer ({size}) and checks it. Nothing is installed "
                       "until you say so.", self.notes, self.btn_page, self.btn_update)
            self.btn_update.setText("Update")
        elif how == "pip":
            self._show(f"{head}<br>This copy was installed with pip. To update it, close Longstone and run this in "
                       "the same environment (with Anaconda, in Anaconda Prompt after <i>conda activate</i>):<br>"
                       f"<code>{html.escape(updates.pip_command(release))}</code>",
                       self.notes, self.btn_page, self.btn_copy)
        elif how == "source":
            self._show(f"{head}<br>This copy runs from a folder of the source code. To update it, replace that folder "
                       "with the new version from the release page, or use <i>git pull</i>.", self.notes, self.btn_page)
        elif how == "installer":
            self._show(f"{head}<br>Its Windows installer is not on GitHub yet: it is usually added within an hour of "
                       "the release. Try again later.", self.notes, self.btn_page, self.btn_retry)
        else:
            self._show(f"{head}<br>Download it from the release page.", self.notes, self.btn_page)

    # -------------------------------------------------------------- install
    def _update(self):
        if self.path:
            self.install.emit(self.path)
            return
        self._stop.clear()
        self._show(f"Downloading Longstone {self.release.version}…", self.notes, self.bar)
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self._run(lambda job: updates.download(self.release, job.progress.emit, self._stop.is_set),
                  self._downloaded, self._download_failed)

    def _progressed(self, done, total):
        self.bar.setValue(int(100 * done / total))

    def _download_failed(self, message):
        self._show(html.escape(message), self.notes, self.btn_page, self.btn_update)

    def _downloaded(self, path):
        if self._stop.is_set():                 # closed as the download finished
            updates.discard(path)
            return
        self.path = path
        self.btn_update.setText("Close Longstone and install")
        self._show(f"<b>Longstone {self.release.version} is ready to install.</b> Export any results you want to keep "
                   "first: Longstone will close, update and start again. This window can stay open while you do.",
                   self.notes, self.btn_update)

    def _copy(self):
        QApplication.clipboard().setText(updates.pip_command(self.release))
        self.btn_copy.setText("Copied")

    def _open_page(self):
        QDesktopServices.openUrl(QUrl(self.release.page if self.release else updates.RELEASES_PAGE))

    def keep(self):
        """The installer is about to run: closing this window must not delete it."""
        self.path = ""

    def done(self, result):         # every way of closing the window comes here
        self._stop.set()                        # a running download stops at the next block and deletes itself
        if self.path:
            updates.discard(self.path)
            self.path = ""
        super().done(result)

