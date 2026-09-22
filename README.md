# unum_fork — il fascio delle unità di misura

Tutto quello che serve per far parlare un programma in unità di misura,
dal motore di calcolo alla casella di testo. Si vendorizza in blocco,
come si è sempre fatto in questa famiglia: nessuna installazione
globale, nessuna dipendenza esterna.

Il nome viene da come è nato — un fork di Unum in cui **il radiante è
un'unità di base** invece del rapporto adimensionale `m/m` del SI — ma
ormai è stretto.

```
unum.py  ->  unita.py / unita_float.py  ->  presenta.py  ->  tkunita.py
                                                               ^
                                                    l'unico che importa
                                                    tkinter
```

**La freccia non torna mai indietro.** Un programma senza interfaccia
importa i primi tre livelli e non paga niente; uno senza controllo
dimensionale prende `unita_float.py` e `presenta.py` e basta, due file.
Un test lo verifica leggendo i sorgenti.

`python prova.py` gira senza installare niente.

## Perché

Un angolo è formalmente adimensionale, ma **lo stesso angolo ha due
valori scalari diversi** a seconda che lo si voglia in gradi o in
radianti. Un sistema di unità deve proteggere dagli errori di
conversione, non solo da quelli dimensionali — e qui non lo faceva.

L'incidente: una formula empirica dichiarata **in gradi**, scritta

```python
angolo / 30                      # invece di angolo.asNumber(DEG) / 30
```

con `angolo = 11*DEG`. Il risultato porta ancora il simbolo `[°]` e
*sembra* giusto — `5.500 [°]` — ma al primo consumo come numero vale la
rappresentazione in **radianti**. Sbagliato di 180/π, senza un avviso.

## Cosa cambia, misurato

```
                                 upstream (m/m)      questo fork
(11*DEG)/2                       5.500 [°]           5.500 [°]
(11*DEG)/2 + 1.0                 1.096 []            DimensionError
(11*DEG)/2 == 5.5                False               DimensionError
float((11*DEG)/2)                0.09599             DimensionError
(11*DEG).asNumber(DEG)/2 + 1.0   6.5                 6.5
```

Non è solo la somma: **somma, uguaglianza, ordinamento e conversione a
numero** diventano tutti confini presidiati. La riga più insidiosa è la
terza — oggi `(11*DEG)/2 == 5.5` risponde `False`, e nessuno pensa di
dover diffidare di quel confronto.

### Protegge anche i rapporti

Con `rad = m/m` ogni rapporto adimensionale *è* un angolo, quindi:

```
freccia/luce  (1/250)   chiesto in gradi  ->  0.229     upstream
                                          ->  DimensionError  qui
```

Frecce relative, deformazioni, sfruttamenti, coefficienti: sotto
l'upstream si può chiederne il valore "in gradi" e ricevere un numero
plausibile. È la famiglia più numerosa nel lavoro quotidiano.

### E protegge `l = r · θ`

La formula dell'arco vale **se e solo se** θ è in radianti. È una
precondizione che nella notazione non si vede, e upstream te la soddisfa
in silenzio:

```
                        upstream (rad = m/m)      questo fork
raggio * (30*DEG)            1.571 [m]            90.00 [m.°]
raggio * (30*RAD)           90.00 [m]             90.00 [m.rad]
```

Sotto upstream le due scritture danno **lo stesso tipo**. Sono entrambe
lunghezze plausibili — 1.571 m è l'arco per 30 gradi, 90 m è l'arco per
30 radianti — e sono indistinguibili guardando il risultato. Chi
intendeva gradi e ha scritto `RAD` ottiene 90 m: sbagliato di 57 volte,
con l'unità giusta addosso.

E la differenza non è nell'espressione che si forma: **anche upstream
forma un `[m.deg]`**, identico a quello di qui. Solo che alla prima
occasione — visualizzazione, somma, confronto — lo *dissolve*, e quello
che resta è una lunghezza in cui la conversione non si vede più. Qui
`[m.°]` resta `[m.°]`, e non è un'unità assurda per sbaglio: è la
diagnosi. Dice «hai moltiplicato metri per gradi», che non è un arco.

## Il prezzo

Uno solo: `m/m` non è più un angolo, quindi un angolo **nato da un
rapporto** va promosso a mano.

```
arco/raggio                       0.5 []            adimensionale
(arco/raggio).asNumber(DEG)       DimensionError
(arco/raggio) * RAD               -> 28.65 gradi
```

È una scorrettezza formale rispetto al SI, e il fallimento è **rumoroso**
— un'unità che non si converte, non un numero sbagliato. Lo scambio è:
un falso allarme visibile al posto di un errore silenzioso.

## trig.py

Si importa **al posto di** `math`, non accanto. Ri-esporta tutti e
sessantadue i nomi pubblici di `math` e sostituisce le sette angolari:

```python
import trig as m
m.sqrt(2)            1.4142...        da math, invariato
m.sin(30*DEG)        0.5              come sul foglio di carta
m.sin(30)            TypeError        angolo senza unità
m.atan(1.0)          0.7854 [rad]     l'inversa restituisce un angolo
```

`cos(30*DEG)` è anche **più corto** di `cos(math.radians(30))`.

Le sei iperboliche non si toccano: il loro argomento è un numero puro.

**Limite da conoscere**: `trig` dipende da quale modulo importi, e una
`import math` distratta lo scavalca in silenzio. La protezione che non
si disattiva per distrazione è l'altra — `rad` unità di base in
`unum.py` — perché viaggia con i valori. `trig` è comodità, `unum` è il
paracadute.

## empirica

Un decoratore in fondo a `unum.py` che dichiara le unità di una formula
empirica. Copre una classe di errore che il radiante unità di base **non
può vedere**:

```python
@empirica(out_unit=MPa, fck=MPa)
def fctm(fck):
    return 0.30 * fck ** (2.0/3.0)       # NTC, fck in MPa

fctm(25*MPa)          2.565 [MPa]
fctm(250*daN/cm2)     2.565 [MPa]     stessa grandezza, convertita
fctm(25)              TypeError       numero nudo
fctm(25*kN)           DimensionError  dimensione sbagliata
```

`250 daN/cm²` **è** 25 MPa. Le due unità hanno la stessa dimensione,
quindi senza il decoratore la formula restituirebbe **11.9 invece di
2.565** — plausibile, sbagliato di 4.6 volte, e nessuna `DimensionError`
può accorgersene. È un errore di conversione, non di dimensione, ed è la
famiglia più numerosa: `cm` contro `mm`, `kN` contro `daN`, `MPa` contro
`N/mm²`.

Dentro la funzione ogni parametro è un `float` nell'unità dichiarata,
quindi l'aritmetica è quella naturale della formula. Un parametro che è
davvero un numero puro si dichiara `None`. Ogni parametro va dichiarato,
e i nomi si controllano **alla decorazione**: una dichiarazione sbagliata
si vede all'import, non al primo uso.

**I due presidi sono complementari e nessuno contiene l'altro.** Il
radiante unità di base viaggia coi valori e protegge anche le formule
scritte in linea — com'era scritto l'incidente. `empirica` protegge le
formule **dichiarate**, ma su tutte le dimensioni, non solo sugli angoli.

Come `trig`, non si usa nel motore a `unita_float`: lì i valori sono
numeri nudi e vengono rifiutati per progetto.

## tkunita

Il `tkunita.py` che gira dal 2012 nella famiglia companion — centotré
moduli lo importano, in sette cartelle — portato a Python 3. **I nomi
delle classi e dei metodi sono quelli di sempre**, perché cambiarli
vorrebbe dire toccare tutti i punti di chiamata dei programmi che
verranno portati.

La forma non si tocca: una label, una casella, un bottone. È durata
quattordici anni perché non sa niente del dominio. Quello che cambia
sono i **tre `eval` nudi**, che erano il 2012:

| 2012 | oggi |
|---|---|
| `eval(self.var.get())` | `unita.valuta(...)` — builtins vuoti, namespace da `__all__` |
| `str(var.asUnit(eval(um)))` | `presenta.mostra(...)` |
| `eval(self.unitaMisura)` | lista bianca su `unita.__all__` |

Una casella non può più eseguire codice arbitrario, e un refuso dà
`NameError` invece di risolversi in qualcosa di sorprendente.

`python tkunita.py` apre un **convertitore di grandezze**: si scrive
un'espressione con le unità, si preme Converti, e col bottone «Cambia
U.M.» si sceglie in che unità leggerla. È il vecchio esempio del 2012,
rifatto per mostrare tutti i metodi — `get`, `getTxt`, `set`, `setUnit`
— e soprattutto **la gestione degli errori dell'utente**, che `get()`
lascia a chi ha messo su la finestra: refusi, unità incompatibili,
espressioni monche. Il blocco `__main__` è eseguito dai test, così non
marcisce.

Tre differenze volute rispetto all'originale. Il contenitore è
`ttk.Frame`: dal 2020 tutto quello che sta dentro è già ttk — label,
casella, bottone — ed era rimasto solo il riquadro, che in una finestra
ttk sarebbe l'unico pezzo di tk puro. `width` ora è rispettato anche in
`unumInputTk` (la firma lo prometteva e la casella lo ignorava). E il
bottone «Cambia U.M.» ridisegna subito invece di aspettare la prossima
`set()`.

## File

```
unum.py         Unum 04.00 portato a Python 3; la modifica è la voce 4
                delle LOCAL CHANGES in testa al file, e `empirica` in
                fondo è la voce 15
unita.py        il backend con controllo dimensionale, e `valuta`
                per quello che l'utente digita
unita_float.py  il gemello veloce, senza unità: una tabella di
                conversione con la base fissata a cm/daN/s/rad
presenta.py     da quantità interna a testo per l'utente; viaggia in
                coppia con unita_float.py, che da solo produce numeri
                nudi non rimostrabili
trig.py         i wrapper trigonometrici
tkunita.py      i widget: una casella che restituisce un Unum, una che
                lo mostra nell'unità che l'utente sceglie
prova.py        le misure qui sopra, eseguibili

tests/
  test_unum.py    il nucleo 04.00-local: copia divergente da
                  companionpilastri_isolato per quattro test soli,
                  più TestEmpirica che di là non esiste
  test_unita.py   le due tabelle di unità; copia identica
  test_angoli.py  la patch, ogni caso asserito nelle DUE semantiche
  test_trig.py    i wrapper, e che non si perda niente di math
  test_presenta.py  copia divergente per un test solo: là fissa un buco
                  noto, qui il buco è chiuso e il test è rovesciato
  test_tkunita.py i widget; quelli che vogliono una finestra si saltano
                  da soli dove Tk non parte
```

## Provarlo

```
python prova.py             questa copia
python prova.py originale   con rad = m/m, per il confronto affiancato
python tkunita.py           il convertitore di grandezze

python -m unittest discover -s tests        209 test, ~310 ms
```

I test di `test_angoli.py` ricreano la semantica di upstream **nello
stesso processo**, definendo `radSI = Unum.unit('radSI', m/m)` accanto
al `rad` del fork: due unità con `conv` diversi convivono nella stessa
tabella, quindi ogni caso è asserito due volte, come si comportava
prima e come si comporta ora. Se qualcuno riportasse `rad` a `m/m`,
metà di quei test lo direbbe subito.

## Stato

Prototipo. Non è in uso in nessun programma. `unum.py` è copiato
identico in `companionpilastri_isolato/src/` e in `verifiche_acciaio/`:
se la modifica entra, entra in tutti e due, o divergono.

Costo misurato su `companionpilastri_isolato`, ora **verificato**
eseguendo la sua suite contro questa copia: 93 test, 4 errori, tutti e
quattro su `rad` e nessun altro. Tre usavano `rad` solo come esempio
comodo di unum adimensionale e qui usano un rapporto vero (`cm/cm`); il
quarto documentava la vecchia semantica ed è stato **rovesciato** —
`rad` non si normalizza via mai. Gli adattamenti sono marcati `FORK:`
dentro `tests/test_unum.py`.

Zero impatto sul motore: nei tre programmi della famiglia non esiste
una chiamata trigonometrica su un unum.
