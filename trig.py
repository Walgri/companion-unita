# -*- coding: utf-8 -*-
"""Trigonometria che pretende un angolo, e ne restituisce uno.

**Si importa al posto di `math`, non accanto.**  Ri-esporta tutto
`math` -- `sqrt`, `log`, `pi`, `floor`, i sessantadue nomi pubblici --
e sostituisce le sette funzioni angolari.  Non si perde niente:

    import trig as m
    m.sqrt(2)              1.4142...
    m.sin(30*DEG)          0.5
    m.sin(0.5)             TypeError: angolo senza unita'

Le funzioni dirette (sin, cos, tan) **pretendono** un Unum con unita'
d'angolo; le inverse (asin, acos, atan, atan2) **restituiscono** un
angolo invece di un numero nudo, cosi' il valore nasce gia' protetto.

Le sei iperboliche NON si toccano: il loro argomento e' un numero puro,
non un angolo, e avvolgerle sarebbe un errore concettuale.  Con `rad`
unita' di base `sinh(0.5*RAD)` solleva, ed e' giusto cosi'.

`radians` e `degrees` restano quelle di `math` e lavorano sui numeri
nudi.  Sono la porta di servizio: `radians(30)` da' 0.5236, che pero'
`sin()` rifiuta.  Innocua, ma sappi che c'e'.

**Il limite di questo modulo**: dipende da quale modulo importi.  Una
`import math` distratta lo scavalca senza dire niente.  La protezione
che non si puo' disattivare per distrazione e' l'altra -- `rad` unita'
di base in unum.py -- perche' viaggia con i valori e non con gli
import.  Questo file e' comodita'; quello e' il paracadute.
"""

import math
from math import *                                             # noqa: F401,F403

import unita as _u
from unum import Unum

RAD = _u.rad
DEG = _u.deg


def _numero(x):
    """I radianti di `x`, se `x` e' un angolo.  Altrimenti protesta."""
    if not isinstance(x, Unum):
        raise TypeError(
            "angolo senza unita': %r -- scrivi 30*DEG, non 30" % (x,))
    return x.asNumber(RAD)


def sin(x):
    return math.sin(_numero(x))


def cos(x):
    return math.cos(_numero(x))


def tan(x):
    return math.tan(_numero(x))


def asin(v):
    return math.asin(float(v)) * RAD


def acos(v):
    return math.acos(float(v)) * RAD


def atan(v):
    return math.atan(float(v)) * RAD


def atan2(y, x):
    """L'angolo di (x, y).  `y` e `x` possono avere unita', purche' la
    stessa: e' il loro rapporto a contare."""
    return math.atan2(float(y / x), 1.0) * RAD
