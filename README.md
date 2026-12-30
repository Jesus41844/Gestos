# Gestos

Controla diapositivas, volumen y videos en Windows con la mano, usando la cámara de la laptop.
La ventana dibuja la mano como la ve el modelo: los 21 puntos, sus líneas y el gesto con su certeza.

| Gesto | Qué hace |
|---|---|
| Palma abierta y quieta un momento, luego muévela a tu derecha | Siguiente |
| Lo mismo, hacia tu izquierda | Anterior |
| Pulgar arriba, mantenido | Sube el volumen |
| Pulgar abajo, mantenido | Baja el volumen |
| Dos dedos en V | Pausa o reanuda |

- **Siguiente y anterior** pasan diapositivas si hay una presentación de PowerPoint al frente. Si no, cambian el video o la canción.
- **Para reanudar después de pausar**, haz un puño u otro gesto en medio, o espera unos 5 segundos.
- **Para salir**, pulsa `q` o Esc en la ventana, o ciérrala.

La imagen se procesa en la laptop; el programa no la guarda ni la envía.

## Instalar

Necesitas Windows, una cámara y Python (probado con Windows 11 y Python 3.13). En PowerShell:

```powershell
git clone https://github.com/Jesus41844/Gestos.git
cd Gestos
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
curl.exe -o gesture_recognizer.task https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task
```

El último comando baja el modelo de Google (8 MB), que no se incluye en este repo.

## Usar

```powershell
.venv\Scripts\pythonw gestos.py
```

Para abrirlo como una app, crea un acceso directo a `.venv\Scripts\pythonw.exe` con la ruta completa de
`gestos.py` como argumento y `gestos.ico` como icono.

## Ajustar

Si no detecta un gesto o se dispara solo, cambia los valores del inicio de `gestos.py`: certeza mínima,
tiempo de espera, recorrido de la mano y descanso entre pausas.

La lógica se prueba sin cámara:

```powershell
python test_gestos.py
```

## Límites

- Solo reconoce presentaciones de PowerPoint, no las de Canva, Google Slides o PDF.
- Con videos y música funciona si el reproductor acepta las teclas multimedia de Windows.
- Otro programa que use la cámara, como una videollamada, puede impedir que abra.

Hecho con [MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/vision/gesture_recognizer) y OpenCV.

## Licencia

[MIT](LICENSE). El modelo de Google y MediaPipe tienen su propia licencia.
