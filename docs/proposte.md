# Proposte per companion-unita

Idee annotate, NON decise. Ognuna va proposta a Gianluigi con le opzioni e
applicata solo dopo la sua approvazione.

## Valutatore delle espressioni senza eval (annotata il 19/12)

**Oggi.** `unita.valuta(testo)` usa `eval` con builtins vuoti e i soli nomi di
`__all__`. Non è una protezione completa (attributi e chiamate restano
possibili): va bene per le caselle della GUI, meno per testo letto da file.
cad2cf, per i tag, ha un suo lettore ristretto (`cad2cf/misure.py`, decisione
P6): numero più unità con `*` e `/`, senza parentesi né operazioni fra numeri.

**Proposta.** Un valutatore su `ast` (`ast.parse(testo, mode="eval")`) che
ammette solo:

- numeri;
- nomi presi da un dizionario passato dal chiamante: unità e, in futuro,
  variabili interne che un programma espone per scrivere formule
  (`H/2`, `1.2*G1 + q*L`);
- `+ - * / **`, il meno unario, parentesi;
- al più un elenco chiuso di funzioni (`sqrt`, `sin`, ...).

Ogni altro nodo è un errore, con la colonna. Potrebbe diventare il lettore
unico di companion-unita (al posto di `eval` in `valuta`) e di cad2cf.

**Spazio come prodotto (indicazione di Gianluigi, 19/12).** Lo spazio fra
numero e unità (`2.6 kN/m2`) può valere come `*`, ma entro limiti: un
operatore dimenticato non deve diventare un `*` solo perché c'è uno spazio
(per esempio `2 3` o `G1 Q1` sono errori). Spazi doppi o multipli vanno
trattati come uno solo. Le regole precise sono da fissare.

**Per ora.** Nei tag di cad2cf c'è testo simbolico che non è sempre
un'espressione (per esempio le posizioni con `@` nei carichi): cad2cf tiene
il suo lettore attuale.
