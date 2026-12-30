"""Prueba la lógica sin cámara: python test_gestos.py"""
from gestos import Gestos

PALMA, TAM = "Open_Palm", 100


def correr(tramos, fps=20):
    """Cada tramo es (segundos, gesto, x inicial, x final). Devuelve las acciones."""
    g, t, acciones = Gestos(), 0.0, []
    for segundos, gesto, x0, x1 in tramos:
        n = round(segundos * fps)
        for i in range(n):
            t += 1 / fps
            mano = () if x0 is None else (gesto, x0 + (x1 - x0) * (i + 1) / n, TAM)
            accion = g.paso(t, *mano)
            if accion:
                acciones.append(accion)
    return acciones


quieta = (0.7, PALMA, 300, 300)

assert correr([quieta, (0.3, PALMA, 300, 550)]) == ["siguiente"]
assert correr([quieta, (0.3, PALMA, 300, 50)]) == ["anterior"]
# La mano sale borrosa al moverse, o se pierde un instante.
assert correr([quieta, (0.3, None, 300, 550)]) == ["siguiente"]
assert correr([quieta, (0.2, None, None, None), (0.1, None, 550, 550)]) == ["siguiente"]
# Regresar la mano al centro no debe mandar «anterior».
assert correr([quieta, (0.3, PALMA, 300, 550), (0.3, PALMA, 550, 300)]) == ["siguiente"]
# Dos seguidos.
assert correr([quieta, (0.3, PALMA, 300, 550), (0.3, PALMA, 550, 300), quieta, (0.3, PALMA, 300, 550)]) == ["siguiente"] * 2
# Hablar moviendo la mano sin dejarla quieta, moverla despacio o con otro gesto no hace nada.
assert correr([(0.3, PALMA, 100, 500), (0.3, PALMA, 500, 100)] * 4) == []
assert correr([quieta, (4, PALMA, 300, 600)]) == []
assert correr([(0.7, "Closed_Fist", 300, 300), (0.3, "Closed_Fist", 300, 550)]) == []
# Volumen: un pulgar de paso no cuenta; mantenido, repite.
assert correr([(0.2, "Thumb_Up", 300, 300)]) == []
subidas = correr([(1.5, "Thumb_Up", 300, 300)])
assert set(subidas) == {"subir"} and 5 <= len(subidas) <= 9, subidas
assert set(correr([(1.0, "Thumb_Down", 300, 300)])) == {"bajar"}
# Pausa: una sola vez, aunque se mantenga, se baje la mano o el modelo vea otra cosa un instante.
dos = (1.0, "Victory", 300, 300)
assert correr([(0.2, "Victory", 300, 300)]) == []
assert correr([(8.0, "Victory", 300, 300)]) == ["pausa"]
assert correr([dos, (0.3, "None", 300, 300), dos, (0.3, None, None, None), dos]) == ["pausa"]
assert correr([dos, (3.0, None, None, None), dos]) == ["pausa"]
assert correr([dos, (0.1, "Pointing_Up", 300, 300), dos]) == ["pausa"]
# Se repite con un puño u otro gesto en medio, o tras unos 5 segundos.
assert correr([dos, (0.4, "Closed_Fist", 300, 300), dos]) == ["pausa"] * 2
assert correr([dos, (0.4, "Pointing_Up", 300, 300), dos]) == ["pausa"] * 2
assert correr([dos, quieta, (0.3, PALMA, 300, 550), dos]) == ["pausa", "siguiente", "pausa"]
assert correr([dos, (5.5, None, None, None), dos]) == ["pausa"] * 2
assert correr([dos, (0.4, "Closed_Fist", 300, 300), dos, dos]) == ["pausa"] * 2
# Vistazos sueltos no se suman, y uno en pleno movimiento no lo corta.
assert correr([(0.2, "Victory", 300, 300), (0.2, "None", 300, 300)] * 4) == []
assert correr([quieta, (0.1, "Victory", 300, 400), (0.2, None, 400, 550)]) == ["siguiente"]

print("Todo bien")
