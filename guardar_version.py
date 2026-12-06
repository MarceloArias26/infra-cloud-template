import json, os, subprocess, time, hashlib, urllib.request

URL = "http://localhost:8080/ask"
EVAL = "app/evaluacion.json"
BUCKET = "gs://unlu-ia-arias-modelos"
GCLOUD = os.path.expanduser("~/google-cloud-sdk/bin/gcloud")

datos = json.load(open(EVAL, encoding="utf-8"))
items = datos if isinstance(datos, list) else datos.get("preguntas", [])


def preguntar(texto):
    req = urllib.request.Request(
        URL,
        data=json.dumps({"pregunta": texto}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=180))
    return r, time.time() - t0


def acierta(esperada, respuesta):
    palabras = [p.strip(".,;:!?¿¡()\"").lower() for p in esperada.split()]
    palabras = [p for p in palabras if len(p) > 3]
    if not palabras:
        return False
    hallas = sum(1 for p in palabras if p in respuesta.lower())
    return hallas / len(palabras) >= 0.5


aciertos, latencias, detalle, modelo = 0, [], [], ""
for it in items:
    preg = it.get("pregunta", "")
    esp = it.get("respuesta") or it.get("esperada") or it.get("respuesta_esperada") or ""
    r, seg = preguntar(preg)
    resp = str(r.get("respuesta", ""))
    modelo = str(r.get("modelo", r.get("model", modelo)))
    ok = acierta(esp, resp)
    aciertos += ok
    latencias.append(seg)
    detalle.append({"pregunta": preg, "esperada": esp, "respuesta": resp, "acierto": ok, "latencia_s": round(seg, 2)})
    print(("OK  " if ok else "FALLA"), round(seg, 1), "s -", preg)

version = "v" + time.strftime("%Y%m%d_%H%M%S")
carpeta = "/tmp/" + version
os.makedirs(carpeta, exist_ok=True)
meta = {
    "version": version,
    "modelo_base": modelo,
    "evaluacion_sha": hashlib.sha256(open(EVAL, "rb").read()).hexdigest()[:12],
    "preguntas": len(items),
    "aciertos": aciertos,
    "porcentaje_aciertos": round(100 * aciertos / max(len(items), 1), 1),
    "latencia_media_s": round(sum(latencias) / max(len(latencias), 1), 2),
    "criterio_acierto": "la respuesta contiene al menos 50% de las palabras clave de la esperada",
}
json.dump(meta, open(carpeta + "/metadata.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
json.dump(detalle, open(carpeta + "/detalle.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
subprocess.run([GCLOUD, "storage", "cp", "-r", carpeta, BUCKET + "/"], check=True)
print("GUARDADO:", BUCKET + "/" + version)
print(json.dumps(meta, indent=2, ensure_ascii=False))