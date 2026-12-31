"""Test adres osob na webu (adresy_osob v tools/export_web.py): odkaz nesmí potichu přejít na jinou osobu.

Chyba, kterou hlídá: ze dvou žen „Dorota“ bez roku narození měla první podle čísla adresu „dorota“. Po přidání další
Doroty s nižším číslem ji převzala ona a staré odkazy v textech vedly na nesprávnou osobu, aniž to kontrola poznala.
Jen standardní knihovna.  Z kořene repozitáře:  python3 -I tests/adresy/test_adresy.py
"""
import ast, collections, os, re, sys, unicodedata
for _p in ("RODOKMEN_PROJEKT", "RODOKMEN_WEB", "RODOKMEN_TOOLS"): os.environ.pop(_p, None)   # nikdy nad skutečnými daty z prostředí (kontejner)

KOREN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
zdroj = open(os.path.join(KOREN, "skills", "rodokmen", "tools", "export_web.py"), encoding="utf-8").read()
ns = {"re": re, "unicodedata": unicodedata, "collections": collections}   # jen potřebné funkce, modul by četl data projektu
for fn in ast.parse(zdroj).body:
    if isinstance(fn, ast.FunctionDef) and fn.name in ("slugify", "placeholder", "adresy_osob"):
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "export_web", "exec"), ns)
adresy = ns["adresy_osob"]
chyby = 0


def ok(popis, dostal, cekam):
    global chyby
    chyby += dostal != cekam
    print(("OK   " if dostal == cekam else "CHYBA ") + popis + ("" if dostal == cekam else f": {dostal!r}, čekám {cekam!r}"))


ok("jediná osoba má adresu bez čísla", adresy({9: {"n": "Dorota"}}), {9: "dorota"})
ok("rok narození v adrese, rok úmrtí ne", adresy({2: {"n": "Jan Novák", "y": "* asi 1790"}, 3: {"n": "Jan Novák", "y": "† 1850"}}),
   {2: "jan-novak-1790", 3: "jan-novak"})
pred, po = adresy({9: {"n": "Dorota"}}), adresy({5: {"n": "Dorota"}, 9: {"n": "Dorota"}})
ok("jmenovkyně dostanou číslo obě", po, {5: "dorota-5", 9: "dorota-9"})
ok("starou adresu nepřevezme nikdo jiný", [k for k, s in po.items() if s == pred[9]], [])
ok("jmenovci se stejným rokem", adresy({4: {"n": "Jan Novák", "y": "1800–1850"}, 8: {"n": "Jan Novák", "y": "* 1800"}}),
   {4: "jan-novak-1800-4", 8: "jan-novak-1800-8"})
ok("zástupná osoba a alias adresu nemají ani neblokují",
   adresy({4: {"n": "Anna"}, 5: {"n": "matka neuvedena"}, 7: {"n": "Anna"}}, {7: 4}), {4: "anna"})
a = adresy({1800: {"n": "Anna"}, 1801: {"n": "Anna"}, 4: {"n": "Anna", "y": "* 1800"}})
ok("číslo osoby se nesrazí s rokem jiné", (len(set(a.values())), a[4]), (3, "anna-1800"))
ok("jméno bez písmen latinky", adresy({6: {"n": "Анна"}}), {6: "6"})
print("\nVšechno prošlo." if not chyby else f"\n{chyby} CHYB")
sys.exit(1 if chyby else 0)
