"""Ficha de cada producto del catálogo: qué forma tiene y dónde va cada pieza.

Las medidas del núcleo NO están aquí: salen del nombre del producto en
`data/catalog.json` (véase `medidas.py`). Lo que sigue se describió mirando la foto
del repuesto: hacia dónde corren los tubos, qué tanques lleva y sus tomas.

Radiadores `R(tubos, orientación, a, b, ...)` e intercoolers `I(...)`:

- tubos: "h" horizontales (tanques a los lados) o "v" verticales (arriba y abajo).
- orientación: "A" apaisado (la medida mayor es el ancho) o "P" parado.
- `a` es el tanque izquierdo o el superior; `b`, el derecho o el inferior.

Cada tanque se escribe como una lista separada por `;`. Las posiciones van de 0 a 1
a lo largo del tanque (de abajo arriba, o de izquierda a derecha) y las medidas en mm:

    perfil 0:20 .5:80 1:20     cuánto sobresale el tanque en cada posición
    boca .9 r30 l50 azul       toma con radio, largo y color de la tapa (o abierta)
    via 40,90,0 80,105,20 …    tubo curvo: hacia fuera (mm), altura (%), hacia delante (mm)
    tapon, aceite, ojal, bloque, grifo, sensor, gancho, vaso, filtro, pie

Las direcciones de una boca son `frente` (por defecto), `fuera`, `arriba`, `abajo` y
`diagonal`. Los colores: azul, celeste, roja, negra, blanca, gris, verde, amarilla.
"""

FICHAS = {}


def _ficha(numero, familia, **datos):
    FICHAS[str(numero)] = {"familia": familia, **datos}


def R(numero, tubos, orientacion, a, b, **extra):
    _ficha(numero, "radiador", tubos=tubos, orientacion=orientacion, a=a, b=b, **extra)


def I(numero, orientacion, cantidad, a, b, tubos="h", **extra):  # noqa: E743
    _ficha(numero, "intercooler", tubos=tubos, orientacion=orientacion, cantidad=cantidad, a=a, b=b, **extra)


def C(numero, cantidad, **extra):
    _ficha(numero, "condensador", orientacion=extra.pop("orientacion", "A"), cantidad=cantidad, **extra)


def P(numero, **extra):
    _ficha(numero, "placas", **extra)


def E(numero, forma, **extra):
    _ficha(numero, "especial", forma=forma, **extra)


# --- Freightliner ---------------------------------------------------------------------
# 5719, 5721, 5722, 5790 y 6031 tienen su propio modelo en `radiadores.py`.
R(5720, "h", "A", "boca .955 r30 l46 abierta; boca .045 r27 l40 negra",
  "boca .955 r27 l40 negra; boca .045 r31 l46 abierta; grifo 0")
R(5723, "h", "A", "boca .88 r31 l60 negra; aceite .76; aceite .46; tapon .22 r30; tapon .62 r16; ojal 0; ojal 1",
  "sensor .93; bloque .72 l90; bloque .5 l70; boca .08 r35 l64 abierta; ojal -.02; gancho .02 o60", sellos=.62)
I(5724, "A", 30, "perfil 0:12 .30:44 .62:96 .82:56 1:12; boca .62 o74 r40 l52 abierta",
  "perfil 0:14 .16:96 .5:58 1:16; boca .17 o74 r40 l52 abierta; gancho 1.03 o12; gancho -.03 o12")
I(5725, "A", 15, "perfil 0:12 .3:44 .62:84 1:96; boca .86 o62 r42 l50 roja; gancho 1.08 o40; gancho .32 o92",
  "perfil 0:12 .3:62 .62:92 1:60; boca .66 o62 r42 l50 roja; gancho 1.04 o40; gancho .2 o72")
I(5726, "P", 36, "perfil 0:46 1:50; via 24,92,0 22,104,6 -4,115,34 -12,118,86 r44 abierta; gancho .06 o62; gancho .97 o56",
  "perfil 0:20 .6:32 .9:52 1:34; boca .9 o40 r42 l64 abierta; gancho .74 o52; pie 0 o10", acabado="pintado")
I(5727, "A", 40, "perfil 0:24 .5:62 .84:112 1:48; boca .84 o84 r43 l56 azul; placa",
  "perfil 0:26 .3:70 .64:126 .86:74 1:26; boca .64 o92 r43 l56 azul; placa")
C(5728, 34, brazos="negro", colector=20, tomas="tubo der .86 .35")
E(5729, "bidon", tapa="negra", cuerpo="rosado", etiqueta="rosada")
E(5730, "bidon", tapa="roja", cuerpo="negro", etiqueta="roja")

# --- International --------------------------------------------------------------------
R(5733, "h", "A", "liso; boca .87 r27 l48 negra", "boca .17 r27 l54 negra; sensor .94")
R(5734, "h", "A", "liso; boca .80 r29 l52 celeste; sensor .04", "boca .28 r29 l52 celeste; tapon .91 r10; tapon .1 r9")
R(5735, "h", "A", "liso; boca .80 r29 l54 azul; tapon .13 r9; tapon .05 r9",
  "liso; boca .27 r29 l54 azul; tapon .95 r9; tapon .87 r9; tapon .1 r9")
R(5736, "h", "P", "perfil 0:78 1:78; boca .36 o46 r32 l46 celeste",
  "perfil 0:78 1:78; boca .36 o46 r32 l46 celeste; grifo .03; pie 1 o50")
R(5737, "h", "A", "boca .88 r25 l58 azul", "perfil 0:52 1:40; boca .13 r26 l56 abierta; ojal 1.0", sellos=.62)
I(5738, "A", 30, "perfil 0:24 .3:46 .6:58 1:20; via 34,38,8 66,62,34 96,84,74 r42 negra; pie 0 o14; gancho 1.03 o14",
  "perfil 0:26 .3:62 .6:46 1:20; via 38,32,8 72,56,34 104,76,74 r42 negra; pie 0 o14; gancho 1.03 o14", acabado="negro")
I(5739, "A", 14, "perfil 0:26 .4:46 1:76; via 34,62,0 78,80,16 116,84,58 r45 azul; gancho .4 o64",
  "perfil 0:54 1:44; boca .42 o44 r43 l58 azul; gancho 1 o40; gancho 0 o30")
I(5740, "A", 13, "perfil 0:14 .5:46 1:72; via 38,70,0 84,96,18 124,106,62 r43 azul; gancho .62 o64",
  "perfil 0:30 .5:72 1:40; boca .46 o64 r42 l58 azul; gancho 1 o28; gancho 0 o22")
I(5741, "A", 11, "perfil 0:26 .5:44 1:62; via 34,60,0 62,90,14 92,116,52 r41 abierta; pie 0 o14",
  "perfil 0:34 .55:66 1:34; boca .58 o50 r42 l54 roja; pie 0 o10")
I(5742, "A", 28, "perfil 0:12 .16:48 .55:112 .84:70 1:14; boca .62 o76 r42 l50 azul; placa; gancho 1.05 o10; gancho -.05 o10",
  "perfil 0:12 .16:46 .5:92 .84:58 1:14; boca .58 o58 r42 l50 azul; placa; gancho 1.05 o10; gancho -.05 o10")
C(5743, 36, colector=22, puntas=True, tomas="codo der .82; codo der .1")

# --- Iveco ----------------------------------------------------------------------------
R(5744, "h", "A", "liso; perfil 0:44 1:46; boca .15 r28 l50 azul", "boca .85 r28 l50 azul; bloque .5 l120; ojal .06", sellos=0)
for _numero in (5745, 5746, 5747):
    R(_numero, "h", "A", "liso; perfil 0:46 .8:48 1:30; boca .83 r27 l52 azul",
      "perfil 0:58 .5:46 1:44; boca .2 r27 l52 azul; bloque .66 l40; bloque .33 l40")
I(5748, "A", 17, "perfil 0:14 .5:62 .95:74 1:52; boca .94 o72 r42 l74 abierta; poste -.12 1.16; gancho .72 o86",
  "perfil 0:14 .5:62 .95:74 1:52; boca .94 o72 r42 l74 abierta; poste -.12 1.16; gancho .72 o86")
for _numero in (5777, 5779):
    I(_numero, "P", 46, "perfil 0:42 .28:44 .50:112 .66:58 .74:44 1:42; boca .49 o92 r44 l54 azul; poste -.06 1.12",
      "perfil 0:42 .28:44 .50:112 .66:58 .74:44 1:42; boca .49 o92 r44 l54 abierta; poste -.06 1.12")
I(5778, "A", 11, "perfil 0:22 .6:48 1:62; via 40,70,0 74,84,18 92,90,50 r33 abierta; gancho 0 o24; gancho 1.02 o30",
  "perfil 0:22 .6:46 1:60; via 40,80,0 74,96,18 92,102,50 r33 abierta; gancho .02 o30; gancho 1.06 o30", acabado="plastico")

# --- Kenworth -------------------------------------------------------------------------
R(5781, "v", "P", "metal; perfil 0:52 1:52; boca .10 r34 l90 abierta arriba; vaso .56 l430 negro",
  "metal; perfil 0:50 1:50; boca .76 r34 l70 abierta abajo", marco="cartelas", soportes=.60, paso=11, acabado="grafito")
R(5782, "h", "P", "boca .27 r30 l74 azul fuera; ojal .9; ojal .04", "boca .68 r32 l62 azul; ojal .95; ojal .04; sensor .3", sellos=.7)
R(5783, "h", "A", "perfil 0:62 .3:54 1:42; boca .19 r31 l70 azul diagonal; ojal .99; ojal .8; ojal .01",
  "perfil 0:46 1:44; boca .80 r31 l58 azul; bloque .32 l60; ojal .99; ojal .01; ojal .68", sellos=.6)
R(5784, "h", "A", "perfil 0:62 .3:54 1:42; boca .29 r31 l70 azul diagonal; ojal .99; ojal .8; ojal .01",
  "perfil 0:46 1:44; boca .74 r31 l58 azul; bloque .3 l60; ojal .99; ojal .01; ojal .62", sellos=.6)
I(5785, "A", 30, "perfil 0:22 .4:58 .8:62 1:36; via 40,48,10 62,76,30 72,98,64 r43 celeste; gancho 0 o24",
  "perfil 0:30 .4:56 .75:92 1:34; via 54,66,8 92,72,34 124,78,76 r46 celeste; gancho 1.03 o22", acabado="negro")
I(5786, "A", 30, "perfil 0:34 .6:44 1:34; via 28,44,6 56,72,24 92,100,48 110,112,62 r44 celeste; gancho 0 o26; gancho 1.02 o16",
  "perfil 0:34 .6:44 1:34; via 28,48,6 44,78,24 60,106,44 68,122,56 r44 celeste; gancho 0 o30; gancho 1.02 o16",
  acabado="grafito")
I(5787, "A", 38, "perfil 0:34 .4:52 .8:92 1:52; via 46,56,6 92,78,28 132,88,72 r45 azul; gancho 1.03 o60; gancho .3 o60",
  "perfil 0:34 .4:56 .8:96 1:52; via 46,62,6 88,82,28 116,92,72 r45 azul; gancho 1.04 o50; gancho .36 o74")
I(5788, "P", 36, "perfil 0:40 .5:52 .85:86 1:60; via 44,62,6 78,86,26 104,97,66 r45 azul; gancho 1.05 o50; pie 0 o20",
  "perfil 0:42 .5:52 .9:64 1:50; via 34,66,6 46,92,24 62,110,56 r45 azul; gancho .2 o54")

# --- Mack -----------------------------------------------------------------------------
R(5789, "h", "A", "perfil 0:50 .3:56 1:44; boca .20 r31 l48 blanca; aceite .36; aceite .72; tapon .54 r14; ojal 0; ojal 1",
  "perfil 0:44 1:50; boca .90 r31 l48 blanca; bloque .56 l30; bloque .24 l30; ojal .02; ojal 1")
I(5791, "A", 38, "perfil 0:34 .35:46 .8:104 1:76; via 56,66,4 98,82,26 128,90,68 r45 azul; gancho 1.03 o30; gancho .22 o44",
  "perfil 0:34 .35:46 .8:98 1:70; via 52,72,4 88,90,26 118,98,68 r45 azul; gancho 1.05 o40; gancho .3 o50")

# --- Scania ---------------------------------------------------------------------------
R(5853, "h", "P", "metal; perfil 0:44 1:48; via 24,94,0 26,102,0 52,107,0 62,104,0 r24 abierta; boca .72 r17 l46 abierta fuera; placa .74; placa .06",
  "metal; perfil 0:44 1:48; via 24,94,0 26,102,0 52,107,0 62,104,0 r24 abierta; boca .78 r17 l46 abierta fuera; placa .8; placa .12",
  fajas=(.24, .78), acabado="pintado")
R(5854, "h", "P", "perfil 0:56 .2:44 1:42; boca .075 r32 l44 abierta", "perfil 0:46 .8:50 1:58; boca .94 r32 l44 abierta",
  marco="placas")
R(5855, "h", "A", "liso; perfil 0:62 .22:44 1:30; boca .1 r31 l52 negra", "liso; perfil 0:30 .78:44 1:62; boca .92 r31 l52 negra",
  marco="negro", fajas=(.52,))
for _numero in (5856, 5857, 5858):
    R(_numero, "h", "A", "perfil 0:52 1:46; boca .09 r31 l50 negra; ojal .99; ojal .76; ojal 0; ojal .22",
      "perfil 0:52 1:52; boca .91 r31 l50 negra; ojal .99; ojal .24; ojal 0; bloque .6 l70", marco="negro")
R(5859, "h", "P", "perfil 0:54 1:44; boca .08 r32 l50 negra; ojal .99; ojal .74; ojal 0; ojal .22",
  "perfil 0:46 1:56; boca .95 r32 l56 azul; bloque .7 l80; bloque .3 l110; ojal .03", marco="negro")
for _numero in (5860, 5861, 5862):
    R(_numero, "h", "A", "perfil 0:40 .36:64 .5:44 1:44; boca .38 r31 l50 negra; ojal 1; ojal .8; ojal .12; ojal 0",
      "perfil 0:44 .7:50 .88:62 1:46; boca .885 r32 l56 azul; ojal 1; ojal .3; ojal 0; sensor .8", marco="negro")
R(5863, "h", "A", "perfil 0:62 .3:44 1:42; boca .10 r32 l60 roja diagonal; ojal .84; ojal .6",
  "perfil 0:58 .3:46 1:52; boca .93 r32 l54 roja; bloque .74 l28; bloque .34 l28; ojal .16", marco="negro")
for _numero in (5864, 5865):
    R(_numero, "h", "A", "perfil 0:64 .3:44 1:44; boca .09 r33 l60 roja diagonal; bloque .84 l40; bloque .28 l24; ojal .92",
      "perfil 0:62 .3:48 1:44; boca .81 r33 l54 roja; bloque .28 l34; bloque .92 l30; ojal .14", marco="negro")
I(5866, "A", 40, "perfil 0:20 .5:54 .85:88 1:78; via 48,92,0 44,106,4 14,114,8 -8,116,10 r42 brida; boca .72 o78 r14 l40 abierta fuera; gancho 0 o18; gancho .24 o44",
  "perfil 0:20 .5:54 .85:88 1:78; via 48,92,0 44,106,4 14,114,8 -8,116,10 r42 brida; boca .76 o78 r14 l40 abierta fuera; gancho 0 o18; gancho .24 o44",
  acabado="pintado")
I(5867, "A", 46, "perfil 0:22 .5:44 1:58; via 36,94,0 38,106,4 16,115,14 -6,117,20 r40 azul; gancho .12 o36; gancho .36 o46; gancho .62 o54; gancho .84 o62",
  "perfil 0:22 .5:44 1:58; via 36,94,0 38,106,4 16,115,14 -6,117,20 r40 azul; gancho .12 o36; gancho .36 o46; gancho .62 o54; gancho .84 o62")
I(5868, "A", 24, "perfil 0:28 .3:32 .5:62 .7:32 1:28; via 40,50,0 78,50,10 104,50,44 r42 abierta; pie 0 o14",
  "perfil 0:28 .3:32 .5:62 .7:32 1:28; via 40,52,0 78,52,10 100,52,44 r42 abierta; pie 0 o14")
I(5869, "A", 26, "perfil 0:34 .7:42 1:52; via 30,88,0 40,104,6 52,116,18 r38 abierta; gancho .3 o50",
  "perfil 0:40 .3:62 .6:52 1:34; via 44,30,0 82,34,14 108,40,52 r44 abierta; gancho .02 o60; gancho .16 o66; gancho .9 o44")
I(5870, "A", 30, "perfil 0:36 1:36; via 20,94,0 20,108,4 40,116,14 58,115,34 r40 abierta; gancho .12 o46; pie 0 o20",
  "perfil 0:36 1:36; via 20,94,0 20,108,4 40,118,14 58,120,34 r40 abierta; gancho .16 o46; pie 0 o20")
I(5871, "A", 30, "perfil 0:34 .5:48 1:54; via 32,94,0 34,108,4 8,116,14 -12,116,22 r40 azul; gancho .06 o40",
  "perfil 0:34 .5:48 1:54; via 32,94,0 34,108,4 8,116,14 -12,116,22 r40 azul; gancho .06 o40; gancho .5 o48")
I(5872, "A", 36, "perfil 0:32 .5:42 1:40; via 24,94,0 20,110,0 -40,117,6 -130,121,14 -190,134,24 -214,150,30 r38 azul; gancho .78 o46; gancho .06 o56",
  "perfil 0:32 .5:42 1:40; via 24,94,0 18,108,6 2,122,18 -14,136,28 r40 azul; gancho .72 o44; gancho .1 o56")
I(5873, "A", 48, "perfil 0:30 .4:52 1:48; via 30,94,0 20,105,0 -40,112,8 -110,115,26 -150,116,78 r40 abierta; gancho .74 o50; gancho .06 o54",
  "perfil 0:30 .4:52 1:48; via 30,94,0 16,107,4 -20,116,22 -52,120,78 r40 abierta; gancho .74 o50; gancho .06 o54")
for _numero in (5874, 5875):
    I(_numero, "A", 50, "perfil 0:34 .5:40 1:42; via 24,94,0 16,107,0 -44,114,8 -110,117,26 -150,118,74 r38 roja; gancho .06 o56",
      "perfil 0:34 .5:44 1:44; via 24,94,0 10,108,4 -30,118,22 -62,123,74 r38 roja; gancho .8 o50; gancho .22 o46; gancho .06 o42")
I(5876, "A", 36, "perfil 0:34 .35:36 .74:92 1:34; boca .76 o74 r36 l54 abierta; gancho .9 o44; gancho 0 o30",
  "perfil 0:32 .35:36 .78:96 1:36; boca .80 o80 r36 l54 abierta; gancho 1 o30; gancho .16 o66")
I(5877, "A", 42, "perfil 0:34 .3:32 .68:102 .92:34 1:30; boca .68 o78 r37 l54 abierta; gancho 1 o24; gancho .1 o40",
  "perfil 0:34 .3:32 .70:102 .92:34 1:30; boca .70 o78 r37 l54 abierta; gancho 1 o24; gancho .12 o42")
I(5878, "A", 46, "perfil 0:46 .2:52 .5:112 .74:58 1:26; boca .5 o84 r37 l54 abierta; gancho 1.02 o12; gancho .1 o62",
  "perfil 0:44 .2:46 .54:112 .78:54 1:26; boca .54 o84 r37 l54 abierta; gancho 1.06 o12; gancho .2 o56")
I(5879, "A", 7, "perfil 0:52 1:52; boca .62 r17 l58 abierta fuera", "perfil 0:22 1:22", pestana=True)
C(5880, 17, acabado="negro", colector=30, tomas="tubo izq .45 fuera; tubo der .92 fuera", lengüetas="esquinas")
P(5881, contorno="redondeado", largo=310, ancho=128, placas=30, paso=2.6, metal="bronce",
  tomas="ne r25 negra l30; nw r25 negra l30; se r25 negra l30; sw r25 negra l30")
P(5882, contorno="barco", largo=300, ancho=80, placas=8, paso=6.2, metal="cobre", abierto=True, hoyuelos=(13, 4),
  bridas="barco", tomas="e r9 agujero; w r9 agujero")
P(5913, contorno="redondeado", largo=320, ancho=126, placas=30, paso=2.6, metal="bronce",
  tomas="nw r18 brida; sw r27 abierta l18; ne r27 abierta l18; se r18 brida")
P(5914, contorno="redondeado", largo=330, ancho=140, placas=32, paso=2.6, metal="bronce", refuerzos=True,
  tomas="nw r9 agujero; sw r28 abierta l12; ne r28 abierta l12; se r9 agujero", soporte="ne")
P(5915, contorno="redondeado", largo=300, ancho=140, placas=34, paso=2.4, metal="cobre", base="orejas",
  tomas="nw r11 rombo; sw r27 abierta l18; ne r27 abierta l18; se r11 rombo")
P(5916, contorno="redondeado", largo=300, ancho=134, placas=34, paso=2.4, metal="cobre", base="orejas",
  tomas="nw r11 rombo; sw r26 abierta l16; ne r26 abierta l16; se r11 rombo")
P(5917, contorno="barco", largo=330, ancho=88, placas=9, paso=6, metal="bronce", abierto=True, hoyuelos=(13, 6),
  bridas="barco", tomas="e r12 agujero; w r12 agujero")
P(5918, contorno="barco", largo=320, ancho=84, placas=9, paso=6, metal="cobre", abierto=True, hoyuelos=(9, 4),
  tomas="e r11 rombo amarilla; w r11 rombo amarilla")
E(5919, "carcasa_tubular")
P(5920, contorno="redondeado", largo=250, ancho=88, placas=9, paso=5, metal="bronce", abierto=True, hoyuelos=(9, 6),
  base="orejas", tomas="e r13 domo; w r13 domo")
P(5921, contorno="redondeado", largo=320, ancho=132, placas=32, paso=2.6, metal="bronce",
  tomas="nw r10 rombo; sw r27 abierta l14; ne r27 abierta l14; se r10 rombo", soporte="ne")
E(5922, "carcasa_filtro")
E(5923, "carcasa_enfriador")
C(5924, 30, colector=22, lengüetas="lados", tomas="codo izq .8; codo izq .06")

# --- Volvo ----------------------------------------------------------------------------
R(5925, "h", "A", "liso; perfil 0:40 1:46; boca .22 r27 l52 abierta", "liso; perfil 0:58 .6:84 .8:84 1:56; boca .74 r28 l58 abierta; ojal 1.02")
R(5926, "h", "A", "perfil 0:34 .4:64 .8:60 1:30; boca .79 r31 l56 azul",
  "perfil 0:34 .6:42 .8:58 1:36; boca .72 r31 l56 azul; gancho .6 o62; gancho .48 o56; ojal 1; ojal .22; ojal 0")
R(5927, "h", "A", "perfil 0:34 .4:64 .82:60 1:30; boca .81 r31 l56 azul",
  "perfil 0:34 .6:42 .8:58 1:36; boca .69 r31 l56 azul; gancho .58 o62; gancho .48 o56; ojal 1; ojal .22; ojal 0")
R(5928, "h", "A", "perfil 0:40 .28:62 .6:46 1:40; boca .28 r31 l54 abierta; ojal 1; ojal 0; gancho .4 o56",
  "perfil 0:40 .24:64 .5:44 1:38; boca .24 r31 l54 abierta; ojal 1; ojal .12; ojal .94")
R(5929, "h", "A", "perfil 0:46 .28:60 .5:44 1:42; boca .30 r31 l48 negra", "perfil 0:52 .14:60 .4:48 1:40; boca .14 r31 l48 negra; bloque .7 l60",
  marco="negro", apoyos=True)
R(5930, "h", "A", "perfil 0:44 .8:60 1:44; boca .80 r31 l54 azul; ojal 1", "perfil 0:42 .66:60 .8:44 1:40; boca .68 r29 l62 negra fuera",
  marco="negro", apoyos=True, asas=True)
R(5931, "h", "A", "perfil 0:46 1:46; boca .71 r31 l48 negra; grifo .93; bloque .96 l70; bloque .1 l60",
  "perfil 0:46 1:46; boca .21 r32 l50 negra; bloque .95 l80; bloque .06 l70")
R(5932, "h", "A", "perfil 0:36 .3:44 .8:60 1:44; boca .83 r31 l50 negra; ojal .97",
  "perfil 0:40 .5:48 .82:58 1:46; boca .85 r31 l50 negra; bloque .1 l70; ojal .98; ojal .66")
R(5933, "v", "P", "perfil 0:52 1:56; boca .79 r30 l58 negra arriba; tapon .2 r12", "perfil 0:46 1:46; boca .24 r28 l60 negra abajo; pie .78 o24",
  marco="negro", soportes=.70)
R(5934, "h", "A", "liso; perfil 0:42 .8:58 1:40; boca .85 r30 l46 negra",
  "perfil 0:44 1:42; boca .19 r30 l50 negra; tapon .03 r13; ojal .98")
R(5935, "h", "A", "perfil 0:38 .5:62 .8:58 1:34; boca .76 r32 l54 azul; ojal 0",
  "perfil 0:40 1:42; boca .70 r32 l54 azul; aceite .56; aceite .26; ojal 1; ojal .02; ojal .16")
I(5936, "A", 34, "perfil 0:52 .55:58 .8:66 1:34; via 44,72,0 82,86,14 104,93,54 r40 azul; gancho .1 o62; gancho .78 o70",
  "perfil 0:34 .22:66 .5:60 1:52; via 44,28,0 82,16,14 104,10,54 r40 azul; gancho .92 o60; gancho .28 o70")
I(5937, "P", 34, "perfil 0:22 .26:56 .5:86 .74:34 1:16; via 60,46,0 92,54,14 112,57,50 r41 abierta; pie 0 o16; poste 0 1.05",
  "perfil 0:26 .28:52 .5:86 .74:34 1:16; via 60,46,0 92,53,14 108,55,50 r41 abierta; pie 0 o16; poste 0 1.05")
I(5938, "A", 40, "perfil 0:46 .16:62 .4:40 1:28; via 44,18,0 96,12,16 134,11,56 r43 abierta; gancho .5 o44; gancho .42 o44; gancho .58 o44",
  "perfil 0:34 .5:44 .84:66 1:46; via 44,84,0 88,96,16 112,100,56 r43 abierta; gancho .48 o66; gancho 0 o44")
I(5939, "A", 48, "perfil 0:46 .2:66 .5:40 1:32; via 46,22,0 88,17,16 116,16,56 r43 abierta; gancho .56 o56; gancho .88 o46",
  "perfil 0:34 .5:46 .8:66 1:42; via 46,78,0 84,86,16 110,88,56 r43 abierta; gancho .56 o58")
I(5940, "A", 48, "perfil 0:40 .24:78 .42:44 1:36; boca .24 o78 r43 l56 negra; gancho .92 o50; gancho .36 o56",
  "perfil 0:52 .5:50 .82:64 1:46; via 44,78,0 74,86,14 90,88,54 r42 negra; gancho .6 o58")
I(5941, "A", 44, "perfil 0:46 .2:66 .4:44 1:44; via 46,22,0 92,16,16 118,14,56 r42 abierta; placa",
  "perfil 0:34 .5:52 .84:68 1:36; via 46,78,0 86,86,16 112,88,56 r42 abierta; gancho 1 o24; gancho .06 o30")
I(5971, "A", 28, "perfil 0:46 1:52; via 32,88,0 36,102,6 44,110,30 r36 abierta; gancho 0 o30",
  "perfil 0:52 1:46; via 30,90,0 40,106,4 72,114,14 84,126,18 r38 abierta; pie 0 o30")
I(5972, "A", 18, "perfil 0:34 .5:44 1:46; via 26,86,0 46,104,6 82,116,20 98,132,34 r42 abierta; gancho 0 o36",
  "perfil 0:32 .5:42 .85:66 1:40; via 44,80,0 70,90,14 82,93,54 r42 abierta; gancho .3 o56; gancho 1.03 o40")
I(5973, "P", 28, "perfil 0:40 1:40; via 22,94,0 22,104,6 24,111,30 26,112,80 r48 abierta; gancho .06 o50; gancho 1.08 o-34",
  "perfil 0:40 1:40; via 22,94,0 18,104,6 10,112,30 6,113,80 r48 abierta; gancho .1 o52; gancho 1.1 o78")
I(5974, "A", 50, "perfil 0:52 .16:66 .4:40 .7:34 1:26; via 46,16,0 80,8,16 98,6,56 r42 azul; gancho .72 o44; gancho -.02 o40",
  "perfil 0:26 .4:36 .84:66 1:46; via 44,84,0 66,95,14 78,98,56 r42 abierta; gancho .28 o46")
C(5975, 34, largo=900, alto=390, espesor=20, colector=22, lengüetas="esquinas", tomas="codo izq .08; codo der 1.02")
C(5976, 34, colector=22, lengüetas="esquinas", tomas="codo izq .08; codo der .98")
C(5977, 28, largo=800, alto=330, espesor=25, acabado="negro", colector=26, brazos="cortos", tomas="codo izq .1; codo der .84")
P(5978, contorno="redondeado", largo=250, ancho=150, placas=30, paso=2.6, metal="acero",
  tomas="nw r26 rombo; sw r17 rombo; ne r17 rombo; se r26 rombo")
C(5979, 28, acabado="negro", colector=26, brazos="cortos", tomas="codo izq .1; codo der .84")
P(5980, contorno="barco", largo=340, ancho=86, placas=9, paso=6, metal="cobre", abierto=True, hoyuelos=(13, 5),
  bridas="ovalo", tomas="e r12 agujero; w r12 agujero")
E(5981, "enfriador_bloques")
P(5982, contorno="barco", largo=350, ancho=86, placas=8, paso=6, metal="cobre", abierto=True, hoyuelos=(13, 5),
  bridas="ovalo", tomas="e r12 agujero; w r12 agujero")
P(5983, contorno="barco", largo=300, ancho=92, placas=12, paso=5, metal="oro", abierto=True, hoyuelos=(12, 7),
  bridas="barco", tomas="e r13 agujero; w r13 agujero")
E(5984, "enfriador_anular")
E(5985, "enfriador_par")
E(5986, "enfriador_cilindro", largo=520)
E(5987, "enfriador_cilindro", largo=560)
E(5988, "enfriador_capsula")

# --- Volkswagen -----------------------------------------------------------------------
R(5989, "h", "A", "liso; perfil 0:46 .16:58 .4:42 .8:58 1:40; boca .16 r29 l48 azul; tapon .82 r22; ojal .98; ojal .02",
  "perfil 0:48 1:50; boca .88 r30 l50 azul; boca .47 r27 l48 azul; tapon .2 r24; ojal .98; ojal .05")
R(5990, "h", "A", "liso; perfil 0:46 .13:60 .4:40 1:42; boca .13 r29 l50 azul; tapon .82 r18; ojal .98; ojal .02",
  "perfil 0:50 1:48; boca .86 r29 l54 azul; tapon .22 r22; ojal .98; ojal .06; sensor .5", marco="negro", fajas=(.28, .73),
  apoyos=True)
R(5991, "v", "A", "perfil 0:52 1:56; boca .14 r28 l56 azul; tapon .80 r20; ojal .02; ojal .97",
  "perfil 0:52 1:52; boca .91 r28 l54 azul; tapon .2 r20; ojal .03; ojal .98", marco="negro", soportes=.74)
R(5992, "v", "P", "metal; perfil 0:48 1:48; boca .15 r29 l52 azul", "metal; perfil 0:50 1:50; boca .84 r29 l52 azul",
  marco="cartelas", soportes=.62, barras=(.20, .74), paso=11, acabado="pintado")
R(5993, "v", "P", "metal; perfil 0:46 1:50; boca .83 r29 l54 azul; tapon .42 r11", "metal; perfil 0:50 1:46; boca .16 r29 l52 azul; boca .88 r17 l70 abierta",
  marco="cartelas", soportes=.60, barras=(.14, .52, .87), paso=11, acabado="pintado")
I(5994, "P", 36, "perfil 0:48 1:46; via 24,94,0 30,104,6 44,111,30 50,112,86 r47 abierta; gancho 0 o30; gancho 1.03 o-34",
  "perfil 0:46 1:46; via 24,94,0 14,105,6 -12,113,30 -22,114,86 r47 abierta; gancho .3 o56; gancho 1.03 o62")
I(5995, "A", 18, "perfil 0:30 .5:34 .9:70 1:44; via 44,78,0 72,92,14 88,96,56 r38 azul; gancho .72 o44; gancho 0 o32",
  "perfil 0:30 .5:34 .9:66 1:44; via 44,82,0 62,97,14 72,101,56 r38 azul; gancho .78 o44; gancho .16 o44")
I(5996, "A", 34, "perfil 0:34 .55:46 .85:82 1:40; via 54,78,0 86,86,14 100,89,56 r40 azul; gancho .34 o54",
  "perfil 0:32 .55:38 .85:62 1:40; via 44,82,0 66,90,14 76,92,56 r40 azul; gancho .4 o50; gancho 0 o28")
I(5997, "A", 28, "perfil 0:40 1:42; via 26,94,0 26,109,2 -20,119,6 -90,122,14 -140,124,30 -168,125,82 r39 azul; gancho .3 o54; gancho .86 o54",
  "perfil 0:40 1:42; via 26,94,0 20,108,4 -4,120,24 -20,124,82 r39 azul; gancho .28 o54; gancho .92 o54")
I(5998, "P", 29, "perfil 0:42 1:42; via 24,94,0 26,112,2 -4,122,6 -60,130,14 -92,136,34 -104,138,84 r40 abierta; gancho .28 o54; gancho .92 o54",
  "perfil 0:42 1:42; via 24,94,0 26,112,4 20,126,20 14,134,84 r40 abierta; gancho .3 o54; gancho .94 o56")

# --- MAN ------------------------------------------------------------------------------
R(5999, "v", "P", "perfil 0:40 1:40; boca .16 r29 l50 azul; vaso .54 l380 blanco", "perfil 0:46 1:46; boca .84 r29 l50 azul; tapon .3 r16; tapon .74 r16",
  marco="negro", paso=9)
R(6000, "v", "P", "perfil 0:40 1:40; vaso .42 l520 blanco verde", "perfil 0:46 1:46; tapon .28 r22; boca .86 r29 l46 negra",
  marco="ranuras", paso=9)
I(6032, "P", 56, "liso; perfil 0:42 .06:52 .94:52 1:42; gancho 1.02 o54; gancho -.02 o36",
  "perfil 0:66 .2:104 .48:34 .84:104 1:34; via 70,84,0 104,86,16 122,88,60 r41 abierta; via 70,20,0 104,18,16 122,17,60 r41 abierta; gancho .96 o36; gancho .08 o66")
E(6033, "enfriador_kit")
E(6034, "vaso_man")
E(6035, "panal", largo=560, alto=600, espesor=62, cantidad=32)
E(6036, "tinas")

# --- Hino -----------------------------------------------------------------------------
R(6044, "h", "A", "perfil 0:40 .8:54 1:46; boca .88 r30 l46 abierta; ojal 0", "perfil 0:46 .4:62 .9:50 1:30; boca .13 r30 l48 gris; filtro .45")
I(6045, "A", 28, "perfil 0:30 .5:44 .8:72 1:40; via 48,68,2 74,92,14 98,120,30 112,138,40 r40 azul; gancho 1.03 o14; gancho 0 o14",
  "perfil 0:22 .5:52 .82:72 1:34; via 48,72,0 78,82,14 94,86,54 r38 negra; gancho 1.03 o14; gancho 0 o14")

# --- Mercedes-Benz: radiadores ----------------------------------------------------------
R(6049, "h", "A", "perfil 0:46 .2:40 1:44; vaso_lateral .9; pie 0 o60", "perfil 0:42 1:42; boca .12 r24 l50 negra; ojal 1; ojal 0")
R(6050, "v", "A", "perfil 0:52 1:52; boca .13 r25 l56 negra arriba; sensor .88; tapon .46 r12",
  "perfil 0:52 1:52; boca .89 r25 l56 negra abajo; tapon .56 r26; bloque .2 l50", marco="esquinas", soportes=.46)
R(6051, "h", "A", "perfil 0:50 .6:44 1:46; boca .95 r26 l44 negra; pie 0 o40; gancho .78 o54",
  "perfil 0:46 1:44; boca .09 r24 l48 negra; bloque .72 l60; gancho 1.04 o30; gancho .46 o54; gancho .18 o54")
for _numero in (6052, 6053):
    R(_numero, "v", "P" if _numero == 6052 else "A", "perfil 0:56 1:56; boca .12 r26 l58 negra arriba; tapon .4 r10",
      "perfil 0:54 1:54; boca .87 r28 l44 negra; tapon .5 r16", marco="esquinas", soportes=.40)
R(6054, "v", "A", "perfil 0:38 .3:44 .5:64 .7:46 1:38; boca .49 r30 l54 azul diagonal; gancho .16 o52; gancho .8 o52",
  "perfil 0:36 1:40; boca .93 r29 l54 azul; gancho .3 o50; gancho .82 o50")
R(6055, "h", "A", "perfil 0:46 .24:54 .5:42 1:42; boca .24 r28 l44 abierta", "perfil 0:42 .8:44 1:56; boca .965 r30 l46 abierta; gancho .78 o62; gancho .24 o62; bloque .48 l40; bloque .14 l40")
R(6056, "h", "A", "liso; perfil 0:32 .6:40 1:54; boca .94 r29 l46 gris; gancho .8 o58; gancho .56 o58",
  "perfil 0:36 1:44; boca .81 r26 l44 blanca; gancho .92 o54; gancho .62 o54; sensor .1")
R(6057, "h", "A", "perfil 0:46 .6:34 1:44; via 26,90,0 48,104,6 58,110,34 r24 gris; pie 0 o30",
  "perfil 0:34 .6:44 1:54; via 26,92,0 34,112,4 48,122,16 52,122,50 r28 negra; gancho .92 o64; gancho .42 o64")
R(6058, "h", "A", "perfil 0:52 .5:46 1:44; via 26,84,0 54,92,8 66,93,44 r25 gris; boca .17 r31 l48 gris",
  "perfil 0:46 .7:48 1:44; via 26,88,0 50,96,8 62,98,44 r27 gris; gancho .2 o64; gancho .06 o58")
R(6059, "h", "A", "perfil 0:46 1:46; aceite .88 azul; aceite .36 azul; ojal .99; ojal .12; ojal 0",
  "perfil 0:46 1:50; boca .92 r29 l42 negra; tapon .74 r14; tapon .16 r18; bloque .56 l70; ojal .99; ojal .05", marco="negro", esquinas=True)
R(6060, "h", "A", "perfil 0:32 1:32; bloque .97 l40; bloque .03 l40", "perfil 0:108 1:104; filtro .97 verde; filtro .78 amarilla; tapon .24 r12; tapon .04 r12")
R(6061, "h", "A", "liso; perfil 0:44 1:42; boca .80 r31 l50 azul; ojal .02; ojal .1; ojal .94",
  "perfil 0:54 1:50; boca .27 r32 l50 azul; aceite .84 azul; aceite .37 azul; bloque .98 l60; bloque .05 l80")
R(6062, "h", "A", "liso; perfil 0:42 1:42; boca .27 r31 l50 azul; ojal .98; ojal .02; ojal .08",
  "perfil 0:44 1:46; boca .87 r31 l50 azul; aceite .74 negra; aceite .11 negra; bloque .36 l24; ojal 0")
R(6077, "h", "A", "liso; perfil 0:44 1:44; boca .2 r28 l36 negra", "liso; perfil 0:42 1:46; tapon .82 r17; tapon .7 r12; tapon .1 r12")
R(6078, "h", "A", "metal; liso; perfil 0:34 .4:56 .8:60 1:34; boca .85 r31 l62 abierta; sensor .74; ojal .95; ojal .06",
  "metal; liso; perfil 0:36 .2:62 .6:56 1:34; boca .21 r32 l62 abierta; sensor .12; ojal .94", acabado="grafito")
R(6079, "h", "A", "perfil 0:40 1:42; boca .87 r25 l64 negra fuera; almohadilla .64 l150; almohadilla .27 l150",
  "perfil 0:42 1:40; boca .1 r25 l64 negra fuera; almohadilla .76 l150; almohadilla .34 l150")
R(6080, "h", "A", "perfil 0:40 1:40; boca .88 r25 l58 negra fuera; almohadilla .66 l150; almohadilla .2 l170",
  "perfil 0:40 1:40; boca .95 r25 l58 negra fuera; almohadilla .72 l150; almohadilla .32 l150; grifo .2")
R(6081, "h", "A", "perfil 0:48 1:44; boca .14 r30 l50 celeste; grifo .98", "perfil 0:46 1:48; boca .80 r30 l50 celeste; ojal .99; ojal .1; ojal .02")

# --- Mercedes-Benz: intercoolers --------------------------------------------------------
I(6082, "A", 12, "perfil 0:16 .4:34 .8:66 1:30; boca .82 o52 r34 l48 azul; gancho 1.08 o14; gancho -.02 o14",
  "perfil 0:28 .3:60 .6:34 1:14; boca .36 o46 r34 l48 azul; gancho 1.08 o14; gancho -.02 o16")
for _numero in (6083, 6086):
    I(_numero, "A", 32, "liso; perfil 0:20 .16:46 .84:46 1:20",
      "perfil 0:16 .34:92 .52:52 .74:92 1:16; boca .72 o86 r38 l52 azul; boca .35 o86 r38 l52 azul")
I(6084, "A", 11, "perfil 0:44 1:40; boca .5 o26 r29 l46 negra; gancho .96 o36", "perfil 0:40 1:46; boca .72 o28 r29 l46 negra; gancho 1.06 o30; gancho .2 o40",
  acabado="plastico")
I(6085, "P", 25, "perfil 0:20 .5:36 1:46; via 26,94,0 28,109,2 0,117,6 -50,121,14 -86,128,34 -104,130,80 r37 azul; gancho .5 o44",
  "perfil 0:22 .5:40 1:48; via 26,94,0 28,111,2 -4,119,6 -60,122,14 -98,129,34 -116,131,80 r37 azul; gancho .8 o58; gancho .42 o58")
I(6087, "A", 40, "perfil 0:20 .35:72 .5:86 .65:72 1:20; boca .37 o82 r38 l56 azul; boca .55 o88 r38 l56 azul; gancho .2 o54; gancho .84 o44",
  "perfil 0:34 .5:46 1:40; gancho .28 o50; gancho .48 o50; gancho .9 o50", tubos="v")
I(6088, "A", 26, "liso; perfil 0:46 1:40", "perfil 0:36 .4:60 .8:60 1:36; boca .72 o64 r40 l56 abierta; boca .31 o64 r40 l56 abierta; pie 0 o40",
  acabado="plastico")
I(6089, "A", 24, "perfil 0:40 .4:38 1:28; via 26,48,4 36,76,18 34,104,30 14,126,40 -14,140,46 r32 blanca; gancho 0 o34",
  "perfil 0:34 .5:40 1:36; via 26,60,4 36,86,20 34,108,34 26,122,40 r36 blanca; gancho .2 o46")
I(6090, "P", 38, "plastico; perfil 0:42 1:36; gancho .86 o48; gancho .3 o50; gancho .1 o50",
  "perfil 0:34 .3:40 .6:72 .84:64 1:26; boca .77 o52 r40 l62 abierta; boca .585 o88 r42 l62 abierta; gancho .4 o66; gancho .02 o50")
I(6091, "P", 48, "perfil 0:24 .3:44 .6:64 .84:46 1:24; via 50,60,0 82,61,14 106,62,56 r40 azul; gancho .82 o44; gancho .36 o44",
  "perfil 0:24 .3:46 .62:60 .84:46 1:24; via 44,62,0 66,63,14 80,64,56 r38 azul; gancho .76 o56; gancho .5 o60")
I(6092, "P", 38, "plastico; perfil 0:50 .8:52 1:30; poste -.12 1.12",
  "perfil 0:30 .5:44 .8:56 1:26; via 32,72,0 28,88,10 12,99,30 4,102,76 r38 azul; via 40,56,0 66,72,10 66,84,30 62,87,76 r38 azul; poste -.12 1.04")
I(6093, "P", 30, "plastico; perfil 0:44 1:36; poste -.08 1.06", "perfil 0:30 .4:52 .7:84 1:30; via 50,64,0 58,76,20 60,80,74 r40 azul; via 56,46,0 92,56,20 100,60,74 r40 azul; poste -.08 1.08")
I(6094, "P", 38, "perfil 0:36 .5:52 .8:44 1:24; via 38,50,8 48,68,40 34,82,72 8,90,84 r40 abierta; gancho .5 o64; poste 0 1.04",
  "perfil 0:36 .5:52 .8:50 1:26; via 38,58,8 54,76,40 34,92,72 2,102,84 r42 abierta; gancho .56 o76")
I(6095, "A", 32, "perfil 0:20 .5:72 .85:104 1:88; via 58,80,0 60,98,6 40,112,20 26,120,32 r42 azul",
  "perfil 0:20 .5:40 1:52; via 32,88,0 34,108,4 36,124,10 r42 azul", asas=True)
for _numero, _cantidad in ((6096, 24), (6097, 42)):
    I(_numero, "A", _cantidad, "perfil 0:20 .4:36 .7:66 1:30; boca .68 o56 r38 l50 azul; gancho .86 o48; gancho .54 o48; gancho .18 o42",
      "perfil 0:24 .5:46 1:44; via 24,92,0 26,106,4 26,114,12 r38 azul; gancho .6 o56; gancho .48 o56")
I(6098, "A", 50, "perfil 0:30 .5:44 1:52; via 32,94,0 34,106,2 16,113,8 -14,114,14 r40 abierta; ojal 0; gancho .34 o40; gancho .8 o46",
  "perfil 0:30 .5:44 1:52; via 32,94,0 34,106,2 16,113,8 -14,114,14 r40 abierta; ojal 0; gancho .34 o40; gancho .8 o46")

# --- Mercedes-Benz: condensador, enfriadores y carcasas -----------------------------------
C(6099, 40, largo=760, alto=530, espesor=20, colector=24, lengüetas="mercedes", tomas="tubo der .82 .3; codo der .1", negro_nucleo=True)
E(6100, "enfriador_doble")
P(6101, contorno="estadio", largo=250, ancho=72, placas=8, paso=5, metal="bronce", hoyuelos=(6, 3), abierto=True,
  tomas="e r19 rombo roja; w r19 rombo roja", soporte="e")
P(6102, contorno="estadio", largo=240, ancho=88, placas=10, paso=4, metal="bronce", base="culata",
  tomas="e r17 domo; w r17 domo")
P(6103, contorno="estadio", largo=270, ancho=58, placas=11, paso=8, metal="cobre", abierto=True, vista="canto",
  tomas="e r17 torre; w r17 torre")
E(6104, "enfriador_barra")
E(6105, "enfriador_voith")
P(6135, contorno="estadio", largo=270, ancho=60, placas=13, paso=8, metal="cobre", abierto=True, vista="canto",
  tomas="e r17 torre roja; w r17 torre roja")
E(6136, "carcasa_filtro_cilindro")
E(6137, "tapa_filtro_brazo")
E(6138, "tapa_filtro")
