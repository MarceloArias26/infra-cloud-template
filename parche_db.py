import ast

ruta = "app/main.py"
src = open(ruta, encoding="utf-8").read()
if "sqlite3" in src:
    raise SystemExit("YA TIENE sqlite, no toco nada")
viejo = '@app.post("/ask")\ndef ask(p: Pregunta) -> dict[str, Any]:'
assert viejo in src, "no encontre la ruta /ask"
src = src.replace(viejo, "def ask_base(p: Pregunta) -> dict[str, Any]:")
src = "import sqlite3\n" + src
nuevo = '''
_DB_DIR = os.environ.get("DATA_DIR", "/tmp/data")
os.makedirs(_DB_DIR, exist_ok=True)
_DB = os.path.join(_DB_DIR, "historial.db")


def _db():
    con = sqlite3.connect(_DB)
    con.execute(
        "CREATE TABLE IF NOT EXISTS peticiones ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, pregunta TEXT, "
        "respuesta TEXT, modelo TEXT, latencia_s REAL)"
    )
    return con


def _guardar(pregunta, respuesta, modelo, latencia):
    con = _db()
    con.execute(
        "INSERT INTO peticiones (ts, pregunta, respuesta, modelo, latencia_s) VALUES (?,?,?,?,?)",
        (time.strftime("%Y-%m-%dT%H:%M:%S"), pregunta, respuesta, modelo, latencia),
    )
    con.commit()
    con.close()


@app.post("/ask")
def ask(p: Pregunta) -> dict[str, Any]:
    r = ask_base(p)
    _guardar(
        p.pregunta,
        str(r.get("respuesta", "")),
        str(r.get("modelo", r.get("model", ""))),
        float(r.get("latencia_s", r.get("latencia", 0)) or 0),
    )
    return r


@app.get("/historial")
def historial(limite: int = 20) -> list[dict[str, Any]]:
    con = _db()
    filas = con.execute(
        "SELECT id, ts, pregunta, respuesta, modelo, latencia_s FROM peticiones ORDER BY id DESC LIMIT ?",
        (limite,),
    ).fetchall()
    con.close()
    cols = ["id", "ts", "pregunta", "respuesta", "modelo", "latencia_s"]
    return [dict(zip(cols, f)) for f in filas]


'''
i = src.rfind("if __name__")
assert i != -1, "no encontre el if __name__"
src = src[:i] + nuevo.lstrip("\n") + "\n\n" + src[i:]
ast.parse(src)
open(ruta, "w", encoding="utf-8").write(src)
print("LISTO: parche aplicado y sintaxis OK")