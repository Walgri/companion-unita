# -*- coding: utf-8 -*-
"""Le misure che hanno motivato il fork, eseguibili.

    python prova.py            questa copia (rad = unita' di base)
    python prova.py originale  con rad = m/m, per il confronto
"""
import sys

ORIGINALE = len(sys.argv) > 1 and sys.argv[1].startswith("orig")
if ORIGINALE:
    import io
    import os
    import tempfile
    _s = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "unum.py"), encoding="utf-8").read()
    _d = tempfile.mkdtemp()
    io.open(os.path.join(_d, "unum.py"), "w", encoding="utf-8",
            newline="\n").write(_s.replace(
                "rad = _unit('rad', 0, 'radian')",
                "rad = _unit('rad', m / m, 'radian')"))
    sys.path.insert(0, _d)

import unita as U

DEG, RAD, M, CM = U.deg, U.rad, U.m, U.cm


def riga(etichetta, quanto):
    try:
        v = quanto()
        testo = str(v).strip() if hasattr(v, "_unit") else repr(v)
    except Exception as e:
        testo = "%s: %s" % (type(e).__name__, str(e)[:44])
    print("   %-34s %s" % (etichetta, testo))


print("=" * 72)
print("  rad = %s" % ("m/m  (SI, upstream)" if ORIGINALE
                      else "unita' di base  (questo fork)"))
print("=" * 72)

print("\n-- l'incidente: formula empirica dichiarata in GRADI --")
phi = 11.0 * DEG
riga("11*DEG", lambda: phi)
riga("(11*DEG)/2        l'unita' resta?", lambda: phi / 2)
riga("(11*DEG)/2 + 1.0", lambda: phi / 2 + 1.0)
riga("(11*DEG)/2 == 5.5", lambda: phi / 2 == 5.5)
riga("float((11*DEG)/2)", lambda: float(phi / 2))
riga("(11*DEG).asNumber(DEG)/2 + 1.0",
     lambda: phi.asNumber(DEG) / 2 + 1.0)

print("\n-- i rapporti, che angoli non sono --")
freccia, luce = 2.4 * CM, 600.0 * CM
riga("freccia/luce   (1/250)", lambda: freccia / luce)
riga("  chiesto in gradi", lambda: (freccia / luce).asNumber(DEG))
riga("  confronto col limite 1/250", lambda: (freccia / luce) <= 1 / 250.0)

print("\n-- il prezzo: un angolo NATO da un rapporto --")
arco, raggio = 1.5 * M, 3.0 * M
riga("arco/raggio", lambda: arco / raggio)
riga("  .asNumber(DEG)", lambda: (arco / raggio).asNumber(DEG))
riga("  * RAD .asNumber(DEG)", lambda: ((arco / raggio) * RAD).asNumber(DEG))
riga("raggio * (30*DEG)   l'arco", lambda: raggio * (30 * DEG))
riga("raggio * (30*DEG).asNumber(RAD)",
     lambda: raggio * (30 * DEG).asNumber(RAD))

print("\n-- come sul foglio di carta --")
try:
    import trig
    riga("2*M * trig.sin(30*DEG)", lambda: 2 * M * trig.sin(30 * DEG))
    riga("trig.sin(30)        nudo", lambda: trig.sin(30))
    riga("trig.atan(1.0)", lambda: trig.atan(1.0))
    riga("trig.sqrt(2)  (da math)", lambda: trig.sqrt(2))
except Exception as e:
    print("   trig non disponibile: %s" % e)
print()
