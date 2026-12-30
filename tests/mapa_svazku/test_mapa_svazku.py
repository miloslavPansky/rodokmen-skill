#!/usr/bin/env python3
"""Test mapa_svazku.py (bez sítě). Spuštění z kořene repozitáře:
  python3 -I tests/mapa_svazku/test_mapa_svazku.py skills/rodokmen/tools"""
import json, os, subprocess, sys, tempfile

NASTROJ = os.path.join(os.path.abspath(sys.argv[1]), "mapa_svazku.py")
chyby = 0
with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "data"))
    MAPA = os.path.join(d, "data", "mapy_svazku.json")

    def spust(*a):
        return subprocess.run([sys.executable, "-I", NASTROJ, *a], cwd=d, env={**os.environ, "RODOKMEN_PROJEKT": d},
                              capture_output=True, text=True, encoding="utf-8")

    def mapa():
        return json.load(open(MAPA, encoding="utf-8")) if os.path.exists(MAPA) else {}

    def davka(zaznamy, *volby):
        json.dump(zaznamy, open(os.path.join(d, "z.json"), "w", encoding="utf-8"), ensure_ascii=False)
        return spust("davka", "z.json", *volby)

    def zkus(popis, podminka, r):
        global chyby
        chyby += not podminka
        print("OK   " if podminka else "CHYBA", popis, "" if podminka else f"kód {r.returncode}\n{r.stdout}{r.stderr}")

    r = spust("proslo", "pf_kniha-01", "26", "úmrtí Novák")
    zkus("jedno číslo = rozsah o jednom snímku", r.returncode == 0 and mapa()["pf_kniha-01"]["proslo"][0]["od"] == mapa()["pf_kniha-01"]["proslo"][0]["do"] == 26, r)
    r = spust("proslo", "pf_kniha-01", "26-26", "úmrtí Novák")
    zkus("totéž podruhé se nezdvojí", r.returncode == 0 and len(mapa()["pf_kniha-01"]["proslo"]) == 1, r)
    r = spust("bod", "pf_kniha-01", "10", "1844-12", "--obec", "Lhota")
    zkus("bod", r.returncode == 0 and mapa()["pf_kniha-01"]["body"] == [{"sn": 10, "rok": "1844-12", "obec": "Lhota"}], r)
    r = spust("oddil", "pf_kniha-01", "Lhota", "5-40", "--roky", "1840-1850")
    zkus("oddíl", r.returncode == 0 and mapa()["pf_kniha-01"]["oddily"][0]["do"] == 40, r)
    r = spust("kde", "pf_kniha-01", "1847", "--obec", "Lhota")
    zkus("odhad kde", r.returncode == 0 and "asi snímek" in r.stdout, r)
    pred = mapa()
    for popis, a in (("obrácený rozsah", ("proslo", "k", "9-5", "x")), ("neznámý přepínač", ("proslo", "k", "5-9", "x", "--obce", "y")),
                     ("snímek není číslo", ("bod", "k", "x", "1844")), ("chybí parametr", ("bod", "k"))):
        r = spust(*a)
        zkus(f"{popis}: kód 2, nic se nezmění", r.returncode == 2 and r.stderr and mapa() == pred, r)
    DOBRE = [{"prikaz": "bod", "svazek": "pf_b", "snimek": 3, "rok": 1850}, {"prikaz": "oddil", "svazek": "pf_b", "obec": "Ves", "snimky": "1-9"},
             {"prikaz": "proslo", "svazek": "pf_b", "snimky": 7, "co": "svatby", "nalezeno": True}]
    r = davka(DOBRE + [{"prikaz": "bod", "svazek": "pf_b", "snimek": 4}, {"prikaz": "smaz"}, {"prikaz": "proslo", "svazek": "a", "snimky": "x", "co": "y"}])
    zkus("dávka s chybami: vypíše všechny, nezapíše nic", r.returncode == 2 and all(f"{i}. záznam" in r.stderr for i in (4, 5, 6)) and mapa() == pred, r)
    r = davka(DOBRE, "--zkouska")
    zkus("dávka --zkouska nezapisuje", r.returncode == 0 and mapa() == pred, r)
    r = davka(DOBRE)
    zkus("dávka zapíše vše", r.returncode == 0 and mapa()["pf_b"]["proslo"][0]["nalezeno"] is True and len(mapa()["pf_b"]["body"]) == 1, r)
print(f"chyb: {chyby}")
sys.exit(1 if chyby else 0)
