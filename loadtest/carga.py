"""Prueba de carga: manda pedidos simultaneos al servicio y mide tiempos.
Uso (desde adentro del cluster): python carga.py <replicas>
Solo usa la libreria estandar."""
import json, sys, threading, time, urllib.request

URL = "http://servicio-patron:8080/ask"
if len(sys.argv) > 2:
    URL = sys.argv[2]
REPLICAS = sys.argv[1] if len(sys.argv) > 1 else "?"
NIVELES = [(1, 3), (2, 4), (5, 7), (10, 12)]  # (concurrencia, total de pedidos)
PREGUNTAS = [
    "¿Cuánto tarda en llegar mi pedido?",
    "¿Cómo sé qué talle tengo que elegir?",
    "¿Tienen cuotas sin interés?",
    "¿Puedo devolver un producto?",
    "¿Realizan ventas mayoristas?",
]


def un_pedido(i, out):
    data = json.dumps({"pregunta": PREGUNTAS[i % len(PREGUNTAS)]}).encode()
    req = urllib.request.Request(URL, data=data, headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        urllib.request.urlopen(req, timeout=300).read()
        out.append((time.time() - t0, True))
    except Exception:
        out.append((time.time() - t0, False))


def percentil(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


resultados = []
for conc, total in NIVELES:
    out, cola, lock = [], list(range(total)), threading.Lock()

    def worker():
        while True:
            with lock:
                if not cola:
                    return
                i = cola.pop()
            un_pedido(i, out)

    t0 = time.time()
    hilos = [threading.Thread(target=worker) for _ in range(conc)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    dur = time.time() - t0
    oks = [t for t, ok in out if ok]
    fila = {
        "replicas": REPLICAS,
        "concurrencia": conc,
        "pedidos": total,
        "errores": total - len(oks),
        "latencia_media_s": round(sum(oks) / len(oks), 1) if oks else None,
        "latencia_p95_s": round(percentil(oks, 0.95), 1) if oks else None,
        "pedidos_por_min": round(60 * len(oks) / dur, 2),
        "duracion_s": round(dur, 1),
    }
    resultados.append(fila)
    print(json.dumps(fila, ensure_ascii=False), flush=True)

print("\n=== RESUMEN replicas=%s ===" % REPLICAS)
print("conc | pedidos | errores | media(s) | p95(s) | pedidos/min")
for f in resultados:
    print("%4d | %7d | %7d | %8s | %6s | %s" % (f["concurrencia"], f["pedidos"], f["errores"], f["latencia_media_s"], f["latencia_p95_s"], f["pedidos_por_min"]))
