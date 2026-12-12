# Angoli e unità di misura in Python: diagnosi del problema Unum e patch

Sintesi di una discussione sul confronto tra librerie di unità di misura, con accento sul comportamento degli angoli in Unum e sulla patch per trattarli come grandezze dimensionali vere.

---

## 1. L'incidente

Un angolo definito come `11*deg` in Unum, diviso per uno scalare, ha restituito il valore **in radianti**, senza unità. Il risultato è stato poi usato in una formula empirica che si aspettava gradi e sommato ad altri numeri **senza alcun errore**.

### Diagnosi

Le cause sono due e si sommano:

1. **Il radiante in Unum è adimensionale.** `rad` è definito come `m/m` e `deg` come `π/180·rad`, in coerenza con l'SI, che dal 1995 tratta radiante e steradiante come unità derivate adimensionali.
2. **L'auto-normalizzazione.** Di default Unum cerca la rappresentazione più corta tra quelle equivalenti. Per un angolo la più corta è `[]`, cioè nessuna unità, quindi dopo un'operazione il valore resta in radianti senza etichetta.

### L'aspettativa sbagliata

> "Se l'angolo avesse mantenuto il suo tipo, la somma successiva avrebbe fermato il calcolo."

**Probabilmente falso.** Anche un `5.5 [deg]` intatto è commensurabile con `[]`: Unum lo converte e somma senza sollevare `IncompatibleUnitsError`. La rete di sicurezza non c'era in nessuno dei due casi.

Verifica sulla propria installazione:

```python
from unum.units import *
a = 11*deg
print(a/2, type(a/2))
print(a + 1.0)          # atteso: nessun errore
```

### Perché è successo proprio a chi usa Unum

Senza Unum la disciplina è esplicita (`math.sin(math.radians(x))`). Con Unum il controllo passa allo strumento, che gestisce correttamente la gran parte delle operazioni e induce a delegargli l'attenzione (*automation complacency*). Sugli angoli, però, la sua garanzia è vuota e nulla lo segnala. La patch serve a **riallineare la garanzia percepita a quella reale**.

---

## 2. Confronto tra le librerie Python sugli angoli

| Libreria | Angolo | `angolo / 2` | `angolo + 1.0` | Note |
|---|---|---|---|---|
| **Unum** | adimensionale | può ridursi a `[]` in radianti (auto-norm) | passa | problema originale |
| **NumericalUnits** | `deg` è il float π/180 | numero in radianti | passa | unica protezione: l'idioma `x/deg` |
| **Pint** | adimensionale (convenzione SI) | resta `5.5 degree` | passa (converte) | `float(q)` restituisce radianti; `np.sin(q)` è corretto |
| **astropy.units** | tipo fisico "angle" | resta in gradi | **errore** | comportamento desiderato, ma libreria pesante |
| **unyt** | dimensione `angle` | resta in gradi | da verificare | numpy, più leggera di astropy |
| **ucon** | pseudo-dimensione isolata | resta in gradi | da verificare | giovane (0.5–0.6) |
| **forallpeople** | da verificare | — | — | orientata all'ingegneria, abbinabile a handcalcs |

Conclusione: le librerie che seguono l'SI alla lettera (Unum, Pint, NumericalUnits) non proteggono sugli angoli. Quelle che trattano l'angolo come dimensione propria sì.

---

## 3. Note su Unum

### Fork 5.0 (trzemecki)

- Non è retrocompatibile con Unum 4.x; si installa con `pip install git+https://github.com/trzemecki/Unum.git`.
- Usa Unicode di default, con gli esponenti in apice.
- Rinomina i metodi: `asUnit` → `cast_unit`, `asNumber` → `number`, normalizzazione manuale con `simplify_unit()`.
- Imposta formato e normalizzazione con `Unum.set_format(...)`.
- Aggiunge `unum/utils.py` con:
  - `as_number(value, [from_unit,] to_unit, places=)`
  - `as_unum`, `as_unit`, `is_unit`
  - `unitless(*values)`, che internamente chiama ancora `asNumber`: da verificare
  - `encode`/`decode` per la serializzazione e `uarray` per numpy
- Il progetto è di fatto fermo dal 2017.

### Auto-normalizzazione

- **Interruttore a livello di classe**, globale per tutto il processo: `Unum.set_format(auto_norm=False)`.
- `x.simplify_unit()` normalizza **modificando l'istanza** (effetto collaterale).
- Ogni istanza porta uno stato `normal`: `__getstate__()` restituisce `value, unit, normal`.
- **Vantaggi:** semplifica le unità composte (`Pa·m²` → `N`), elimina le unità che si cancellano e rende le stampe più leggibili.
- **Rischi:** il criterio è "la rappresentazione più corta", non il significato fisico, quindi:
  - `deg` diventa `[]`;
  - `kN·m` può diventare `kJ`;
  - `kN/m²` può diventare `kPa`.
- **Pratica consigliata:** lasciarla attiva e fare sempre `cast_unit` esplicito sulle grandezze in uscita.

Spegnerla **non** risolve il problema degli angoli: `deg` resterebbe comunque commensurabile con i numeri puri.

Context manager per disattivarla in un blocco (ripristina il default, non il valore precedente; non è thread-safe):

```python
from contextlib import contextmanager
from unum import Unum

@contextmanager
def no_auto_norm():
    Unum.set_format(auto_norm=False)
    try:
        yield
    finally:
        Unum.set_format(auto_norm=True)
```

---

## 4. La patch: l'angolo come dimensione vera

### Idea

- Definire il radiante come **unità base**, cioè una nuova dimensione, e non come `m/m`.
- Usare simboli diversi da `rad`/`deg` per evitare conflitti con le unità già registrate in `unum.units`.
- Far passare ogni funzione "specifica di un'unità" (trigonometriche, formule empiriche) da un unico decoratore che dichiara le unità.

### Principio unificante

`sin` e `cos` non sono empiriche ma sono **specifiche del radiante**, come le formule empiriche sono specifiche delle unità in cui sono tarate (la serie di `sin x` e `sin x ≈ x` valgono solo in radianti). Rientrano nella stessa categoria:

- le formule empiriche (coefficienti tarati in gradi, MPa, kN…);
- le funzioni trigonometriche (radianti);
- le relazioni geometriche `y = rθ`, `ω = v/r`, `θ = s/r` (radianti);
- `exp`, `log` e le potenze non intere (numero puro: qui Unum protegge già da sé).

Tutte si trattano con **un solo meccanismo**: il decoratore `@empirica`.

### Modulo `unita.py`

```python
"""
Unità di progetto con angolo dimensionale.

Regole:
- tutto il codice importa le unità da QUI, mai deg/rad da unum.units;
- niente `from math import *` nei moduli di calcolo;
- usare le funzioni tramite namespace: `import unita as u; u.sin(phi)`.
"""
import functools
import inspect
import math

from unum import Unum, new_unit
# importare da unum.units solo ciò che serve, MAI deg/rad
from unum.units import m, s, kg, N, kN  # adattare

# --- Angoli ---------------------------------------------------------------
RAD = new_unit('rd')                        # unità base: dimensione "angolo"
DEG = new_unit('°', math.pi / 180 * RAD)    # verificare che il simbolo '°' sia accettato


# --- Compatibilità 4.x / 5.0 ---------------------------------------------
def _num(x, unit=None):
    """Valore numerico di un Unum, opzionalmente convertito in `unit`."""
    f = getattr(x, "number", None) or getattr(x, "asNumber")
    return f(unit) if unit is not None else f()


# --- Decoratore dei confini unità -> numeri -------------------------------
def _a_numero(nome, valore, unit):
    if unit is None:                        # numero puro dichiarato
        return float(valore)                # un Unum con dimensione solleva
    if isinstance(valore, Unum):
        return _num(valore, unit)           # converte, o solleva se incompatibile
    raise TypeError(f"'{nome}': atteso {unit}, ricevuto numero nudo {valore!r}")


def empirica(out_unit=None, **in_units):
    """
    Dichiara le unità in ingresso (e in uscita) di una funzione che lavora
    su numeri nudi: formule empiriche, trigonometriche, relazioni geometriche.

    - ogni argomento deve comparire in in_units (None = numero puro);
    - un float nudo dove serve un'unità viene rifiutato;
    - il risultato riprende out_unit, se indicata.
    """
    def deco(f):
        sig = inspect.signature(f)
        mancanti = set(sig.parameters) - set(in_units)
        if mancanti:
            raise TypeError(f"{f.__name__}: unità non dichiarate per {sorted(mancanti)}")

        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            nums = {k: _a_numero(k, v, in_units[k]) for k, v in bound.arguments.items()}
            r = f(**nums)
            return r if out_unit is None else r * out_unit
        return wrapper
    return deco


# --- Trigonometriche ------------------------------------------------------
@empirica(theta=RAD)
def sin(theta): return math.sin(theta)

@empirica(theta=RAD)
def cos(theta): return math.cos(theta)

@empirica(theta=RAD)
def tan(theta): return math.tan(theta)

@empirica(out_unit=RAD, v=None)
def asin(v): return math.asin(v)

@empirica(out_unit=RAD, v=None)
def acos(v): return math.acos(v)

@empirica(out_unit=RAD, v=None)
def atan(v): return math.atan(v)


def atan2(y, x):
    """y e x devono avere la stessa dimensione (o essere entrambi numeri puri)."""
    if isinstance(y, Unum) or isinstance(x, Unum):
        scala = abs(y) + abs(x)             # impone dimensioni compatibili
        if _num(scala) == 0:
            return 0 * RAD
        return math.atan2(float(y / scala), float(x / scala)) * RAD
    return math.atan2(y, x) * RAD


# --- Ingresso e uscita del radiante (costante di Quincey) -----------------
def arco(r, theta):
    """y = r·θ : il radiante esce."""
    return r * (theta / RAD)
```

### Uso

```python
import unita as u
from unita import DEG, RAD, m, kN

phi = 11 * DEG
phi / 2                    # resta in °
phi / 2 + 1.0              # ERRORE: è quello che mancava
u.tan(phi)                 # corretto, conversione interna
u.tan(0.19)                # ERRORE: float nudo rifiutato

# formula empirica tarata in gradi: argomenti keyword-only
@u.empirica(out_unit=DEG, phi=DEG, k=None)
def formula(*, phi, k):
    return phi / k         # qui phi è garantito in gradi

formula(phi=phi, k=1.25)   # il risultato riprende l'unità
```

### Regola del radiante che "entra ed esce"

Con l'angolo dimensionale, `r * theta` dà `m·rd` e **non può** normalizzarsi a una lunghezza. È corretto: `y = rθ` vale solo con θ in radianti. In codice la costante dimensionale di Quincey (1 rad) è `RAD` stesso:

```python
y     = r * (theta / RAD)   # il radiante esce
omega = v / r * RAD         # il radiante entra: rd/s
theta = s / r * RAD         # angolo da arco e raggio
```

- Dove l'SI fa **sparire** il radiante si divide per `RAD`, dove lo fa **comparire** si moltiplica.
- Il costo è che ogni punto va scritto a mano (archi, velocità angolari, rigidezze rotazionali, rapporti momento/rotazione).
- Il beneficio è che ogni punto diventa visibile: se si dimentica, il risultato resta in `m·rd` e si ferma al primo `cast_unit(m)` o alla prima somma con una lunghezza.

### Quando si fa la scelta

- **Con la patch Unum:** all'import, per tutto il processo, perché la tabella delle unità e il flag di normalizzazione sono globali. È di fatto una scelta di progetto: un solo modulo `unita.py`.
- **Per confronto, mp-units (C++):** si sceglie per singola grandezza, a compile time (`si::deg` oppure `angular::deg`), e le due convenzioni convivono come tipi distinti.

---

## 5. Insidie nell'uso misto di `math`, numeri puri e Unum

Da verificare sulla propria versione:

| Situazione | Problema | Rimedio |
|---|---|---|
| `math.f(unum)` | passa da `float()`: errore se dimensionato, valore silenzioso se `[]` | wrapper `@empirica` |
| `math.sqrt(A)` con A in m² | probabile errore | `A**0.5` |
| `math.radians(angolo)` | conversione doppia (senza patch) o errore (con patch) | usare `_num(x, RAD)` |
| `sum(forze)` | parte da `0` intero: `0 + 1*kN` può fallire | `sum(forze, 0*kN)` |
| `max(0, x)`, `x > 0` | confronto con zero nudo | `0*kN`, `0*m` |
| `a/b` adimensionale | resta `Unum []`, non `float` | `float(...)` esplicito dove serve |
| ufunc numpy | non funzionano su Unum | `.number()` ai confini |
| `from math import *` dopo `unita` | `tan` torna `math.tan`, niente controlli | namespace: `u.tan(...)` |

**Strategia:** tutto in Unum dentro il calcolo, numeri nudi solo ai **confini dichiarati** (`@empirica`), `cast_unit` esplicito sulle uscite.

---

## 6. Test minimi

```python
import math
import pytest
import unita as u
from unita import DEG, RAD, m


def test_angolo_resta_angolo():
    assert u._num((11 * DEG) / 2, DEG) == pytest.approx(5.5)

def test_angolo_piu_numero_fallisce():          # avrebbe intercettato l'incidente
    with pytest.raises(Exception):
        (11 * DEG) / 2 + 1.0

def test_trig_in_gradi():
    assert u.tan(45 * DEG) == pytest.approx(1.0)

def test_float_nudo_rifiutato():                # protegge dall'errore opposto
    with pytest.raises(TypeError):
        u.tan(0.785)

def test_arco():
    assert u._num(u.arco(2 * m, 90 * DEG), m) == pytest.approx(math.pi)

def test_arco_dimenticato_non_e_lunghezza():
    with pytest.raises(Exception):
        (2 * m) * (90 * DEG) + 1 * m

def test_atan2_quadrante():
    assert u._num(u.atan2(-1 * m, -1 * m), DEG) == pytest.approx(-135)

def test_math_tan_su_angolo_patchato():         # da verificare: __float__ rifiuta 'rd'?
    with pytest.raises(Exception):
        math.tan(45 * DEG)
```

Utile anche un test "di igiene" che verifichi che nessun modulo di calcolo importi `deg`/`rad` da `unum.units` o usi `from math import *`: basta un controllo testuale sui sorgenti.

---

## 7. Perché gli autori non l'hanno previsto

1. **Fedeltà all'SI.** Il radiante è ufficialmente adimensionale (1 rad = 1), e Pint lo dichiara esplicitamente.
2. **Il costo del radiante esplicito.** Le formule dei libri (`y = rθ`, `ω = v/r`, momento = forza × braccio) smetterebbero di funzionare "così come sono scritte".
3. **Dibattito aperto in metrologia.** Proposte di fare del radiante un'unità base esistono dal 1936; P. Quincey (NPL) ne ha formulata una dettagliata su *Metrologia*, ma ci sono obiezioni fondate.
4. **Il dominio d'origine.** Per il fisico l'angolo è un rapporto dentro un'equazione, per astronomi, topografi e ingegneri è un dato misurato. astropy sceglie infatti l'angolo dimensionale.

mp-units sintetizza bene: SI di default, sistema angolare "forte" come opzione. La patch fa la stessa scelta in Unum.

---

## 8. Strumenti di lavoro

- **handcalcs:** rende i calcoli in LaTeX in stile Mathcad. Oltre alla magic per Jupyter offre il decoratore `@handcalc()`, utilizzabile in script normali senza notebook. Resta da verificare la resa dei valori Unum.
- **IDLE + `unita.py`:** resta il flusso più leggero per il calcolo interattivo.

---

## Appendice: altri linguaggi (in breve)

- **C# – UnitsNet.** `Angle` è un tipo a sé: `Angle + double` e `Math.Tan(Angle)` non compilano, e si scrive esplicitamente `.Radians` o `.Degrees`. `Torque` ed `Energy` sono distinti. Limite: esistono solo gli operatori predefiniti, non c'è un'algebra dimensionale generale. Polyglot Notebooks è stato deprecato nel 2026.
- **F# – units of measure.** Algebra dimensionale generale a compile time, con REPL `dotnet fsi`. Le misure dichiarate indipendenti (`deg`, `rad`) non si mescolano, ma le conversioni sono manuali e la sintassi è più cerimoniosa di Python.
- **C++:**
  - **mp-units** (C++20): algebra generale, sistema `angular` opzionale con costante `cotes_angle` = 1 rad;
  - **nholthaus/units** (C++14): angolo come dimensione;
  - **Au**: C++14, attenta ai messaggi d'errore;
  - **Boost.Units**: prolissa.
  I REPL (cling, clang-repl) sono poco pratici.

---

## Da verificare sulla propria installazione

- In che punto esatto scatta la normalizzazione che riduce `deg` a `[]`.
- `deg + 1.0` senza patch: passa davvero?
- Se `new_unit` accetta i simboli `'rd'` e `'°'`.
- Se `float()` / `math.tan()` su un valore in `rd` (patchato) sollevano un'eccezione.
- Se `kN·m` viene normalizzato in `kJ` con le unità importate.
- `unitless()` nel fork 5.0 (chiama `asNumber`).
- Il comportamento di `sum()` e dei confronti con zero nudo.
