"""Controla la laptop con la mano frente a la cámara.

Palma quieta y luego a la derecha / izquierda -> siguiente / anterior
Pulgar arriba / abajo (mantenido)             -> subir / bajar volumen
Dos dedos en V                                -> pausar / reanudar
    (para repetirlo: un puño u otro gesto en medio, o esperar 5 segundos)

Con una presentación de PowerPoint al frente pasa diapositivas; si no, cambia el video o la canción.
Salir: q o Esc en la ventana de la cámara, o cerrarla.
"""
import ctypes
import math
import sys
import time
from pathlib import Path

# Ajustes: si no detecta o se dispara solo, se cambia aquí.
CONFIANZA = 0.5         # certeza mínima para aceptar un gesto (0 a 1)
ESPERA = 0.4            # segundos con la palma quieta, el pulgar o los dos dedos antes de actuar
QUIETA = 0.4            # cuánto puede temblar la mano y seguir «quieta», en largos de palma
RECORRIDO = 2.0         # cuánto hay que mover la mano, en largos de palma (unos 20 cm)
LIMITE = 1.0            # segundos para completar el movimiento
REPETIR_VOLUMEN = 0.15  # segundos entre cada paso de volumen (2 %)
DESCANSO = 5.0          # segundos sin los dos dedos para poder pausar otra vez sin hacer un puño
CAMBIO = 0.2            # segundos que debe verse el puño u otro gesto para que cuente

VENTANA = "Gestos (q para salir)"
MANTENIDOS = {"Thumb_Up": "subir", "Thumb_Down": "bajar", "Victory": "pausa"}
TECLAS = {"siguiente": 0xB0, "anterior": 0xB1, "subir": 0xAF, "bajar": 0xAE, "pausa": 0xB3}
TECLAS_DIAPOSITIVAS = {"siguiente": 0x22, "anterior": 0x21}  # Av Pág y Re Pág
CLASES_PRESENTACION = {"screenClass", "PodiumParent"}  # presentación y vista del moderador


class Gestos:
    """Convierte lo que ve la cámara en acciones. No toca la cámara ni el teclado."""

    def __init__(self):
        self.lista = False  # la palma ya estuvo quieta y espera el movimiento
        self.x = self.tam = None
        self.desde = 0.0
        self.fijo = None  # gesto mantenido en curso
        self.proximo = 0.0
        self.pausa_usada = False  # ya pausó o reanudó, y falta separar la siguiente
        self.visto = 0.0  # última vez que se vieron los dos dedos
        self.otro = None  # desde cuándo se ve un gesto distinto

    def paso(self, t, gesto=None, x=None, tam=None):
        """t en segundos; x y tam (largo de la palma) en la misma unidad. Sin mano: solo t."""
        self._separar_pausas(t, gesto)
        accion = self._mantenido(t, gesto) or self._movimiento(t, gesto, x, tam)
        if accion:
            self._soltar()
        return accion

    def _mantenido(self, t, gesto):
        if gesto not in MANTENIDOS:
            self.fijo = None
        elif gesto != self.fijo:
            self.fijo, self.proximo = gesto, t + ESPERA
        elif t >= self.proximo and not (gesto == "Victory" and self.pausa_usada):
            self.pausa_usada = self.pausa_usada or gesto == "Victory"
            self.proximo = t + REPETIR_VOLUMEN
            return MANTENIDOS[gesto]
        return None

    def _separar_pausas(self, t, gesto):
        """Bajar la mano no basta para repetir la pausa: un parpadeo del modelo la desharía."""
        if gesto == "Victory":
            if t - self.visto > DESCANSO:
                self.pausa_usada = False
            self.visto, self.otro = t, None
        elif gesto in (None, "None"):
            self.otro = None
        elif self.otro is None:
            self.otro = t
        elif t - self.otro >= CAMBIO:
            self.pausa_usada = False

    def _movimiento(self, t, gesto, x, tam):
        if self.lista:
            # Al moverse rápido la mano sale borrosa: aquí vale aunque no se reconozca la palma.
            if x is not None:
                avance = (x - self.x) / self.tam
                if abs(avance) >= RECORRIDO:
                    return "siguiente" if avance > 0 else "anterior"
                if abs(avance) <= QUIETA and gesto == "Open_Palm":
                    self.desde = t
            if t - self.desde > LIMITE:
                self._soltar()
        elif gesto != "Open_Palm":
            self._soltar()
        elif self.x is None or abs(x - self.x) > QUIETA * tam:
            self.x, self.tam, self.desde = x, tam, t
        elif t - self.desde >= ESPERA:
            self.lista, self.desde = True, t
        return None

    def _soltar(self):
        self.lista, self.x = False, None


def presentando():
    clase = ctypes.create_unicode_buffer(64)
    ctypes.windll.user32.GetClassNameW(ctypes.windll.user32.GetForegroundWindow(), clase, 64)
    return clase.value in CLASES_PRESENTACION


def pulsar(accion):
    tecla = TECLAS[accion]
    if accion in TECLAS_DIAPOSITIVAS and presentando():
        tecla = TECLAS_DIAPOSITIVAS[accion]
    ctypes.windll.user32.keybd_event(tecla, 0, 1, 0)  # 1 = tecla extendida
    ctypes.windll.user32.keybd_event(tecla, 0, 3, 0)  # 3 = extendida + soltar


def colocar_ventana():
    """Arriba a la izquierda de la pantalla principal, con el icono de la app."""
    import cv2

    cv2.namedWindow(VENTANA)
    cv2.moveWindow(VENTANA, 0, 0)
    user32 = ctypes.windll.user32
    ventana = user32.FindWindowW(None, VENTANA)
    archivo = str(Path(__file__).with_name("gestos.ico"))
    for tipo, lado in ((0, 16), (1, 32)):  # barra de título y barra de tareas
        user32.SendMessageW(ventana, 0x80, tipo, user32.LoadImageW(None, archivo, 1, lado, lado, 0x10))


def crear_reconocedor():
    from mediapipe.tasks.python import BaseOptions, vision

    modelo = Path(__file__).with_name("gesture_recognizer.task").read_bytes()
    return vision.GestureRecognizer.create_from_options(
        vision.GestureRecognizerOptions(
            base_options=BaseOptions(model_asset_buffer=modelo),
            running_mode=vision.RunningMode.VIDEO,
        )
    )


def leer_mano(reconocedor, cuadro, ms):
    """Devuelve (gesto, x, tam) en píxeles, o (None, None, None) si no hay mano.

    Dibuja en el cuadro lo que ve el modelo: los 21 puntos, sus líneas y el gesto con su certeza.
    """
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import vision

    imagen = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(cuadro, cv2.COLOR_BGR2RGB))
    r = reconocedor.recognize_for_video(imagen, ms)
    if not r.hand_landmarks:
        return None, None, None
    alto, ancho = cuadro.shape[:2]
    muneca, nudillo = r.hand_landmarks[0][0], r.hand_landmarks[0][9]
    tam = math.hypot((nudillo.x - muneca.x) * ancho, (nudillo.y - muneca.y) * alto)
    mejor = r.gestures[0][0]
    vision.drawing_utils.draw_landmarks(
        cuadro,
        r.hand_landmarks[0],
        vision.HandLandmarksConnections.HAND_CONNECTIONS,
        vision.drawing_styles.get_default_hand_landmarks_style(),
        vision.drawing_styles.get_default_hand_connections_style(),
    )
    visto = f"{mejor.category_name} {mejor.score:.0%}"
    cv2.putText(cuadro, visto, (15, alto - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    gesto = mejor.category_name if mejor.score >= CONFIANZA else None
    return gesto, nudillo.x * ancho, max(tam, 1.0)


def main():
    import cv2

    camara = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not camara.isOpened():
        raise RuntimeError("No pude abrir la cámara. Cierra otros programas que la usen y revisa el permiso en Windows.")
    gestos, aviso, hasta = Gestos(), "", 0.0
    inicio = time.monotonic()
    try:
        with crear_reconocedor() as reconocedor:
            colocar_ventana()
            while True:
                hay, cuadro = camara.read()
                if not hay:
                    raise RuntimeError("La cámara dejó de enviar imagen.")
                cuadro = cv2.flip(cuadro, 1)  # como espejo: tu derecha es la derecha de la imagen
                t = time.monotonic() - inicio
                accion = gestos.paso(t, *leer_mano(reconocedor, cuadro, int(t * 1000)))
                if accion:
                    pulsar(accion)
                    aviso, hasta = accion, t + 1
                texto = aviso if t < hasta else ("listo: mueve la mano" if gestos.lista else "")
                cv2.putText(cuadro, texto, (15, 45), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
                cv2.imshow(VENTANA, cuadro)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
                if cv2.getWindowProperty(VENTANA, cv2.WND_PROP_VISIBLE) < 1:
                    break
    finally:
        camara.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW(None, False, "Gestos")
    if ctypes.get_last_error() == 183:  # ya está abierta: con dos, cada gesto se haría doble
        sys.exit()
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Gestos")  # icono propio, no el de Python
    try:
        main()
    except Exception as error:
        # La app corre sin terminal: el error solo se ve en una ventana.
        ctypes.windll.user32.MessageBoxW(None, str(error), "Gestos", 0x10)
        raise
