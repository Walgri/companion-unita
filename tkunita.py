# -*- coding: utf-8 -*-
"""Widget tkinter che parlano in unità di misura.

Porting a Python 3 del `tkunita.py` che gira dal 2012 nella famiglia
companion, dove è importato da un centinaio di moduli.  **I nomi delle
classi e dei metodi sono quelli di sempre** -- `unumInputTk`,
`unumOutputTk`, `get`, `getTxt`, `set`, `setUnit` -- anche se non
seguono le convenzioni del codice nuovo: cambiarli vorrebbe dire
toccare tutti i punti di chiamata dei programmi che verranno portati,
e non si guadagnerebbe niente.

La forma non si tocca: una label, una casella, un bottone.  È durata
quattordici anni perché non sa niente del dominio.  Quello che cambia
sono i **tre `eval` nudi**, che erano il 2012:

    eval(self.var.get())              ->  unita.valuta(...)
    str(var.asUnit(eval(um)))         ->  presenta.mostra(...)
    eval(self.unitaMisura)            ->  lista bianca su unita.__all__

`unita.valuta` valuta con i builtins vuoti e un namespace costruito da
`__all__`, quindi una casella non può più eseguire codice arbitrario e
un refuso dà `NameError` invece di risolversi in qualcosa di
sorprendente.

**È l'unico modulo del fascio che importa tkinter.** La direzione delle
dipendenze è a senso unico e non torna mai indietro:

    unum -> unita / unita_float -> presenta -> tkunita

Un programma senza interfaccia importa i primi tre e non paga niente.

## Tre differenze rispetto all'originale

Il contenitore è `ttk.Frame` e non `tk.Frame`.  Dal 2020 tutto quello
che sta dentro è già ttk -- label, casella, bottone -- ed era rimasto
solo il riquadro: in una finestra ttk sarebbe stato l'unico pezzo di tk
puro, e sullo sfondo del tema si vede.  Non costa niente, perché
`relief` e `borderwidth` ttk li accetta e nessun punto di chiamata passa
`bg`.

`width` ora è rispettato anche in `unumInputTk`: la firma lo prometteva
da sempre e la casella lo ignorava.

Il bottone «Cambia U.M.» ridisegna subito il valore che c'è, invece di
aspettare la prossima `set()`.  È quello che uno si aspetta premendolo.
"""

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import presenta
import unita


def unitaDiNome(nome):
    """Il nome di un'unità, verificato sulla lista bianca.

    Si usa `unita.__all__` -- che è già "quello che un ingegnere può
    nominare" -- invece di un `eval`: qui arriva un nome nudo, non
    un'espressione.  Stesso criterio di `fea_model._unita`.

    Restituisce il nome, così com'è, oppure solleva ValueError.  Non
    restituisce l'unità: chi chiama la passa a `presenta.mostra`, che
    vuole il nome.
    """
    nome = (nome or "").strip()
    if nome and nome not in unita.__all__:
        raise ValueError("unità %r sconosciuta" % nome)
    return nome


class unumInputTk(ttk.Frame):
    """Etichetta più casella, che restituisce direttamente un Unum."""

    def __init__(self, master, label, width=12, **kw):
        ttk.Frame.__init__(self, master, **kw)

        self.titolo = ttk.Label(self, text=label)
        self.titolo.pack(side=tk.LEFT)

        self.var = tk.StringVar()
        ttk.Entry(self, textvariable=self.var, width=width).pack(
            side=tk.RIGHT, fill=tk.X, expand=True,
            padx=(10, 2), pady=(2, 2))

    def get(self):
        """L'Unum scritto nella casella.

        Solleva NameError su un nome che non esiste, SyntaxError su
        un'espressione malformata: sono errori dell'utente e vanno
        gestiti da chi ha messo su la finestra, che sa cosa dire.
        """
        return unita.valuta(self.var.get())

    def getTxt(self):
        """Il testo grezzo, senza valutarlo."""
        return self.var.get()

    def set(self, var):
        self.var.set(var)


class unumOutputTk(ttk.Frame):
    """Come `unumInputTk`, con un bottone per l'unità di uscita.

    Finché non si sceglie niente, il valore si mostra nell'unità che ha
    -- che è quella in cui la formula l'ha lasciato.  Scelta un'unità,
    ci si converte.
    """

    def __init__(self, master, label, width=12, **kw):
        ttk.Frame.__init__(self, master, **kw)

        self.unitaMisura = ""
        self.valore = None

        self.titolo = ttk.Label(self, text=label)
        self.titolo.pack(side=tk.LEFT)
        ttk.Button(self, text=" Cambia U.M. ",
                   command=self.setUnit).pack(side=tk.RIGHT)

        self.var = tk.StringVar()
        ttk.Entry(self, textvariable=self.var, width=width).pack(
            side=tk.RIGHT, fill=tk.X, expand=True,
            padx=(10, 2), pady=(2, 2))

    def setUnit(self):
        """Chiede l'unità, la verifica, e ridisegna."""
        risposta = simpledialog.askstring(
            "Cambia le unità di misura",
            "Unità (vuoto = come l'ha lasciata il calcolo):",
            parent=self)
        if risposta is None:
            return                      # Annulla
        try:
            self.unitaMisura = unitaDiNome(risposta)
        except ValueError as e:
            messagebox.showerror("Unità di misura", str(e), parent=self)
            return
        if self.valore is not None:
            self.set(self.valore)

    def set(self, valore):
        self.valore = valore
        self.var.set(self.testo(valore))

    def testo(self, valore):
        """Come si scrive `valore`, data l'unità scelta.

        Separata da `set` perché è la sola parte che si può provare
        senza una finestra aperta.
        """
        if self.unitaMisura:
            return presenta.mostra(valore, self.unitaMisura, unita)
        return str(valore).strip()


# == dimostrazione ====================================================
# `python tkunita.py` apre un convertitore di grandezze.  Serve a
# provare i widget, e a mostrare come si usano: c'è dentro ogni metodo
# pubblico dei due, compresa la gestione degli errori dell'utente, che
# `get()` lascia a chi ha messo su la finestra.

if __name__ == "__main__":

    def converti():
        """Ingresso -> uscita, con gli errori dell'utente in chiaro."""
        # getTxt() dà il testo com'è stato battuto, senza valutarlo:
        # serve per dire all'utente su cosa si è inciampato.
        stato.set("letto: %s" % editore.getTxt())
        try:
            # get() valuta con unita.valuta -- namespace chiuso,
            # builtins vuoti -- e restituisce un Unum.
            uscita.set(editore.get())
        except NameError as e:
            uscita.set("")
            stato.set("nome sconosciuto -- %s" % e)
        except SyntaxError:
            uscita.set("")
            stato.set("espressione malformata: %s" % editore.getTxt())
        except TypeError as e:
            # Unum.DimensionError deriva da TypeError: ci finisce
            # `3*cm + 2*kN`, che è l'errore che tutto questo esiste per
            # non far passare.
            uscita.set("")
            stato.set("unità incompatibili -- %s" % e)

    radice = tk.Tk()
    radice.title("Convertitore di unità")
    radice.minsize(520, 0)

    editore = unumInputTk(radice, "Quantità (anche in formula):",
                          width=30, relief="ridge", borderwidth=3)
    editore.pack(side=tk.TOP, fill=tk.X, expand=True, padx=8, pady=(8, 2))
    editore.set("0.25*m + 3*cm")

    ttk.Button(radice, text="Converti",
               command=converti).pack(side=tk.TOP, pady=4)

    # L'uscita si mostra nell'unità che il calcolo le ha lasciato,
    # finché non si preme «Cambia U.M.»: quel bottone chiama setUnit(),
    # che verifica il nome su unita.__all__ e ridisegna subito.
    uscita = unumOutputTk(radice, "Conversione:",
                          width=30, relief="ridge", borderwidth=3)
    uscita.pack(side=tk.TOP, fill=tk.X, expand=True, padx=8, pady=2)

    stato = tk.StringVar()
    ttk.Label(radice, textvariable=stato).pack(
        side=tk.TOP, anchor=tk.W, padx=10, pady=(6, 2))

    ttk.Label(radice, text="Unità note: " + ", ".join(unita.__all__),
              wraplength=500, foreground="#666").pack(
        side=tk.TOP, anchor=tk.W, padx=10, pady=(0, 8))

    # Da provare: `14*mm`, `[12*mm, 14*mm, 16*mm]`, `0.25*m + 3*cm`,
    # poi «Cambia U.M.» e si scrive `mm`.  E per vedere i rifiuti:
    # `14*cmm` (refuso), `3*cm + 2*kN` (mele e pere),
    # `__import__("os").getcwd()` (che non esegue niente).
    converti()
    radice.mainloop()
