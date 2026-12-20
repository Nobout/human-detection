"""Thread de capture vidéo (Webcam OpenCV / Écran DXCam) et état partagé zéro-latence."""

from __future__ import annotations

import gc
import re
import threading
import time
from dataclasses import dataclass

import cv2
import dxcam
import numpy as np
from PySide6.QtCore import QThread, Signal

# Type alias pour une détection normalisée : (x1, y1, x2, y2, score)
Detection = tuple[float, float, float, float, float]


@dataclass(frozen=True)
class MonitorInfo:
    device_idx: int
    output_idx: int
    width: int
    height: int
    is_primary: bool

    @property
    def label(self) -> str:
        suffix = " (Principal)" if self.is_primary else ""
        return f"Écran {self.output_idx + 1} — {self.width}×{self.height}{suffix}"


_OUTPUT_RE = re.compile(
    r"Device\[(\d+)\]\s+Output\[(\d+)\]:\s+Res:\((\d+),\s*(\d+)\).*?Primary:(True|False)"
)


def list_monitors() -> list[MonitorInfo]:
    """Détecte les moniteurs disponibles via DXCam."""
    monitors: list[MonitorInfo] = []
    try:
        raw = dxcam.output_info()
        for match in _OUTPUT_RE.finditer(raw):
            monitors.append(
                MonitorInfo(
                    device_idx=int(match.group(1)),
                    output_idx=int(match.group(2)),
                    width=int(match.group(3)),
                    height=int(match.group(4)),
                    is_primary=match.group(5) == "True",
                )
            )
    except Exception:
        pass
    if not monitors:
        monitors.append(
            MonitorInfo(device_idx=0, output_idx=0, width=1920, height=1080, is_primary=True)
        )
    return monitors


def _safe_release_dxcam(cam: dxcam.DXCamera | None) -> None:
    """Libère proprement une instance DXCamera sans double-Release COM (comtypes 1.5+)."""
    if cam is None or getattr(cam, "_is_released", True):
        return
    cam._is_released = True
    try:
        cam.stop()
    except Exception:
        pass
    dup = getattr(cam, "_duplicator", None)
    if dup is not None:
        try:
            dup.release_frame()
        except Exception:
            pass
        dup.texture = None
        dup.duplicator = None
    surf = getattr(cam, "_stagesurf", None)
    if surf is not None:
        surf.width = 0
        surf.height = 0
        surf.interface = None
        surf.texture = None
    gc.collect()


class SharedState:
    """Stockage thread-safe de la dernière image et des dernières détections.

    Aucune file d'attente : chaque nouvelle image écrase la précédente afin
    d'éliminer toute accumulation de latence.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._frame_event = threading.Event()
        self._frame: np.ndarray | None = None
        self._frame_id: int = 0
        self._detections: list[Detection] = []
        self._detections_id: int = 0
        self._inference_ms: float = 0.0
        self._inference_fps: float = 0.0

    def set_frame(self, frame: np.ndarray) -> None:
        with self._lock:
            self._frame = frame
            self._frame_id += 1
        self._frame_event.set()

    def get_latest_frame(self) -> tuple[np.ndarray | None, int]:
        with self._lock:
            return self._frame, self._frame_id

    def wait_for_new_frame(
        self, last_frame_id: int, timeout: float = 0.05
    ) -> tuple[np.ndarray | None, int]:
        with self._lock:
            if self._frame is not None and self._frame_id != last_frame_id:
                self._frame_event.clear()
                return self._frame, self._frame_id
            self._frame_event.clear()

        if not self._frame_event.wait(timeout):
            return None, last_frame_id

        with self._lock:
            if self._frame is not None and self._frame_id != last_frame_id:
                return self._frame, self._frame_id
            return None, last_frame_id

    def set_detections(
        self, detections: list[Detection], inference_ms: float, inference_fps: float
    ) -> None:
        with self._lock:
            self._detections = detections
            self._detections_id += 1
            self._inference_ms = inference_ms
            self._inference_fps = inference_fps

    def get_latest_detections(self) -> tuple[list[Detection], int, float, float]:
        with self._lock:
            return (
                self._detections,
                self._detections_id,
                self._inference_ms,
                self._inference_fps,
            )

    def clear_detections(self) -> None:
        with self._lock:
            self._detections = []
            self._detections_id += 1
            self._inference_ms = 0.0
            self._inference_fps = 0.0

    def clear_all(self) -> None:
        with self._lock:
            self._frame = None
            self._frame_id += 1
            self._detections = []
            self._detections_id += 1
            self._inference_ms = 0.0
            self._inference_fps = 0.0
        self._frame_event.set()


class CaptureThread(QThread):
    """Thread dédié à la capture continue (DXCam ou Webcam OpenCV)."""

    error_occurred = Signal(str)

    def __init__(
        self,
        shared_state: SharedState,
        source_type: str = "screen",
        device_idx: int = 0,
        output_idx: int = 0,
        camera_index: int = 0,
        camera_backend: str = "DSHOW",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._state = shared_state
        self._source_type = source_type
        self._device_idx = device_idx
        self._output_idx = output_idx
        self._camera_index = camera_index
        self._camera_backend = camera_backend
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()
        if self.isRunning():
            self.wait(3000)

    def run(self) -> None:
        if self._source_type == "screen":
            self._run_screen_capture()
        else:
            self._run_webcam_capture()

    def _run_screen_capture(self) -> None:
        cam: dxcam.DXCamera | None = None
        try:
            cam = dxcam.create(
                device_idx=self._device_idx,
                output_idx=self._output_idx,
                output_color="BGR",
                max_buffer_len=2,
            )
            if cam is None:
                self.error_occurred.emit("Impossible d'initialiser la capture d'écran DXCam.")
                return

            first_frame = True
            while not self._stop_event.is_set():
                frame = cam.grab(copy=True, new_frame_only=not first_frame)
                if frame is not None:
                    first_frame = False
                    if not frame.flags["C_CONTIGUOUS"]:
                        frame = np.ascontiguousarray(frame)
                    self._state.set_frame(frame)
                else:
                    # Aucune modification d'écran : courte pause pour préserver le CPU
                    time.sleep(0.001)
        except Exception as exc:
            if not self._stop_event.is_set():
                self.error_occurred.emit(f"Erreur DXCam : {exc}")
        finally:
            _safe_release_dxcam(cam)
            cam = None

    def _run_webcam_capture(self) -> None:
        cap: cv2.VideoCapture | None = None
        try:
            primary_api = (
                cv2.CAP_DSHOW if self._camera_backend == "DSHOW" else cv2.CAP_MSMF
            )
            fallback_api = (
                cv2.CAP_MSMF if primary_api == cv2.CAP_DSHOW else cv2.CAP_DSHOW
            )

            cap = cv2.VideoCapture(self._camera_index, primary_api)
            if not cap.isOpened():
                cap.release()
                cap = cv2.VideoCapture(self._camera_index, fallback_api)

            if not cap.isOpened():
                self.error_occurred.emit(
                    f"Impossible d'ouvrir la webcam {self._camera_index} (DSHOW/MSMF)."
                )
                return

            # Réduit la latence interne du tampon OpenCV au minimum
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            consecutive_failures = 0
            while not self._stop_event.is_set():
                ok, frame = cap.read()
                if ok and frame is not None:
                    consecutive_failures = 0
                    if not frame.flags["C_CONTIGUOUS"]:
                        frame = np.ascontiguousarray(frame)
                    self._state.set_frame(frame)
                else:
                    consecutive_failures += 1
                    if consecutive_failures > 60:
                        self.error_occurred.emit("Flux webcam interrompu.")
                        break
                    time.sleep(0.005)
        except Exception as exc:
            if not self._stop_event.is_set():
                self.error_occurred.emit(f"Erreur Webcam : {exc}")
        finally:
            if cap is not None:
                cap.release()
