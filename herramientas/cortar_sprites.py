"""Recorta las poses de las hojas de personajes (assets/personajes/<nombre>/*.jpg) con fondo transparente.

Cada hoja trae al personaje en varias poses sobre fondo blanco. Este script:
- quita el fondo (blanco, líneas de movimiento grises y sombras),
- separa cada pose y la guarda en assets/personajes/<nombre>/sprites/<pose>.png,
- deja todas las poses de un personaje a la misma escala y con los pies en la misma línea,
- escribe sprites/poses.json con el tamaño y el punto de apoyo (centro de la cabeza, línea de los pies).

Hojas que entiende:
  "hoja de poses" (2 filas x 5): quieto, correr 1, correr 2, sostener bomba, lanzar /
                                  patada, mareado, patineta, de espaldas, poder
  "hoja de salto y carrera" (con letreros): reposo, preparar, despegue, en el aire, aterrizaje /
                                  correr 1-4, carrera rápida
Uso: python herramientas/cortar_sprites.py
"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage

RAIZ = pathlib.Path(__file__).resolve().parent.parent / "assets" / "personajes"
ALTO_QUIETO = 220  # alto en píxeles de la pose "quieto" en el sprite final

# "filas" = franja (y0, y1) donde cae el CENTRO de cada figura; la figura se recorta completa aunque se salga de la franja
HOJA_POSES = {"filas": [(0, 388), (388, 792)], "poses": [["idle", "run1", "run2", "hold", "throw"], ["kick", "dizzy", "skate", "back", "aura"]]}
HOJA_SALTO = {"filas": [(0, 480), (480, 950)], "poses": [["idle", "prep", "takeoff", "air", "land"], ["run1", "run2", "run3", "run4", "runfast"]],
              "letreros": [(0, 64), (455, 505), (505, 570), (945, 1000)]}
# hoja de acciones con bomba (Recoger, Coger, Preparar lanzar, Lanzar / Recolectar estrella, Modo estrella, Escudo, Disparar, Súper poder)
HOJA_BOMBAS = {"filas": [(0, 372), (372, 700)], "ref": "pickup",
               "cols": [[0, 280, 580, 870, 1260], [0, 300, 590, 900, 1200, 1536]], "letreros": [(350, 395), (690, 745)],
               "poses": [["pickup", "hold", "windup", "throw"], ["starget", "star", "shield", "shoot", "aura"]]}
# hoja de salto y carrera con el nombre arriba (Alexander, Holman): salto en 5 fases / correr 1-4 y súper poder (o carrera rápida)
HOJA_SALTO2 = {"filas": [(0, 445), (445, 795)], "poses": [["idle", "prep", "takeoff", "air", "land"], ["run1", "run2", "run3", "run4", "aura"]],
               "letreros": [(395, 448), (740, 798)], "cabecera": (0, 0, 560, 100), "borrar": [(403, 441), (752, 790)]}
HOJA_SALTO2_ALTA = dict(HOJA_SALTO2, filas=[(0, 505), (505, 935)], letreros=[(445, 505), (858, 912)], cabecera=(0, 0, 500, 112), borrar=[], blanco=(0, 0, 500, 74),
                        cols=[[0, 262, 525, 787, 1050, 1312]] * 2)
# hoja de caminar, golpe, victoria y derrota (ver assets/personajes/COMO_HACER_HOJAS.md); se reconoce porque el archivo se llama "caminar..."
HOJA_CAMINAR = dict(HOJA_SALTO2, ref="walk1", poses=[["walk1", "walk2", "walk3", "walk4", "hurt"], ["win1", "win2", "win3", "lose1", "lose2"]])
# hoja de caminar de 8 cuadros en 2 filas de 4 (la de Dylan: Dylan4.jpeg)
HOJA_CAMINAR8 = {"filas": [(0, 520), (520, 1024)], "ref": "walk1", "cols": [[0, 384, 768, 1152, 1536]] * 2,
                 "poses": [["walk1", "walk2", "walk3", "walk4"], ["walk5", "walk6", "walk7", "walk8"]],  # en la de Dylan el 1 se descarta (ver "quitar")
                 "letreros": [(478, 528), (936, 990)], "cabecera": (0, 0, 560, 100), "borrar": [(484, 524), (942, 986)]}
# hoja de festejo de 8 cuadros en 2 filas de 4 (la de Dylan: Dylan5.jpg, 1312 x 1199)
HOJA_FESTEJO8 = {"filas": [(0, 600), (600, 1199)], "ref": "win1", "cols": [[0, 328, 656, 984, 1312]] * 2,
                 "poses": [["win1", "win2", "win3", "win4"], ["win5", "win6", "win7", "win8"]],
                 "letreros": [(556, 606), (1122, 1176)], "cabecera": (0, 0, 580, 118), "borrar": [(562, 602), (1128, 1172)]}
# Pamela 2.png: arriba 7 cuadros caminando (el 1 y el 7 de pie), abajo 6 de festejo; sin letreros
HOJA_PAMELA2 = {"filas": [(0, 470), (470, 1024)], "ref": "walk1",
                "cols": [[0, 225, 440, 655, 875, 1100, 1325, 1536], [0, 230, 460, 690, 960, 1240, 1536]],
                "poses": [["pie1", "walk1", "walk2", "walk3", "walk4", "walk5", "pie2"], ["win1", "win2", "win3", "win4", "win5", "win6"]]}
# superdavid3.jpg: arriba "FESTEJANDO" 5 cuadros, abajo "CAMINANDO" 5 cuadros
HOJA_DAVID3 = {"filas": [(0, 505), (505, 1024)], "ref": "walk1", "cols": [[0, 307, 614, 921, 1228, 1536]] * 2,
               "poses": [["win1", "win2", "win3", "win4", "win5"], ["walk1", "walk2", "walk3", "walk4", "walk5"]],
               "letreros": [(8, 72), (510, 574)]}
HOJA_SALTO_NEGRA = dict(HOJA_SALTO2, poses=[["idle", "prep", "takeoff", "air", "land"], ["run1", "run2", "run3", "run4", "runfast"]], negra=True)


# ajustes por carpeta: la skin "Conecto" de Super David tiene ropa blanca y el nombre pegado a las orejas
# "ignorar": hojas de la carpeta que no son poses (la entrada al tubo de Dylan); "tarjeta": foto para el cuadro de escoger personaje
AJUSTES = {"Dylan": {"ignorar": ["dylan1.jpg", "dylan3.jpg"], "tarjeta": "dylan3.jpg",
                     "quitar": ["walk1"],  # el cuadro 1 de caminar queda tapado por el letrero; el 8 es casi la misma pose
                     # entrada al tubo: cuadros (x0, x1, y0, y1) de la hoja dylan1; se quita el tubo verde dibujado (en el juego está el tubo 3D)
                     "tubo": {"hoja": "dylan1.jpg", "cuadros": [("tube1", 1190, 1430, 150, 480), ("tube2", 80, 310, 600, 930),
                                                                 ("tube3", 420, 650, 600, 930), ("tube4", 800, 1030, 600, 930)]},
                     "brocha": (0, 430, 118, 40), "blanco": (0, 0, 430, 78),
                     # ajustes de cada hoja (reemplazan a los de la carpeta para esa hoja)
                     "hojas": {"dylan4.jpeg": {"tipo": "caminar8", "blancos": [(1170, 0, 1536, 92)]},  # letrero "CAMINAR"
                               "dylan5.jpg": {"tipo": "festejo8", "blancos": [(1010, 0, 1312, 88)], "brocha": (0, 580, 126, 40), "blanco": (0, 0, 580, 70)}}},  # letrero "FESTEJO"
           "Pamela": {"quitar": ["pie1", "pie2"], "hojas": {"pamela 2.png": {"tipo": "pamela2"}, "pamela.png": {"blanco": (0, 0, 480, 80)}}},
           "superdavid": {"hojas": {"superdavid3.jpg": {"tipo": "david3", "huecos_bajos": [(300, 505), (810, 1024)]}}},  # blanco entre las piernas encerrado por la sombra del piso
           "skindavid": {"sin_fugas": 3, "blanco": (0, 0, 520, 70), "claro": (215, 25), "orejas": (0, 520, 122)}}


def fondo_negro(rgb):
    borde = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    return borde.max(axis=1).mean() < 50


def tipo_hoja(rgb):
    if rgb.shape[:2] == (1199, 1312):
        return HOJA_SALTO2_ALTA
    if fondo_negro(rgb):
        return HOJA_SALTO_NEGRA
    # hoja con el nombre arriba: letreros "Reposo" y "Aterrizaje" en y=405..435
    zonas = [(60, 200), (380, 520), (680, 800), (975, 1100), (1270, 1400)]
    if all((rgb[408:432, a:b, :].max(axis=2) < 70).mean() > 0.5 for a, b in zonas) and \
            sum((rgb[441:446, a:b, :].min(axis=2) > 170).mean() > 0.6 for a, b in zonas) >= 4:
        return HOJA_SALTO2
    """La hoja de salto tiene 5 letreros negros (Reposo, Preparar salto...) en la franja y=466..494."""
    banda = rgb[466:494, :, :].max(axis=2) < 70
    zonas = [(95, 220), (380, 540), (705, 830), (1000, 1120), (1295, 1420)]
    if all(banda[:, a:b].mean() > 0.45 for a, b in zonas):
        return HOJA_SALTO
    # la hoja de bombas tiene el letrero "Lanzar Bomba" en y=360..388, x=1150..1290
    if (rgb[360:388, 1150:1290, :].max(axis=2) < 70).mean() > 0.45:
        return HOJA_BOMBAS
    return HOJA_POSES


def mascara_fondo(rgb, sin_fugas=0, claro_min=160, claro_sat=42):
    mn, mx = rgb.min(axis=2), rgb.max(axis=2)
    claro = (mn > claro_min) & ((mx - mn) < claro_sat)
    if fondo_negro(rgb):  # hoja con fondo negro: el fondo es lo casi negro unido al borde
        claro = mx < 14  # la ropa negra del dibujo es un poco más clara (25-40) que el fondo (0-5)
    # fondo = lo claro conectado con el borde de la hoja
    # con ropa blanca (sin_fugas) el fondo no se cuela por las rendijas finas de la línea del dibujo
    base = ndimage.binary_erosion(claro, iterations=sin_fugas, border_value=1) if sin_fugas else claro
    lab, _ = ndimage.label(base)
    borde = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fondo = np.isin(lab, list(borde))
    if sin_fugas:
        fondo = ndimage.binary_dilation(fondo, iterations=sin_fugas) & claro
    if not fondo_negro(rgb):
        # huecos encerrados (entre las piernas, entre el brazo y el cuerpo): son fondo si tienen el mismo blanco parejo del fondo.
        # La ropa blanca, las camisas y los dientes son un poco más grises o tienen sombras, y se quedan.
        hueco = (mn > 200) & ((mx - mn) < 30) & ~fondo
        lab2, n2 = ndimage.label(hueco)
        for i, sl in enumerate(ndimage.find_objects(lab2)):
            z = lab2[sl] == i + 1
            if z.sum() < 500:
                continue
            px = rgb[sl][z]
            if px.mean() >= 249 and px.std() <= 9:
                fondo[sl] |= z
    return fondo


def es_letrero(rgb, lab, i, sl):
    """Los letreros (Reposo, CORRER, Lanzar Bomba...) son pastillas negras anchas y bajas con letras blancas."""
    ys, xs = sl
    h, w = ys.stop - ys.start, xs.stop - xs.start
    if h > 70 or w < 1.8 * h:
        return False
    sub = rgb[sl][lab[sl] == i]
    return (sub.max(axis=1) < 70).mean() > 0.6


def quitar_letreros(rgb, figura, franjas):
    """Borra las pastillas negras de los letreros (Reposo, CORRER, SALTO / BRINCAR...).
    Solo se buscan en las franjas de la hoja donde van los letreros, para no tocar pelo, sombreros ni ropa negra."""
    for (y0, y1) in franjas:
        oscuro = rgb[y0:y1].max(axis=2) < 100
        lleno = ndimage.binary_fill_holes(ndimage.binary_closing(oscuro, iterations=2))
        lleno = ndimage.binary_opening(lleno, structure=np.ones((9, 25)))  # quita contornos finos que tocan la pastilla
        lab, n = ndimage.label(lleno)
        for i, (ys, xs) in enumerate(ndimage.find_objects(lab)):
            h, w = ys.stop - ys.start, xs.stop - xs.start
            if h >= 18 and w >= 1.8 * h and (lab[ys, xs] == i + 1).mean() > 0.75:
                figura[y0 + max(0, ys.start - 3):y0 + ys.stop + 3, max(0, xs.start - 3):xs.stop + 3] = False
    return figura


CORTES_HECHOS = []


def color_aura(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    amarillo = (r > 200) & (g > 150) & (b < 200) & (r - b > 40)
    celeste = (b > 180) & (b - r > 25)
    morado = (r > 120) & (b > 150) & (g < 120)
    return amarillo | celeste | morado


def separar_filas(figura, cortes, rgb):
    global QUITADO
    QUITADO = np.zeros_like(figura)
    """Si una figura de una fila toca la de la fila de abajo (p. ej. el aura), se separan por la línea más delgada."""
    hubo_color = {}
    for _ in range(4):
        lab, _n = ndimage.label(figura)
        hubo = False
        for i, (ys, xs) in enumerate(ndimage.find_objects(lab)):
            for c in cortes:
                if ys.start < c - 20 and ys.stop > c + 20:
                    m = lab[ys, xs] == i + 1
                    if m.sum() < 2000:
                        continue
                    a, b = max(ys.start, c - 60), min(ys.stop, c + 60)
                    # primero se quita el brillo del aura en la zona de contacto (así no se corta un zapato)
                    zona = (lab[a:b, xs] == i + 1) & color_aura(rgb[a:b, xs])
                    if zona.any() and not hubo_color.get((i, c)):
                        q = ndimage.binary_dilation(zona, iterations=1) & (lab[a:b, xs] == i + 1)
                        QUITADO[a:b, xs] |= q
                        figura[a:b, xs][q] = False
                        hubo_color[(i, c)] = True
                        hubo = True
                        continue
                    perfil = m[a - ys.start:b - ys.start].sum(axis=1)
                    y = a + int(np.argmin(perfil))
                    QUITADO[y - 1:y + 2, xs] |= lab[y - 1:y + 2, xs] == i + 1
                    figura[y - 1:y + 2, xs][lab[y - 1:y + 2, xs] == i + 1] = False
                    CORTES_HECHOS.append(y)
                    hubo = True
        if not hubo:
            break
    return figura


def cortar_hoja(ruta):
    im = Image.open(ruta).convert("RGB")
    rgb = np.asarray(im).astype(np.int16)
    nombre = pathlib.Path(ruta).name.lower()
    aj0 = AJUSTES.get(pathlib.Path(ruta).parent.name, {})
    aj = dict(aj0, **aj0.get("hojas", {}).get(nombre, {}))
    tipo = aj.get("tipo")
    hoja = HOJA_CAMINAR8 if tipo == "caminar8" else HOJA_FESTEJO8 if tipo == "festejo8" else HOJA_PAMELA2 if tipo == "pamela2" else HOJA_DAVID3 if tipo == "david3" else HOJA_CAMINAR if "caminar" in nombre else tipo_hoja(rgb)
    if "blanco" in aj:
        hoja = dict(hoja, blanco=aj["blanco"])
    fondo = mascara_fondo(rgb, aj.get("sin_fugas", 0), *aj.get("claro", (160, 42)))
    if aj.get("huecos_bajos"):  # fondo blanco encerrado entre las piernas (a la altura de los pies), aunque tenga sombra
        mn, mx = rgb.min(axis=2), rgb.max(axis=2)
        lab_h, n_h = ndimage.label((mn > 220) & ((mx - mn) < 30) & ~fondo)
        for i, sl in enumerate(ndimage.find_objects(lab_h)):
            z = lab_h[sl] == i + 1
            if z.sum() < 400:
                continue
            cy = sl[0].start + np.argwhere(z)[:, 0].mean()
            if any(a <= cy < b for a, b in aj["huecos_bajos"]) and rgb[sl][z].mean() >= 238:
                fondo[sl] |= z
    figura = ndimage.binary_opening(~fondo, iterations=1)
    figura = quitar_letreros(rgb, figura, hoja.get("letreros", []))
    for (x0, y0, x1, y1) in aj.get("blancos", []):
        figura[y0:y1, x0:x1] = False
    if hoja.get("blanco"):  # letras del nombre que tocan el pelo: se borra la franja de arriba (el pelo empieza más abajo)
        x0, y0, x1, y1 = hoja["blanco"]
        figura[y0:y1, x0:x1] = False
    for (a, b) in hoja.get("borrar", []):  # franjas solo de letreros (los pies terminan antes)
        figura[a:b] = False
    cab = hoja.get("cabecera")
    if cab:  # el nombre con la corona de arriba a la izquierda: se borra aunque toque el pelo del primer personaje
        x0, y0, x1, y1 = cab
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        color = ((g - r > 25) & (g - b > 25)) | ((r > 170) & (g > 140) & (b < 110)) | ((b - g > 50) & (r - g > 20))  # brocha verde o morada, corona amarilla
        figura[y0:y1 + 8, x0:x1] &= ~ndimage.binary_dilation(color, iterations=1)[y0:y1 + 8, x0:x1]
    if "brocha" in aj:  # nombre sobre una brocha negra que toca el pelo: se borra lo oscuro unido a la brocha (el pelo tiene borde claro)
        x0, x1, yb, yfila = aj["brocha"]
        osc = rgb[:yb, x0:x1].max(axis=2) < 45
        abierto = ndimage.binary_opening(osc, iterations=3)  # corta las uniones finas entre la brocha y el pelo
        lab_b, _ = ndimage.label(abierto)
        ids_b = np.unique(lab_b[yfila]); ids_b = ids_b[ids_b > 0]
        tam = ndimage.sum(abierto, lab_b, ids_b) if len(ids_b) else []
        quita = [i for i, t in zip(ids_b, tam) if t > 2000]
        figura[:yb, x0:x1] &= ~(ndimage.binary_dilation(np.isin(lab_b, quita), iterations=4) & osc)
    if "orejas" in aj:  # el nombre toca las orejas: en esa franja solo queda lo que sube desde la cabeza (orejas y su línea)
        x0, x1, yb = aj["orejas"]
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        claro = ~((rgb.max(axis=2) < 90) | (g - np.maximum(r, b) > 12))
        tira = (claro & figura)[:yb + 6, x0:x1]
        lab_t, _ = ndimage.label(tira)
        sube = np.isin(lab_t, np.unique(lab_t[-1])) & (lab_t > 0)
        figura[:yb, x0:x1] &= ndimage.binary_dilation(sube, iterations=3)[:yb]
    H, W = figura.shape
    CORTES_HECHOS.clear()
    figura = separar_filas(figura, [y1 for (_y0, y1) in hoja["filas"][:-1]], rgb)
    if hoja.get("negra"):  # sobre fondo negro la línea negra del dibujo se pierde y el pantalón queda suelto: se unen piezas casi pegadas
        # solo se pegan las piezas oscuras y altas (pantalón, zapatos); letras, sombras y polvo quedan sueltos
        lab, n = ndimage.label(figura)
        grupos = ndimage.label(ndimage.binary_dilation(figura, iterations=4))[0]
        objs0 = ndimage.find_objects(lab)
        area0 = ndimage.sum(figura, lab, np.arange(1, n + 1))
        jefe = {}
        for j, sl in enumerate(objs0, 1):
            g = grupos[sl][lab[sl] == j][0]
            if g not in jefe or area0[j - 1] > area0[jefe[g] - 1]:
                jefe[g] = j
        mapa = np.arange(n + 1)
        for j, sl in enumerate(objs0, 1):
            g = grupos[sl][lab[sl] == j][0]
            px = rgb[sl][lab[sl] == j]
            if jefe[g] != j and px.max(axis=1).mean() < 90 and sl[0].stop - sl[0].start >= 20:
                mapa[j] = jefe[g]
        lab = mapa[lab]
    else:
        lab, n = ndimage.label(figura)
    areas = ndimage.sum(figura, lab, np.arange(1, n + 1))
    objs = ndimage.find_objects(lab)
    salida = {}
    for fila, ((y0, y1), nombres) in enumerate(zip(hoja["filas"], hoja["poses"])):
        cols = hoja.get("cols", [[round(W * k / 5) for k in range(6)]] * 2)[fila]
        celdas = {k: [] for k in range(len(nombres))}
        for i, (a, sl) in enumerate(zip(areas, objs)):
            if a < 350:
                continue
            ys, xs = sl
            cy, cx = (ys.start + ys.stop) / 2, (xs.start + xs.stop) / 2
            if not (y0 <= cy < y1):
                continue
            h, w = ys.stop - ys.start, xs.stop - xs.start
            sub = rgb[sl][lab[sl] == i + 1]
            mn, mx = sub.min(axis=1), sub.max(axis=1)
            gris = ((mx - mn) < 30).mean() > 0.85 and sub.mean() > 120
            if gris and (h < 28 or w < 28) and a < 6000:  # rayas de movimiento y polvo
                continue
            if es_letrero(rgb, lab, i + 1, sl):
                continue
            cab = hoja.get("cabecera")
            if cab and ys.stop <= cab[3] and xs.stop <= cab[2]:  # el nombre y la corona de arriba
                continue
            if hoja.get("negra") and any(a <= ys.start and ys.stop <= b for a, b in hoja.get("letreros", [])):
                continue  # letras de los letreros sobre fondo negro
            k = int(np.searchsorted(cols, cx, side="right")) - 1
            if 0 <= k < len(nombres):  # lo que cae fuera de las columnas (la bomba volando) no es una pose
                celdas[k].append(i + 1)
        for k, nombre in enumerate(nombres):
            ids = celdas[k]
            if not ids:
                continue
            # cuerpo principal = el componente más grande; su cuarto superior es la cabeza
            mayor = max(ids, key=lambda j: areas[j - 1])
            my, mxs = objs[mayor - 1]

            def sirve(j):
                if j == mayor:
                    return True
                ys, xs = objs[j - 1]
                if ys.start > my.stop - 12:  # sombras y polvo debajo de los pies
                    return False
                if areas[j - 1] < 3000 and any(abs((ys.start + ys.stop) / 2 - c) < 25 for c in CORTES_HECHOS):
                    return False  # pedacito de la figura vecina que quedó al separar las filas
                if areas[j - 1] < 3000 and ys.stop < my.start + 25 and rgb[ys, xs][lab[ys, xs] == j].mean() < 90:
                    return False  # trozo oscuro suelto encima de la cabeza (pie de la pose de arriba)
                if areas[j - 1] < 3000 and ys.start < my.start + (my.stop - my.start) * 0.3:
                    px = rgb[ys, xs][lab[ys, xs] == j].astype(int)
                    if (px[:, 1] - np.maximum(px[:, 0], px[:, 2])).mean() > 20:
                        return False  # raya verde suelta de la brocha del nombre
                cb = hoja.get("cabecera")
                if cb and ys.start < cb[3] and xs.stop <= cb[2] and areas[j - 1] < 3000 and ys.stop < my.start + 40:
                    return False  # raya suelta del nombre de arriba
                if ys.stop - ys.start < 15 and ys.start > my.start + (my.stop - my.start) * 0.85:
                    return False  # raya plana junto a los pies
                if nombre == "throw":  # la bomba lanzada va aparte en el juego
                    return xs.start < mxs.stop and xs.stop > mxs.start and ys.start < my.stop and ys.stop > my.start
                return True

            ids = [j for j in ids if sirve(j)]
            m = np.isin(lab, ids)
            if fila > 0 and QUITADO.any():  # lo que se le quitó al separar las filas vuelve a la figura de abajo (aura completa)
                cerca = ndimage.binary_dilation(m, iterations=40)
                cerca[:y0 - 80] = False
                m |= QUITADO & cerca
                lab_m, _ = ndimage.label(m)
                m = np.isin(lab_m, np.unique(lab_m[lab == mayor]))
                m |= np.isin(lab, ids)
            ys, xs = np.where(m)
            top, bot, left, right = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            yb, xb = np.where(lab == mayor)
            cab = xb[yb < yb.min() + (yb.max() - yb.min()) * 0.25]
            salida[nombre] = {"m": m[top:bot, left:right], "mm": (lab == mayor)[top:bot, left:right], "box": (top, bot, left, right),
                              "cabeza_x": float(cab.mean()), "pies": int(yb.max()), "fila": (y0, y1), "negra": bool(hoja.get("negra")),
                              "toca_borde": bool(top == 0 or left == 0 or bot == H or right == W)}
    # línea de los pies por fila = mediana de las poses de esa fila (las poses en el aire no la mueven)
    for (y0, y1) in hoja["filas"]:
        poses = [p for p in salida.values() if p["fila"] == (y0, y1)]
        base = float(np.median([p["pies"] for p in poses])) if poses else y1
        for p in poses:
            p["base"] = base
    return im, salida, hoja.get("ref", "idle")


def quitar_halo(pieza, m, negra=False):
    """Borde suave y sin contorno blanco: en la orilla de la figura, los pixeles claros (mezcla de la línea
    del dibujo con el fondo blanco) se vuelven semitransparentes y se les quita el blanco del color."""
    from PIL import ImageFilter
    m = ndimage.binary_opening(m, iterations=1)
    dist = ndimage.distance_transform_edt(m)
    orilla = (dist > 0) & (dist <= 4)
    c = np.asarray(pieza.convert("RGB")).astype(np.float32)
    mn = c.min(axis=2)
    # cuánto de "figura" tiene cada pixel de la orilla: blanco puro = 0, línea oscura = 1
    a = np.ones(m.shape, np.float32)
    if not negra:
        a[orilla] = np.clip((248 - mn[orilla]) / 90, 0, 1)
    else:  # sobre negro la orilla es la línea negra del dibujo: se deja y solo se suaviza
        orilla[:] = False
    a[~m] = 0
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
    a[dist > 4] = 1
    # se le quita el blanco al color de la orilla (c = a*figura + (1-a)*blanco)
    k = np.maximum(a, 0.35)[..., None]
    limpio = np.clip((c - 255 * (1 - k)) / k, 0, 255)
    c = np.where(orilla[..., None], limpio, c)
    out = np.dstack([c, a * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def guardar(carpeta, hojas):
    out = carpeta / "sprites"
    out.mkdir(exist_ok=True)
    for viejo in list(out.glob("*.png")) + list(out.glob("*.webp")):  # se rehace todo para que no queden poses de una corrida anterior
        viejo.unlink()
    manifiesto = {}
    for im, poses, ref in hojas:
        if ref not in poses:
            continue
        b = poses[ref]["box"]
        escala = ALTO_QUIETO / (b[1] - b[0])
        ESCALA.setdefault(str(carpeta), escala)
        rgba = im.convert("RGBA")
        for pose, p in poses.items():
            if pose in AJUSTES.get(carpeta.name, {}).get("quitar", []):  # cuadro que se descarta (tapado por un letrero)
                continue
            if pose in manifiesto:  # la primera hoja manda
                continue
            y0, y1, x0, x1 = p["box"]
            pieza = rgba.crop((x0, y0, x1, y1))
            m = p["m"].copy()
            cut = max(0, int(p["base"] + 6 - y0))  # por debajo de la línea de los pies solo queda el cuerpo (no sombras ni trozos de la fila de abajo)
            m[cut:] &= p["mm"][cut:]
            if pose == "throw":  # restos del aura de la pose de abajo junto a los pies
                c = np.asarray(pieza.convert("RGB")).astype(np.int16)
                r, g, b = c[..., 0], c[..., 1], c[..., 2]
                aura = ((b > 190) & (r < 230) & (b - r > 25)) | ((r > 200) & (g > 170) & (b < 215) & (r - b > 30))
                zona = np.zeros_like(m)
                zona[int(m.shape[0] * 0.75):] = True
                m &= ~(ndimage.binary_dilation(aura, iterations=1) & zona)
                lab2, n2 = ndimage.label(m & zona)
                if n2:
                    tam = ndimage.sum(m & zona, lab2, np.arange(1, n2 + 1))
                    m &= ~np.isin(lab2, [i + 1 for i, t in enumerate(tam) if t < 300])
            pieza = quitar_halo(pieza, m, p.get("negra", False))
            w, h = max(1, round((x1 - x0) * escala)), max(1, round((y1 - y0) * escala))
            pieza = pieza.resize((w, h), Image.LANCZOS)
            pieza.save(out / f"{pose}.webp", quality=90, method=4)  # WebP: 4 veces más liviano que PNG, con transparencia
            manifiesto[pose] = {"w": w, "h": h, "ax": round((p["cabeza_x"] - x0) * escala, 1), "ay": round((p["base"] - y0) * escala, 1)}
    (out / "poses.json").write_text(json.dumps(manifiesto, indent=1), encoding="utf-8")
    return manifiesto


# nombre que se ve en el juego para cada skin (carpeta dentro de la del personaje); si no está, se usa el nombre de la carpeta
SKIN_NOMBRES = {"skindavid": "Conecto"}


def procesar(carpeta):
    aj = AJUSTES.get(carpeta.name, {})
    fotos = sorted(f for ext in ("*.jpg", "*.jpeg", "*.png") for f in carpeta.glob(ext) if f.name.lower() not in aj.get("ignorar", []))
    if not fotos:
        return None
    hojas = [cortar_hoja(f) for f in fotos]
    hojas.sort(key=lambda h: 0 if "prep" in h[1] else 2 if h[2] != "idle" else 1)  # la hoja de salto y carrera manda en correr y quieto
    m = guardar(carpeta, hojas)
    if aj.get("tubo"):
        cortar_tubo(carpeta, aj["tubo"], m)
    if aj.get("tarjeta"):  # foto del cuadro de escoger personaje: la parte de arriba (cabeza y pecho), sin cambiarla
        foto = next(f for f in carpeta.iterdir() if f.name.lower() == aj["tarjeta"])
        im = Image.open(foto).convert("RGB")
        w, h = im.size
        im = im.crop((0, 0, w, min(h, int(w * 1.25))))
        im.thumbnail((320, 400), Image.LANCZOS)
        im.save(carpeta / "sprites" / "tarjeta.webp", quality=88, method=4)
        TARJETAS[carpeta.name] = carpeta.name + "/sprites/tarjeta.webp"
    return m


TARJETAS = {}
ESCALA = {}


def cortar_tubo(carpeta, cfg, manifiesto):
    """Cuadros de meterse a un tubo: solo lo que está por encima del borde del tubo (cabeza, hombros y manos).
    El punto de apoyo (ay) es el borde del tubo, así el juego los pone justo encima del tubo 3D."""
    foto = next(f for f in carpeta.iterdir() if f.name.lower() == cfg["hoja"])
    im = Image.open(foto).convert("RGB")
    rgb = np.asarray(im).astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    verde_fuerte = (g > 110) & (g - r > 45) & (g - b > 45)
    verdoso = (g.astype(int) - np.maximum(r, b) > 15) | ((g.astype(int) - np.maximum(r, b) > 5) & (rgb.min(axis=2) > 110))  # tubo y rayos de luz verdes (también los pálidos)
    fondo = mascara_fondo(rgb)
    escala = ESCALA[str(carpeta)]
    for nombre, x0, x1, y0, y1 in cfg["cuadros"]:
        filas = verde_fuerte[y0:y1, x0:x1].sum(axis=1)
        borde = int(np.argmax(filas > 0.45 * (x1 - x0)))  # primera fila con mucho verde = borde del tubo
        corte = max(1, borde - 5)
        m = ~fondo[y0:y1, x0:x1] & ~verdoso[y0:y1, x0:x1]
        m[corte:] = False
        m = ndimage.binary_opening(m, iterations=1)
        lab, n = ndimage.label(m)
        if n == 0:
            continue
        tam = ndimage.sum(m, lab, np.arange(1, n + 1))
        m = np.isin(lab, [i + 1 for i, t in enumerate(tam) if t > 150])
        ys, xs = np.where(m)
        top, left, right = ys.min(), xs.min(), xs.max() + 1
        pieza = Image.fromarray(rgb[y0:y1, x0:x1].astype(np.uint8)).crop((left, top, right, corte))
        pieza = quitar_halo(pieza, m[top:corte, left:right])
        w, h = max(1, round((right - left) * escala)), max(1, round((corte - top) * escala))
        pieza.resize((w, h), Image.LANCZOS).save(carpeta / "sprites" / f"{nombre}.webp", quality=90, method=4)
        centro = (x1 - x0) / 2  # el centro del tubo
        manifiesto[nombre] = {"w": w, "h": h, "ax": round((centro - left) * escala, 1), "ay": round((corte - top) * escala, 1)}
    (carpeta / "sprites" / "poses.json").write_text(json.dumps(manifiesto, indent=1), encoding="utf-8")


if __name__ == "__main__":
    listos, skins = [], {}
    for carpeta in sorted(p for p in RAIZ.iterdir() if p.is_dir()):
        m = procesar(carpeta)
        if m is None:
            print(carpeta.name, "(sin foto todavía)")
            continue
        print(carpeta.name, sorted(m))
        if "idle" in m:
            listos.append(carpeta.name)
        # skins: cada subcarpeta con su hoja (por ejemplo superdavid/skindavid) es otra apariencia del mismo personaje
        for sub in sorted(q for q in carpeta.iterdir() if q.is_dir() and q.name != "sprites"):
            ms = procesar(sub)
            if ms and "idle" in ms:
                print("  skin", sub.name, sorted(ms))
                skins.setdefault(carpeta.name, []).append({"id": sub.name, "nombre": SKIN_NOMBRES.get(sub.name, sub.name.capitalize())})
    # el juego solo descarga los personajes de esta lista (así no pide archivos que todavía no existen)
    (RAIZ / "listos.json").write_text(json.dumps(listos, ensure_ascii=False), encoding="utf-8")
    (RAIZ / "tarjetas.json").write_text(json.dumps(TARJETAS, ensure_ascii=False), encoding="utf-8")
    (RAIZ / "skins.json").write_text(json.dumps(skins, ensure_ascii=False), encoding="utf-8")
    # versión de las fotos: el juego la lee siempre fresca y la pega a cada descarga, así el navegador no usa fotos viejas
    import hashlib
    h = hashlib.md5()
    for f in sorted(RAIZ.rglob("*")):
        if f.is_file() and f.suffix in (".json", ".webp") and f.name != "version.json":
            h.update(f.relative_to(RAIZ).as_posix().encode()); h.update(f.read_bytes())
    (RAIZ / "version.json").write_text(json.dumps({"v": h.hexdigest()[:10]}), encoding="utf-8")
