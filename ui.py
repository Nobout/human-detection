"""Interface PySide6 ultra-réactive pour la détection d'humains en temps réel."""

from __future__ import annotations

import collections
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QCloseEvent,
    QColor,
    QFont,
    QFontMetrics,
    QImage,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from capture import CaptureThread, Detection, MonitorInfo, SharedState, list_monitors
from detector import DetectorThread, detect_cuda
from themes import DARK_THEME, LIGHT_THEME, ThemePalette


class VideoWidget(QWidget):
    """Zone d'affichage vidéo optimisée (KeepAspectRatio, FastTransformation, Ignored policy)."""

    def __init__(self, palette: ThemePalette, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setMinimumSize(1, 1)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

        self._palette = palette
        self._frame: np.ndarray | None = None
        self._frame_id: int = -1
        self._detections: list[Detection] = []

        self._cached_pixmap: QPixmap | None = None
        self._cached_frame_id: int = -1
        self._cached_target_size: tuple[int, int] = (0, 0)

        self._label_font = QFont("Segoe UI", 10, QFont.Weight.DemiBold)
        self._placeholder_font = QFont("Segoe UI", 12)

    def set_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.update()

    def update_content(
        self,
        frame: np.ndarray | None,
        frame_id: int,
        detections: list[Detection],
    ) -> None:
        self._frame = frame
        self._frame_id = frame_id
        self._detections = detections
        self.update()

    def clear(self) -> None:
        self._frame = None
        self._frame_id = -1
        self._detections = []
        self._cached_pixmap = None
        self._cached_frame_id = -1
        self._cached_target_size = (0, 0)
        self.update()

    def _get_scaled_pixmap(self) -> QPixmap | None:
        if self._frame is None:
            return None

        dpr = self.devicePixelRatioF()
        phys_w = max(1, int(round(self.width() * dpr)))
        phys_h = max(1, int(round(self.height() * dpr)))
        target_size = (phys_w, phys_h)

        if (
            self._cached_pixmap is not None
            and self._cached_frame_id == self._frame_id
            and self._cached_target_size == target_size
        ):
            return self._cached_pixmap

        h, w = self._frame.shape[:2]
        bytes_per_line = int(self._frame.strides[0])
        qimg = QImage(
            self._frame.data,
            w,
            h,
            bytes_per_line,
            QImage.Format.Format_BGR888,
        )
        scaled_img = qimg.scaled(
            QSize(phys_w, phys_h),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
        pixmap = QPixmap.fromImage(scaled_img)
        pixmap.setDevicePixelRatio(dpr)

        self._cached_pixmap = pixmap
        self._cached_frame_id = self._frame_id
        self._cached_target_size = target_size
        return pixmap

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(self._palette.canvas_bg))

        pixmap = self._get_scaled_pixmap()
        if pixmap is None or pixmap.isNull():
            painter.setFont(self._placeholder_font)
            painter.setPen(QColor(self._palette.placeholder_text))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "Sélectionnez une source vidéo puis cliquez sur Démarrer",
            )
            painter.end()
            return

        dpr = pixmap.devicePixelRatio()
        disp_w = pixmap.width() / dpr
        disp_h = pixmap.height() / dpr
        x0 = (self.width() - disp_w) * 0.5
        y0 = (self.height() - disp_h) * 0.5

        painter.drawPixmap(int(round(x0)), int(round(y0)), pixmap)

        if self._detections:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            box_pen = QPen(QColor(self._palette.box_color), 2.0)
            label_bg = QBrush(QColor(self._palette.box_label_bg))
            label_pen = QPen(QColor(self._palette.box_label_text))
            painter.setFont(self._label_font)
            fm = QFontMetrics(self._label_font)
            pad_x = 6
            pad_y = 2

            for x1n, y1n, x2n, y2n, score in self._detections:
                bx1 = x0 + x1n * disp_w
                by1 = y0 + y1n * disp_h
                bx2 = x0 + x2n * disp_w
                by2 = y0 + y2n * disp_h
                bw = max(1.0, bx2 - bx1)
                bh = max(1.0, by2 - by1)

                painter.setPen(box_pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(QRectF(bx1, by1, bw, bh))

                text = f"Humain {int(round(score * 100))}%"
                tw = fm.horizontalAdvance(text) + pad_x * 2
                th = fm.height() + pad_y * 2
                ly = by1 - th if (by1 - th) >= y0 else by1
                lx = max(x0, min(bx1, x0 + disp_w - tw))

                label_rect = QRectF(lx, ly, tw, th)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(label_bg)
                painter.drawRoundedRect(label_rect, 3.0, 3.0)

                painter.setPen(label_pen)
                painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, text)

        painter.end()


class MainWindow(QMainWindow):
    """Fenêtre principale : barre latérale fixe à gauche, flux vidéo fluide à droite."""

    DEFAULT_IMGSZ = 1280
    DEFAULT_UI_FPS = 60

    def __init__(self, model_path: str | Path = "yolo26x.pt") -> None:
        super().__init__()
        self.setWindowTitle("Détection d'Humains — Temps Réel (YOLO26x)")

        self._model_path = Path(model_path)
        self._theme: ThemePalette = DARK_THEME
        self._cuda_ok, self._gpu_name = detect_cuda()
        self._monitors: list[MonitorInfo] = list_monitors()

        self._shared_state = SharedState()
        self._capture_thread: CaptureThread | None = None
        self._detector_thread: DetectorThread | None = None
        self._running = False

        self._ui_fps_target = self.DEFAULT_UI_FPS
        self._ui_frame_times: collections.deque[float] = collections.deque(maxlen=120)
        self._last_metrics_update = 0.0

        self._build_ui()
        self._apply_theme(DARK_THEME)

        self._ui_timer = QTimer(self)
        self._ui_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._ui_timer.timeout.connect(self._on_ui_tick)
        self._update_timer_interval()

    # ------------------------------------------------------------------
    # Construction de l'interface
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)

        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # --- Barre latérale gauche (largeur fixe 300 px) ---
        scroll = QScrollArea(central)
        scroll.setObjectName("SidebarScroll")
        scroll.setFixedWidth(300)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        sidebar = QWidget()
        sidebar.setObjectName("SidebarContainer")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 14, 14, 14)
        side_layout.setSpacing(10)

        # En-tête
        title_lbl = QLabel("Détection Humaine")
        title_lbl.setObjectName("AppTitle")
        subtitle_lbl = QLabel("YOLO26x • Pipeline temps réel découplé")
        subtitle_lbl.setObjectName("AppSubtitle")
        side_layout.addWidget(title_lbl)
        side_layout.addWidget(subtitle_lbl)

        # 1. Source vidéo
        side_layout.addWidget(self._build_source_card())

        # 2. Périphérique & Résolution IA
        side_layout.addWidget(self._build_inference_card())

        # 3. Rafraîchissement UI & Thème
        side_layout.addWidget(self._build_display_card())

        # 4. Métriques temps réel
        side_layout.addWidget(self._build_metrics_card())

        side_layout.addStretch(1)

        # Statut
        self._status_label = QLabel("Prêt")
        self._status_label.setObjectName("StatusLabel")
        self._status_label.setWordWrap(True)
        side_layout.addWidget(self._status_label)

        scroll.setWidget(sidebar)
        root_layout.addWidget(scroll)

        # --- Zone d'affichage vidéo à droite ---
        self._video_widget = VideoWidget(self._theme, central)
        root_layout.addWidget(self._video_widget, stretch=1)

    def _make_card(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("SectionCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)
        header = QLabel(title)
        header.setObjectName("SectionTitle")
        layout.addWidget(header)
        return card, layout

    def _build_source_card(self) -> QFrame:
        card, layout = self._make_card("Source vidéo")

        self._source_combo = QComboBox()
        self._source_combo.addItem("Capture d'écran (DXCam)", "screen")
        self._source_combo.addItem("Webcam (OpenCV)", "webcam")
        self._source_combo.currentIndexChanged.connect(self._on_source_type_changed)
        layout.addWidget(self._source_combo)

        # Options écran
        self._screen_box = QWidget()
        self._screen_box.setStyleSheet("background: transparent;")
        screen_layout = QVBoxLayout(self._screen_box)
        screen_layout.setContentsMargins(0, 0, 0, 0)
        screen_layout.setSpacing(4)
        mon_lbl = QLabel("Moniteur")
        mon_lbl.setObjectName("FieldLabel")
        self._monitor_combo = QComboBox()
        for idx, mon in enumerate(self._monitors):
            self._monitor_combo.addItem(mon.label, idx)
        self._monitor_combo.currentIndexChanged.connect(self._on_source_params_changed)
        screen_layout.addWidget(mon_lbl)
        screen_layout.addWidget(self._monitor_combo)
        layout.addWidget(self._screen_box)

        # Options webcam
        self._webcam_box = QWidget()
        self._webcam_box.setStyleSheet("background: transparent;")
        cam_layout = QGridLayout(self._webcam_box)
        cam_layout.setContentsMargins(0, 0, 0, 0)
        cam_layout.setHorizontalSpacing(6)
        cam_layout.setVerticalSpacing(4)

        cam_idx_lbl = QLabel("Caméra")
        cam_idx_lbl.setObjectName("FieldLabel")
        cam_api_lbl = QLabel("Backend")
        cam_api_lbl.setObjectName("FieldLabel")

        self._camera_index_combo = QComboBox()
        for i in range(4):
            self._camera_index_combo.addItem(f"Webcam {i}", i)
        self._camera_index_combo.currentIndexChanged.connect(self._on_source_params_changed)

        self._camera_backend_combo = QComboBox()
        self._camera_backend_combo.addItem("DSHOW", "DSHOW")
        self._camera_backend_combo.addItem("MSMF", "MSMF")
        self._camera_backend_combo.currentIndexChanged.connect(self._on_source_params_changed)

        cam_layout.addWidget(cam_idx_lbl, 0, 0)
        cam_layout.addWidget(cam_api_lbl, 0, 1)
        cam_layout.addWidget(self._camera_index_combo, 1, 0)
        cam_layout.addWidget(self._camera_backend_combo, 1, 1)
        self._webcam_box.setVisible(False)
        layout.addWidget(self._webcam_box)

        # Bouton Démarrer / Arrêter
        self._toggle_btn = QPushButton("Démarrer")
        self._toggle_btn.setObjectName("PrimaryButton")
        self._toggle_btn.setProperty("running", "false")
        self._toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle_btn.clicked.connect(self._on_toggle_clicked)
        layout.addWidget(self._toggle_btn)

        return card

    def _build_inference_card(self) -> QFrame:
        card, layout = self._make_card("Inférence IA")

        dev_lbl = QLabel("Périphérique")
        dev_lbl.setObjectName("FieldLabel")
        layout.addWidget(dev_lbl)

        dev_row = QHBoxLayout()
        dev_row.setSpacing(6)
        self._device_group = QButtonGroup(self)
        self._device_group.setExclusive(True)

        self._btn_cuda = QPushButton("CUDA (GPU)")
        self._btn_cuda.setCheckable(True)
        self._btn_cuda.setProperty("preset", "true")
        self._btn_cuda.setCursor(Qt.CursorShape.PointingHandCursor)

        self._btn_cpu = QPushButton("CPU")
        self._btn_cpu.setCheckable(True)
        self._btn_cpu.setProperty("preset", "true")
        self._btn_cpu.setCursor(Qt.CursorShape.PointingHandCursor)

        self._device_group.addButton(self._btn_cuda, 1)
        self._device_group.addButton(self._btn_cpu, 0)
        dev_row.addWidget(self._btn_cuda)
        dev_row.addWidget(self._btn_cpu)
        layout.addLayout(dev_row)

        self._device_hint = QLabel()
        if self._cuda_ok:
            self._btn_cuda.setChecked(True)
            self._device_hint.setObjectName("HintLabel")
            self._device_hint.setText(f"{self._gpu_name} • FP16 auto")
        else:
            self._btn_cuda.setEnabled(False)
            self._btn_cuda.setToolTip("CUDA non détecté sur cette machine")
            self._btn_cpu.setChecked(True)
            self._device_hint.setObjectName("WarningLabel")
            self._device_hint.setText("CUDA indisponible — mode CPU forcé")
        self._device_hint.setWordWrap(True)
        layout.addWidget(self._device_hint)

        self._device_group.idClicked.connect(self._on_device_changed)

        # Résolution du modèle (imgsz)
        imgsz_lbl = QLabel("Résolution modèle (imgsz)")
        imgsz_lbl.setObjectName("FieldLabel")
        layout.addWidget(imgsz_lbl)

        imgsz_row = QHBoxLayout()
        imgsz_row.setSpacing(6)
        self._imgsz_group = QButtonGroup(self)
        self._imgsz_group.setExclusive(True)

        for size in (640, 960, 1280):
            btn = QPushButton(str(size))
            btn.setCheckable(True)
            btn.setProperty("preset", "true")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if size == self.DEFAULT_IMGSZ:
                btn.setChecked(True)
            self._imgsz_group.addButton(btn, size)
            imgsz_row.addWidget(btn)

        self._imgsz_group.idClicked.connect(self._on_imgsz_changed)
        layout.addLayout(imgsz_row)

        return card

    def _build_display_card(self) -> QFrame:
        card, layout = self._make_card("Affichage & Thème")

        fps_header = QHBoxLayout()
        fps_lbl = QLabel("Rafraîchissement UI")
        fps_lbl.setObjectName("FieldLabel")
        self._ui_fps_value_lbl = QLabel(f"{self.DEFAULT_UI_FPS} FPS")
        self._ui_fps_value_lbl.setObjectName("HintLabel")
        fps_header.addWidget(fps_lbl)
        fps_header.addStretch(1)
        fps_header.addWidget(self._ui_fps_value_lbl)
        layout.addLayout(fps_header)

        self._fps_slider = QSlider(Qt.Orientation.Horizontal)
        self._fps_slider.setRange(30, 120)
        self._fps_slider.setSingleStep(5)
        self._fps_slider.setValue(self.DEFAULT_UI_FPS)
        self._fps_slider.valueChanged.connect(self._on_fps_slider_changed)
        layout.addWidget(self._fps_slider)

        fps_row = QHBoxLayout()
        fps_row.setSpacing(5)
        self._fps_preset_buttons: dict[int, QPushButton] = {}
        for fps in (30, 60, 90, 120):
            btn = QPushButton(f"{fps}")
            btn.setCheckable(True)
            btn.setProperty("preset", "true")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if fps == self.DEFAULT_UI_FPS:
                btn.setChecked(True)
            btn.clicked.connect(lambda _checked=False, v=fps: self._set_ui_fps(v))
            self._fps_preset_buttons[fps] = btn
            fps_row.addWidget(btn)
        layout.addLayout(fps_row)

        # Sélecteur de thème
        theme_lbl = QLabel("Thème")
        theme_lbl.setObjectName("FieldLabel")
        layout.addWidget(theme_lbl)

        theme_row = QHBoxLayout()
        theme_row.setSpacing(6)
        self._theme_group = QButtonGroup(self)
        self._theme_group.setExclusive(True)

        self._btn_dark = QPushButton("Sombre")
        self._btn_dark.setCheckable(True)
        self._btn_dark.setChecked(True)
        self._btn_dark.setProperty("preset", "true")
        self._btn_dark.setCursor(Qt.CursorShape.PointingHandCursor)

        self._btn_light = QPushButton("Clair")
        self._btn_light.setCheckable(True)
        self._btn_light.setProperty("preset", "true")
        self._btn_light.setCursor(Qt.CursorShape.PointingHandCursor)

        self._theme_group.addButton(self._btn_dark, 0)
        self._theme_group.addButton(self._btn_light, 1)
        self._theme_group.idClicked.connect(self._on_theme_changed)
        theme_row.addWidget(self._btn_dark)
        theme_row.addWidget(self._btn_light)
        layout.addLayout(theme_row)

        return card

    def _build_metrics_card(self) -> QFrame:
        card, layout = self._make_card("Métriques temps réel")

        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(6)

        self._metric_ui_fps = self._make_metric_tile("FPS UI", "0.0")
        self._metric_inf_fps = self._make_metric_tile("FPS IA", "0.0")
        self._metric_latency = self._make_metric_tile("Latence IA", "0.0 ms")
        self._metric_humans = self._make_metric_tile("Humains", "0")

        grid.addWidget(self._metric_ui_fps[0], 0, 0)
        grid.addWidget(self._metric_inf_fps[0], 0, 1)
        grid.addWidget(self._metric_latency[0], 1, 0)
        grid.addWidget(self._metric_humans[0], 1, 1)
        layout.addLayout(grid)

        return card

    @staticmethod
    def _make_metric_tile(name: str, initial: str) -> tuple[QFrame, QLabel]:
        tile = QFrame()
        tile.setObjectName("MetricTile")
        t_layout = QVBoxLayout(tile)
        t_layout.setContentsMargins(8, 6, 8, 6)
        t_layout.setSpacing(2)
        lbl_name = QLabel(name)
        lbl_name.setObjectName("MetricName")
        lbl_val = QLabel(initial)
        lbl_val.setObjectName("MetricValue")
        t_layout.addWidget(lbl_name)
        t_layout.addWidget(lbl_val)
        return tile, lbl_val

    # ------------------------------------------------------------------
    # Gestion des contrôles et du pipeline 3 threads
    # ------------------------------------------------------------------
    def _selected_device(self) -> str:
        return "cuda" if (self._cuda_ok and self._btn_cuda.isChecked()) else "cpu"

    def _selected_imgsz(self) -> int:
        checked_id = self._imgsz_group.checkedId()
        return checked_id if checked_id > 0 else self.DEFAULT_IMGSZ

    def _on_source_type_changed(self) -> None:
        is_screen = self._source_combo.currentData() == "screen"
        self._screen_box.setVisible(is_screen)
        self._webcam_box.setVisible(not is_screen)
        if self._running:
            self._restart_capture_only()

    def _on_source_params_changed(self) -> None:
        if self._running:
            self._restart_capture_only()

    def _on_device_changed(self, device_id: int) -> None:
        device = "cuda" if (device_id == 1 and self._cuda_ok) else "cpu"
        if self._detector_thread is not None:
            self._detector_thread.set_device(device)

    def _on_imgsz_changed(self, imgsz: int) -> None:
        if self._detector_thread is not None:
            self._detector_thread.set_imgsz(imgsz)

    def _set_ui_fps(self, fps: int) -> None:
        self._fps_slider.blockSignals(True)
        self._fps_slider.setValue(fps)
        self._fps_slider.blockSignals(False)
        self._apply_ui_fps(fps)

    def _on_fps_slider_changed(self, value: int) -> None:
        self._apply_ui_fps(value)

    def _apply_ui_fps(self, fps: int) -> None:
        self._ui_fps_target = max(1, int(fps))
        self._ui_fps_value_lbl.setText(f"{self._ui_fps_target} FPS")
        for preset, btn in self._fps_preset_buttons.items():
            btn.blockSignals(True)
            btn.setChecked(preset == self._ui_fps_target)
            btn.blockSignals(False)
        self._update_timer_interval()

    def _update_timer_interval(self) -> None:
        interval_ms = max(1, int(1000 / self._ui_fps_target))
        self._ui_timer.setInterval(interval_ms)

    def _on_theme_changed(self, theme_id: int) -> None:
        self._apply_theme(DARK_THEME if theme_id == 0 else LIGHT_THEME)

    def _apply_theme(self, palette: ThemePalette) -> None:
        self._theme = palette
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(palette.qss)
        self._video_widget.set_theme(palette)

    def _set_running_button_state(self, running: bool) -> None:
        self._toggle_btn.setText("Arrêter" if running else "Démarrer")
        self._toggle_btn.setProperty("running", "true" if running else "false")
        self._toggle_btn.style().unpolish(self._toggle_btn)
        self._toggle_btn.style().polish(self._toggle_btn)

    def _on_toggle_clicked(self) -> None:
        if self._running:
            self._stop_pipeline()
        else:
            self._start_pipeline()

    def _create_capture_thread(self) -> CaptureThread:
        source_type = self._source_combo.currentData()
        if source_type == "screen":
            mon_idx = self._monitor_combo.currentData()
            mon = self._monitors[mon_idx] if mon_idx is not None else self._monitors[0]
            thread = CaptureThread(
                shared_state=self._shared_state,
                source_type="screen",
                device_idx=mon.device_idx,
                output_idx=mon.output_idx,
                parent=self,
            )
        else:
            cam_idx = int(self._camera_index_combo.currentData() or 0)
            backend = str(self._camera_backend_combo.currentData() or "DSHOW")
            thread = CaptureThread(
                shared_state=self._shared_state,
                source_type="webcam",
                camera_index=cam_idx,
                camera_backend=backend,
                parent=self,
            )
        thread.error_occurred.connect(self._on_worker_error)
        return thread

    def _start_pipeline(self) -> None:
        if self._running:
            return

        self._shared_state.clear_all()
        self._ui_frame_times.clear()
        self._running = True
        self._set_running_button_state(True)
        self._status_label.setText("Démarrage du pipeline...")

        # Thread 2 : Inférence IA
        self._detector_thread = DetectorThread(
            shared_state=self._shared_state,
            model_path=self._model_path,
            device=self._selected_device(),
            imgsz=self._selected_imgsz(),
            parent=self,
        )
        self._detector_thread.status_changed.connect(self._on_status_changed)
        self._detector_thread.error_occurred.connect(self._on_worker_error)
        self._detector_thread.start()

        # Thread 1 : Capture vidéo
        self._capture_thread = self._create_capture_thread()
        self._capture_thread.start()

        # Thread 3 (UI) : Boucle d'affichage cadencée
        self._update_timer_interval()
        self._ui_timer.start()

    def _restart_capture_only(self) -> None:
        """Bascule de source / moniteur sans recharger le modèle IA."""
        if self._capture_thread is not None:
            self._capture_thread.stop()
            self._capture_thread = None

        self._shared_state.clear_all()
        self._video_widget.clear()
        self._capture_thread = self._create_capture_thread()
        self._capture_thread.start()

    def _stop_pipeline(self) -> None:
        self._ui_timer.stop()
        self._running = False
        self._set_running_button_state(False)

        if self._capture_thread is not None:
            self._capture_thread.stop()
            self._capture_thread = None

        if self._detector_thread is not None:
            self._detector_thread.stop()
            self._detector_thread = None

        self._shared_state.clear_all()
        self._video_widget.clear()
        self._ui_frame_times.clear()

        self._metric_ui_fps[1].setText("0.0")
        self._metric_inf_fps[1].setText("0.0")
        self._metric_latency[1].setText("0.0 ms")
        self._metric_humans[1].setText("0")
        self._status_label.setText("Arrêté")

    def _on_status_changed(self, text: str) -> None:
        if self._running or text == "Arrêté":
            self._status_label.setText(text)

    def _on_worker_error(self, message: str) -> None:
        self._status_label.setText(message)
        if self._running:
            self._stop_pipeline()
            self._status_label.setText(message)

    # ------------------------------------------------------------------
    # Rafraîchissement UI (Thread principal PySide6)
    # ------------------------------------------------------------------
    def _on_ui_tick(self) -> None:
        now = time.perf_counter()
        self._ui_frame_times.append(now)

        frame, frame_id = self._shared_state.get_latest_frame()
        detections, _det_id, infer_ms, infer_fps = self._shared_state.get_latest_detections()

        if frame is not None:
            self._video_widget.update_content(frame, frame_id, detections)

        # Mise à jour des libellés métriques toutes les 200 ms (évite la surcharge Qt)
        if (now - self._last_metrics_update) >= 0.2:
            self._last_metrics_update = now
            ui_fps = 0.0
            if len(self._ui_frame_times) >= 2:
                span = self._ui_frame_times[-1] - self._ui_frame_times[0]
                if span > 0:
                    ui_fps = (len(self._ui_frame_times) - 1) / span

            self._metric_ui_fps[1].setText(f"{ui_fps:.1f}")
            self._metric_inf_fps[1].setText(f"{infer_fps:.1f}")
            self._metric_latency[1].setText(f"{infer_ms:.1f} ms")
            self._metric_humans[1].setText(str(len(detections)))

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self._stop_pipeline()
        super().closeEvent(event)
