"""
Experimento del efecto avalancha de SHA-256.

En cada ensayo se genera un mensaje aleatorio de 1 KB, se invierte UN solo
bit elegido al azar y se cuenta cuántos de los 256 bits de la huella cambian.
Si SHA-256 se comporta como se espera, el número de bits cambiados sigue una
distribución binomial con n = 256 y p = 0,5: media 128 y desviación 8.

Uso:
    python avalancha.py            # 1000 ensayos
    python avalancha.py 10000      # otro número de ensayos

Genera:
    avalancha.csv               un ensayo por fila
    avalancha_resumen.txt       estadísticas
    avalancha_histograma.svg    gráfico (se abre en el navegador)
"""
import csv
import hashlib
import math
import random
import statistics
import sys

ENSAYOS = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
TAMANO_MENSAJE = 1024          # bytes
SEMILLA = 2026                 # misma semilla = mismos resultados en cualquier equipo

rng = random.Random(SEMILLA)
filas = []
veces_que_cambia = [0] * 256   # cuántas veces cambió cada bit de salida

for ensayo in range(1, ENSAYOS + 1):
    mensaje = bytearray(rng.getrandbits(8 * TAMANO_MENSAJE).to_bytes(TAMANO_MENSAJE, "big"))
    h1 = int(hashlib.sha256(mensaje).hexdigest(), 16)
    posicion = rng.randrange(TAMANO_MENSAJE * 8)          # bit de entrada a invertir
    mensaje[posicion // 8] ^= 1 << (posicion % 8)
    h2 = int(hashlib.sha256(mensaje).hexdigest(), 16)
    diferencia = h1 ^ h2
    cambiados = bin(diferencia).count("1")
    for b in range(256):
        if diferencia >> b & 1:
            veces_que_cambia[b] += 1
    filas.append({"ensayo": ensayo, "bit_invertido": posicion,
                  "bits_cambiados": cambiados, "porcentaje": round(cambiados / 2.56, 2)})

valores = [f["bits_cambiados"] for f in filas]
media = statistics.mean(valores)
desv = statistics.stdev(valores)
dentro_2s = sum(abs(v - 128) <= 16 for v in valores) / ENSAYOS * 100
prob_bits = [v / ENSAYOS for v in veces_que_cambia]


def fmt(n, d=2):
    """Número con coma decimal, como se escribe en español."""
    return f"{n:.{d}f}".replace(".", ",")

# ------------------------------------------------------------------ archivos
with open("avalancha.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
    w.writeheader()
    w.writerows(filas)

resumen = f"""EXPERIMENTO DE EFECTO AVALANCHA - SHA-256
=========================================
Ensayos:                         {ENSAYOS}
Tamaño del mensaje:              {TAMANO_MENSAJE} bytes
Alteración por ensayo:           1 bit invertido al azar
Semilla:                         {SEMILLA}

Bits de la huella que cambian (de 256)
  Media:                         {fmt(media)}  ({fmt(media / 2.56)} %)   teórico: 128 (50 %)
  Desviación estándar:           {fmt(desv)}         teórico: 8,00
  Mínimo:                        {min(valores)}
  Máximo:                        {max(valores)}
  Ensayos entre 112 y 144 (±2σ): {fmt(dentro_2s, 1)} %       teórico: ≈ 95 %
  Ensayos con 0 bits cambiados:  {valores.count(0)}

Probabilidad de que cambie cada bit de salida (teórico: 0,5)
  Mínima:                        {fmt(min(prob_bits), 3)}
  Máxima:                        {fmt(max(prob_bits), 3)}
  Media:                         {fmt(statistics.mean(prob_bits), 3)}
"""
with open("avalancha_resumen.txt", "w", encoding="utf-8") as f:
    f.write(resumen)

# ---------------------------------------------------------------- histograma
conteo = {}
for v in valores:
    conteo[v] = conteo.get(v, 0) + 1
x_min, x_max = min(96, min(valores)), max(160, max(valores))
binomial = {k: ENSAYOS * math.comb(256, k) / 2 ** 256 for k in range(x_min, x_max + 1)}
y_max = max(max(conteo.values()), max(binomial.values()))
y_tope = math.ceil(y_max / 10) * 10 + 10

W, H = 760, 420
izq, der, arr, aba = 64, 24, 92, 56
ancho_plot, alto_plot = W - izq - der, H - arr - aba
paso = ancho_plot / (x_max - x_min + 1)
X = lambda k: izq + (k - x_min) * paso
Y = lambda c: arr + alto_plot - c / y_tope * alto_plot
AZUL, TINTA, TINTA2, REJILLA, FONDO = "#2a78d6", "#0b0b0b", "#52514e", "#e6e5e1", "#fcfcfb"

svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       f'font-family="Helvetica, Arial, sans-serif" role="img" '
       f'aria-label="Histograma de bits cambiados en la huella SHA-256">',
       f'<rect width="{W}" height="{H}" fill="{FONDO}"/>',
       f'<text x="{izq}" y="30" font-size="16" font-weight="600" fill="{TINTA}">'
       f'Invertir 1 bit de la entrada cambia en promedio {fmt(media)} de los 256 bits de la huella</text>',
       f'<text x="{izq}" y="52" font-size="12.5" fill="{TINTA2}">'
       f'{ENSAYOS} ensayos con mensajes aleatorios de 1 KB · desviación {fmt(desv)} · '
       f'mínimo {min(valores)} · máximo {max(valores)}</text>']

# leyenda
svg += [f'<rect x="{izq}" y="66" width="12" height="12" rx="2" fill="{AZUL}"/>',
        f'<text x="{izq + 18}" y="76" font-size="12" fill="{TINTA2}">Ensayos observados</text>',
        f'<line x1="{izq + 160}" y1="72" x2="{izq + 184}" y2="72" stroke="{TINTA}" stroke-width="2" stroke-dasharray="5 4"/>',
        f'<text x="{izq + 190}" y="76" font-size="12" fill="{TINTA2}">Binomial teórica (n = 256, p = 0,5)</text>']

# rejilla y eje Y
for t in range(0, y_tope + 1, 10 if y_tope <= 80 else 20):
    y = Y(t)
    svg.append(f'<line x1="{izq}" y1="{y:.1f}" x2="{W - der}" y2="{y:.1f}" stroke="{REJILLA}" stroke-width="1"/>')
    svg.append(f'<text x="{izq - 8}" y="{y + 4:.1f}" font-size="11" text-anchor="end" fill="{TINTA2}">{t}</text>')
svg.append(f'<text x="18" y="{arr + alto_plot / 2}" font-size="12" fill="{TINTA2}" text-anchor="middle" '
           f'transform="rotate(-90 18 {arr + alto_plot / 2})">Ensayos</text>')

# barras (2 px de separación, extremo superior redondeado)
for k in range(x_min, x_max + 1):
    c = conteo.get(k, 0)
    if c == 0:
        continue
    x0, x1 = X(k) + 1, X(k) + paso - 1
    y0, y1 = Y(c), Y(0)
    r = min(2, (x1 - x0) / 2, y1 - y0)
    svg.append(f'<path d="M{x0:.1f},{y1:.1f} V{y0 + r:.1f} Q{x0:.1f},{y0:.1f} {x0 + r:.1f},{y0:.1f} '
               f'H{x1 - r:.1f} Q{x1:.1f},{y0:.1f} {x1:.1f},{y0 + r:.1f} V{y1:.1f} Z" fill="{AZUL}">'
               f'<title>{k} bits cambiados: {c} ensayos</title></path>')

# curva teórica
pts = " ".join(f"{X(k) + paso / 2:.1f},{Y(v):.1f}" for k, v in binomial.items())
svg.append(f'<polyline points="{pts}" fill="none" stroke="{TINTA}" stroke-width="2" stroke-dasharray="5 4"/>')

# línea base y eje X
svg.append(f'<line x1="{izq}" y1="{Y(0):.1f}" x2="{W - der}" y2="{Y(0):.1f}" stroke="{TINTA2}" stroke-width="1"/>')
for k in range(x_min, x_max + 1):
    if k % 8 == 0:
        xc = X(k) + paso / 2
        svg.append(f'<line x1="{xc:.1f}" y1="{Y(0):.1f}" x2="{xc:.1f}" y2="{Y(0) + 4:.1f}" stroke="{TINTA2}"/>')
        svg.append(f'<text x="{xc:.1f}" y="{Y(0) + 18:.1f}" font-size="11" text-anchor="middle" fill="{TINTA2}">{k}</text>')
svg.append(f'<text x="{izq + ancho_plot / 2}" y="{H - 14}" font-size="12" text-anchor="middle" fill="{TINTA2}">'
           f'Bits de la huella que cambiaron (de 256)</text>')
svg.append("</svg>")
with open("avalancha_histograma.svg", "w", encoding="utf-8") as f:
    f.write("\n".join(svg))

print(resumen)
print("Archivos generados: avalancha.csv, avalancha_resumen.txt, avalancha_histograma.svg")
