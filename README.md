# Détection d'humains en temps réel (Windows)

Application Windows qui détecte les humains en temps réel par IA sur un flux vidéo (capture d'écran ou webcam). Traitement réparti sur 3 threads (capture, inférence IA et affichage) pour garder la fluidité de l'interface et le minimum de latence, avec suivi des FPS et de la latence en temps réel.

## Fonctionnalités principales

- **Webcam ou capture d'écran** : prise en charge multi-écrans et de toutes les résolutions (1080p, 1440p, mise à l'échelle DPI Windows)
- **GPU (CUDA) / CPU** : sélection automatique de CUDA si disponible, ou bascule manuelle à chaud
- **Résolution d'analyse IA (`imgsz`)** : choix entre `640`, `960` et `1280` (`1280` par défaut)
- **Fréquence d'affichage UI** : curseur et présélections rapides `30`, `60`, `90`, `120` FPS (`60` FPS par défaut)
- **Thèmes** : bascule instantanée entre un thème sombre et un thème clair
- **Métriques en temps réel** : affichage des FPS UI, des FPS IA, de la latence (ms) et du nombre d'humains détectés

## Technologies utilisées

- **Python 3.13+** — langage principal de l'application
- **PySide6** — interface graphique de bureau moderne basée sur Qt
- **Ultralytics / YOLO26x** — modèle IA de détection d'objets (filtré sur la classe humain)
- **PyTorch** — moteur d'exécution IA avec accélération CUDA (Nvidia) ou CPU
- **OpenCV headless (`opencv-python-headless`)** — lecture du flux webcam sans conflit Qt
- **DXCam** — capture d'écran Windows haute fréquence multi-écrans via DirectX
- **PyInstaller** — compilation de l'application en exécutable Windows autonome

## Prérequis

- **Système** : Windows uniquement (Windows 10/11 64 bits)
- **Matériel** : carte graphique **Nvidia recommandée** pour la fluidité en temps réel (fonctionne aussi sur CPU)
- **Pilotes** : pilotes Nvidia à jour si vous utilisez l'accélération CUDA

## Installation et lancement (depuis le code source)

Ouvrez PowerShell à la racine du dépôt :

```powershell
# 1. Créer et activer l'environnement virtuel
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Installer PyTorch (version CUDA pour GPU Nvidia)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
# (Sur une machine sans GPU Nvidia, remplacez par : pip install torch torchvision)

# 3. Installer les autres dépendances (en gardant uniquement opencv-python-headless)
pip install -r requirements.txt
pip uninstall -y opencv-python
pip install --force-reinstall --no-deps opencv-python-headless

# 4. Télécharger le modèle yolo26x.pt à la racine (s'il n'est pas encore présent)
python -c "from ultralytics import YOLO; YOLO('yolo26x.pt')"

# 5. Lancer l'application
python main.py
```

## Utilisation de l'exécutable (`.exe`)

### Depuis les Releases GitHub

1. Téléchargez l'archive `.zip` dans la section **Releases** du dépôt.
2. **Extrayez l'intégralité du dossier** (ne sortez pas `HumanDetection.exe` de son dossier : il a besoin de `_internal\` et de `yolo26x.pt` juste à côté).
3. Double-cliquez sur `HumanDetection.exe` (ou lancez-le depuis un terminal pour suivre les logs).

### Recompiler l'exécutable localement

Avec l'environnement `.venv` prêt, installez `pyinstaller` si ce n'est pas déjà fait puis lancez le script fourni :

```powershell
.\.venv\Scripts\pip install pyinstaller
.\build_exe.bat
```

Le build génère le dossier `dist\HumanDetection\` contenant `HumanDetection.exe` et copie automatiquement `yolo26x.pt` à côté.

## Structure du projet

```text
human-detection/
├── main.py            # Point d'entrée (démarrage Qt et résolution du chemin du modèle)
├── capture.py         # Capture vidéo (DXCam / OpenCV) et état partagé sans file d'attente
├── detector.py        # Thread d'inférence YOLO26x (CUDA FP16 / CPU)
├── ui.py              # Fenêtre principale, contrôles latéraux et rendu vidéo
├── themes.py          # Styles QSS des thèmes sombre et clair
├── requirements.txt   # Dépendances Python
├── build_exe.bat      # Script de compilation PyInstaller (--onedir --console)
└── yolo26x.pt         # Modèle IA (non versionné, ignoré par .gitignore)
```
