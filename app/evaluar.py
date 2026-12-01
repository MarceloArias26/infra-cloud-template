import json
import time
import urllib.request

URL = "http://localhost:8080/ask"

with open("evaluacion.json", encoding="utf-8") as f:
    casos = json.load(f)

latencias = []
for caso in casos:
    datos = json.dumps({"pregunta": caso["pregunta"]}).encode()
    req = urllib.request.Request(
        URL, data=datos, headers={"Content-Type": "application/json"}
    )
    inicio = time.time()
    with urllib.request.urlopen(req, timeout=180) as r:
        resp = json.loads(r.read())
    latencias.append(time.time() - inicio)
    print("=" * 60)
    print("PREGUNTA:", caso["pregunta"])
    print("ESPERADA:", caso["respuesta_esperada"])
    print("RESPUESTA:", resp["respuesta"])
    print("Latencia (s):", round(latencias[-1], 2))

print("=" * 60)
print("Latencia media (s):", round(sum(latencias) / len(latencias), 2))