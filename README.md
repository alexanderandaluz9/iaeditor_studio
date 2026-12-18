# AutoClip Studio

Aplicación de escritorio para Windows orientada a la edición automática de video mediante procesamiento local e inteligencia artificial.

## Requisitos del sistema

- Windows 11 / Windows 10 (64-bit)
- Python 3.12
- FFmpeg y FFprobe disponibles en `PATH`
- Opcional: GPU NVIDIA con soporte NVENC / CUDA (la aplicación funciona también en CPU)

## Instalación

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ejecución

```powershell
python run.py
```

## Pruebas

```powershell
pytest
```
