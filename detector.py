"""Thread d'inférence IA (YOLO26x, classe humain uniquement, FP16 sur CUDA)."""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

import numpy as np
import torch
from PySide6.QtCore import QThread, Signal
from ultralytics import YOLO
from ultralytics.utils import LOGGER as ULTRALYTICS_LOGGER

from capture import Detection, SharedState

# Évite le spam console d'ultralytics à chaque frame avec half=True
ULTRALYTICS_LOGGER.setLevel(logging.ERROR)


def detect_cuda() -> tuple[bool, str]:
    """Retourne (disponible, nom_gpu) pour CUDA."""
    if torch.cuda.is_available():
        try:
            return True, torch.cuda.get_device_name(0)
        except Exception:
            return True, "GPU CUDA"
    return False, "Indisponible"


class DetectorThread(QThread):
    """Thread dédié à l'inférence YOLO26x sur la dernière image disponible."""

    status_changed = Signal(str)
    error_occurred = Signal(str)

    def __init__(
        self,
        shared_state: SharedState,
        model_path: str | Path = "yolo26x.pt",
        device: str = "cuda",
        imgsz: int = 1280,
        conf: float = 0.25,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._state = shared_state
        self._model_path = str(model_path)
        self._conf = conf
        self._config_lock = threading.Lock()
        self._requested_device = device if (device == "cuda" and torch.cuda.is_available()) else "cpu"
        self._imgsz = imgsz
        self._stop_event = threading.Event()
        self._model: YOLO | None = None

    def set_device(self, device: str) -> None:
        target = "cuda" if (device == "cuda" and torch.cuda.is_available()) else "cpu"
        with self._config_lock:
            self._requested_device = target

    def set_imgsz(self, imgsz: int) -> None:
        with self._config_lock:
            self._imgsz = int(imgsz)

    def stop(self) -> None:
        self._stop_event.set()
        if self.isRunning():
            self.wait()

    def _load_model(self, device: str, imgsz: int) -> YOLO:
        use_cuda = device == "cuda"
        mode_label = "CUDA FP16" if use_cuda else "CPU"
        self.status_changed.emit(f"Chargement de yolo26x.pt ({mode_label})...")
        model = YOLO(self._model_path)

        if use_cuda and not self._stop_event.is_set():
            self.status_changed.emit("Initialisation CUDA (warmup)...")
            dummy = np.zeros((720, 1280, 3), dtype=np.uint8)
            with torch.inference_mode():
                model.predict(
                    source=dummy,
                    classes=[0],
                    imgsz=imgsz,
                    conf=self._conf,
                    device="cuda:0",
                    half=True,
                    verbose=False,
                )
                torch.cuda.synchronize()

        if not self._stop_event.is_set():
            self.status_changed.emit(f"Actif — {mode_label}")
        return model

    def run(self) -> None:
        active_device = ""
        last_frame_id = -1
        ema_ms = 0.0
        ema_fps = 0.0
        last_infer_ts: float | None = None

        try:
            with self._config_lock:
                active_device = self._requested_device
                initial_imgsz = self._imgsz
            self._model = self._load_model(active_device, initial_imgsz)

            with torch.inference_mode():
                while not self._stop_event.is_set():
                    with self._config_lock:
                        req_device = self._requested_device
                        imgsz = self._imgsz

                    # Rechargement propre en cas de changement CUDA <-> CPU
                    # pour éviter tout conflit de précision FP16/FP32.
                    if req_device != active_device:
                        active_device = req_device
                        self._model = None
                        if torch.cuda.is_available():
                            torch.cuda.empty_cache()
                        self._model = self._load_model(active_device, imgsz)
                        ema_ms = 0.0
                        ema_fps = 0.0
                        last_infer_ts = None

                    frame, frame_id = self._state.wait_for_new_frame(
                        last_frame_id, timeout=0.05
                    )
                    if frame is None:
                        continue
                    last_frame_id = frame_id

                    use_cuda = active_device == "cuda"
                    target_device = "cuda:0" if use_cuda else "cpu"

                    t0 = time.perf_counter()
                    results = self._model.predict(
                        source=frame,
                        classes=[0],  # Classe 0 = humain (person)
                        imgsz=imgsz,
                        conf=self._conf,
                        device=target_device,
                        half=use_cuda,
                        verbose=False,
                    )
                    if use_cuda:
                        torch.cuda.synchronize()
                    t1 = time.perf_counter()

                    infer_ms = (t1 - t0) * 1000.0
                    if ema_ms == 0.0:
                        ema_ms = infer_ms
                    else:
                        ema_ms = ema_ms * 0.7 + infer_ms * 0.3

                    if last_infer_ts is not None:
                        dt = t1 - last_infer_ts
                        if dt > 0.5:
                            # Flux repris après pause/écran statique : calcule depuis infer_ms
                            inst_fps = 1000.0 / infer_ms if infer_ms > 0 else 0.0
                        else:
                            inst_fps = (1.0 / dt) if dt > 0 else 0.0
                        ema_fps = inst_fps if ema_fps == 0.0 else (ema_fps * 0.75 + inst_fps * 0.25)
                    elif infer_ms > 0:
                        ema_fps = 1000.0 / infer_ms
                    last_infer_ts = t1

                    detections: list[Detection] = []
                    if results and results[0].boxes is not None and len(results[0].boxes) > 0:
                        boxes = results[0].boxes
                        xyxyn = boxes.xyxyn.cpu().numpy()
                        confs = boxes.conf.cpu().numpy()
                        for coords, score in zip(xyxyn, confs):
                            detections.append(
                                (
                                    float(coords[0]),
                                    float(coords[1]),
                                    float(coords[2]),
                                    float(coords[3]),
                                    float(score),
                                )
                            )

                    self._state.set_detections(detections, ema_ms, ema_fps)

        except Exception as exc:
            if not self._stop_event.is_set():
                self.error_occurred.emit(f"Erreur d'inférence : {exc}")
        finally:
            self._model = None
            if torch.cuda.is_available():
                try:
                    torch.cuda.empty_cache()
                except Exception:
                    pass
            self.status_changed.emit("Arrêté")
