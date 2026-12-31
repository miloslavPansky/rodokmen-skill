"""Zámek dat projektu a zápis souboru naráz – aby se souběžně spuštěné nástroje nepřepsaly. Není to příkaz, nástroje ho importují.

    with zamek(ROOT):                 načíst data → změnit → uložit; vše uvnitř, jinak se ztratí změna druhého nástroje
        d = json.load(…); d[klic] = …; uloz(cesta, text)
    @zamek(ROOT)                      totéž pro celou funkci
Stahování a jiné dlouhé práce patří mimo zámek: výsledek pod zámkem vlož do čerstvě načteného souboru.
Zámek drží systém (flock, na Windows msvcrt) na souboru pracovni/.zamek_<jméno>, takže po pádu nástroje se uvolní sám;
soubor se nemaže. Není vnořitelný: funkce se zámkem nevolá jinou funkci se stejným zámkem.
"""
import contextlib, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdilena_slozka import prejmenuj  # noqa: E402

CEKAT = 60   # s; zápis trvá zlomek sekundy, delší čekání znamená, že něco visí


def _zamkni(f):
    """True, když se povedlo; False, když zámek drží jiný proces."""
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


@contextlib.contextmanager
def zamek(koren, jmeno="data", cekat=None):
    slozka = os.path.join(koren, "pracovni")
    os.makedirs(slozka, exist_ok=True)
    cesta = os.path.join(slozka, f".zamek_{jmeno}")
    konec = time.time() + (CEKAT if cekat is None else cekat)
    with open(cesta, "a+b") as f:
        while not _zamkni(f):
            if time.time() > konec:
                sys.exit(f"Do dat zapisuje jiný nástroj a neskončil (zámek {cesta}) – nic jsem nezapsal, zkus to znovu.")
            time.sleep(0.05)
        try:
            yield
        finally:
            if os.name == "nt":   # na Linuxu a macOS uvolní zavření souboru
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def uloz(cesta, obsah):
    """Zapíše text nebo bajty celé, nebo vůbec: vlastní dočasný soubor a přejmenování. Konce řádků LF."""
    tmp = f"{cesta}.{os.getpid()}.tmp"
    try:
        with open(tmp, "wb") as f:
            f.write(obsah if isinstance(obsah, bytes) else obsah.encode("utf-8"))
        prejmenuj(tmp, cesta)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise
