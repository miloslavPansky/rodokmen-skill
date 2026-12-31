#!/usr/bin/env python3
"""Test souběžných zápisů do dat (tools/zamek.py), bez sítě a na vymyšlených datech. Spuštění z kořene repozitáře:
  python3 -I tests/zamek/test_zamek.py skills/rodokmen/tools"""
import json, os, subprocess, sys, tempfile, time

TOOLS = os.path.abspath(sys.argv[1])
sys.path.insert(0, TOOLS)
import zamek  # noqa: E402
N = 12
chyby = 0


def zkus(popis, podminka, detail=""):
    global chyby
    chyby += not podminka
    print("OK   " if podminka else "CHYBA", popis, "" if podminka else str(detail)[:900])


with tempfile.TemporaryDirectory() as d:
    data = os.path.join(d, "data")
    os.makedirs(data)
    env = {**os.environ, "RODOKMEN_PROJEKT": d}

    def pust(nastroj, *a):
        return subprocess.Popen([sys.executable, "-I", os.path.join(TOOLS, nastroj), *map(str, a)], cwd=d, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")

    def cti(n):
        return json.load(open(os.path.join(data, n), encoding="utf-8"))

    json.dump([{"klic": f"z{i}", "nazev": "Křest"} for i in range(N)], open(os.path.join(data, "zaznamy.json"), "w", encoding="utf-8"), indent=1)
    open(os.path.join(data, "osoby.py"), "w", encoding="utf-8").write('P = {\n 2: dict(n="Jan Novák", r=[]),\n}\n')
    json.dump({"n": "Kniha"}, open(os.path.join(d, "s.json"), "w", encoding="utf-8"))

    # všechny druhy zápisů najednou; bez zámku se část ztratí
    ps = [p for i in range(N) for p in (pust("mapa_svazku.py", "bod", f"kniha-{i:02d}", 1, 1800),
                                        pust("zapis.py", "svazky", f"kniha-{i:02d}", "s.json"),
                                        pust("zapis.py", "odkaz", 2, f"z{i}"))]
    vystupy = [p.communicate()[0] for p in ps]
    zkus("souběžné zápisy skončily v pořádku", not any(p.returncode for p in ps), vystupy)
    zkus("mapa svazku: nic se neztratilo", len(cti("mapy_svazku.json")) == N, cti("mapy_svazku.json"))
    zkus("svazky: nic se neztratilo", len(cti("svazky.json")) == N, cti("svazky.json"))
    ns = {}
    exec(open(os.path.join(data, "osoby.py"), encoding="utf-8").read(), ns)
    zkus("osoby.py: všechny odkazy", sorted(ns["P"][2]["r"]) == sorted(f"z{i}" for i in range(N)), ns["P"])
    zkus("žádné zbylé dočasné soubory", not [f for f in os.listdir(data) if f.endswith(".tmp")], os.listdir(data))

    # držený zámek: druhý počká a skončí srozumitelně; po pádu držitele se uvolní sám
    drzi = subprocess.Popen([sys.executable, "-I", "-c", "import sys, time; sys.path.insert(0, sys.argv[1]); import zamek\n"
                             "with zamek.zamek(sys.argv[2]):\n print('mam', flush=True); time.sleep(60)", TOOLS, d], stdout=subprocess.PIPE, text=True)
    drzi.stdout.readline()
    try:
        with zamek.zamek(d, cekat=0.3):
            zkus("obsazený zámek nepustí druhého", False)
    except SystemExit as e:
        zkus("obsazený zámek nepustí druhého", "jiný nástroj" in str(e), e)
    drzi.kill()
    drzi.wait()
    start = time.time()
    with zamek.zamek(d, cekat=5):
        zkus("po pádu nástroje je zámek hned volný", time.time() - start < 2)

    cil = os.path.join(d, "x.txt")
    zamek.uloz(cil, "staré\n")
    try:
        zamek.uloz(cil, None)
    except AttributeError:
        pass
    zkus("chyba při zápisu nechá původní soubor", open(cil, encoding="utf-8").read() == "staré\n" and "x.txt" in os.listdir(d) and not [f for f in os.listdir(d) if f.endswith(".tmp")])

print("Vše v pořádku." if not chyby else f"Chyb: {chyby}")
sys.exit(1 if chyby else 0)
