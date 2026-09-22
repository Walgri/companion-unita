# -*- coding: utf-8 -*-
"""Tests for tkunita: i widget che parlano in unità di misura.

I test che hanno bisogno di una finestra si saltano da soli dove Tk non
parte, dichiarandolo.  Quello che si può provare senza finestra --
la lista bianca delle unità e la formattazione del valore -- è separato
apposta in `unitaDiNome` e in `unumOutputTk.testo`, e si prova sempre.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import presenta
import tkunita
import unita
from tkunita import unitaDiNome


def _tkDisponibile():
    try:
        import tkinter
        radice = tkinter.Tk()
        radice.withdraw()
        radice.destroy()
        return True
    except Exception:
        return False


TK = _tkDisponibile()
conTk = unittest.skipUnless(TK, "Tk non si avvia in questo ambiente")


class TestListaBianca(unittest.TestCase):
    """Il terzo `eval` dell'originale, sostituito.

    `eval(self.unitaMisura)` eseguiva quello che l'utente scriveva nella
    finestrella.  Qui il nome si verifica su `unita.__all__`.
    """

    def test_un_nome_valido_passa(self):
        for nome in ('cm', 'kNm', 'MPa', 'deg'):
            with self.subTest(unita=nome):
                self.assertEqual(unitaDiNome(nome), nome)

    def test_gli_spazi_si_tolgono(self):
        self.assertEqual(unitaDiNome('  kNm  '), 'kNm')

    def test_vuoto_vuol_dire_nessuna_scelta(self):
        self.assertEqual(unitaDiNome(''), '')
        self.assertEqual(unitaDiNome('   '), '')
        self.assertEqual(unitaDiNome(None), '')

    def test_un_refuso_solleva(self):
        with self.assertRaises(ValueError):
            unitaDiNome('kNmm')

    def test_un_nome_interno_non_passa(self):
        """`TOL_LUNG` esiste nel modulo ma non è in __all__."""
        self.assertTrue(hasattr(unita, 'TOL_LUNG'))
        with self.assertRaises(ValueError):
            unitaDiNome('TOL_LUNG')

    def test_non_si_puo_eseguire_niente(self):
        with self.assertRaises(ValueError):
            unitaDiNome('__import__("os").getcwd()')

    def test_il_messaggio_nomina_l_unita(self):
        with self.assertRaises(ValueError) as ctx:
            unitaDiNome('pippo')
        self.assertIn('pippo', str(ctx.exception))


class TestTesto(unittest.TestCase):
    """Il secondo `eval`, sostituito da presenta.mostra.

    `testo` è separata da `set` proprio per potersi provare senza una
    finestra aperta.
    """

    def setUp(self):
        self.finto = tkunita.unumOutputTk.__new__(tkunita.unumOutputTk)
        self.finto.unitaMisura = ""

    def test_senza_scelta_si_mostra_come_l_ha_lasciata_il_calcolo(self):
        self.assertEqual(self.finto.testo(145.3 * unita.kNm),
                         '145.3 [kNm]')

    def test_con_una_scelta_si_converte(self):
        self.finto.unitaMisura = 'kNm'
        momento = (145.3 * unita.kNm).asUnit(unita.daNcm)
        self.assertEqual(self.finto.testo(momento), '145.30 kNm')

    def test_passa_da_presenta_quindi_i_simboli_sono_giusti(self):
        """Il guadagno gratuito: `deg` si scrive `°`, non `deg`."""
        self.finto.unitaMisura = 'deg'
        self.assertEqual(self.finto.testo(11 * unita.deg), '11.00 °')

    def test_una_dimensione_sbagliata_solleva(self):
        self.finto.unitaMisura = 'MPa'
        with self.assertRaises(Exception):
            self.finto.testo(145.3 * unita.kNm)


@conTk
class TestConUnaFinestra(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import tkinter
        cls.radice = tkinter.Tk()
        cls.radice.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.radice.destroy()

    # -- il primo `eval`, sostituito da unita.valuta -------------------

    def test_la_casella_restituisce_un_unum(self):
        campo = tkunita.unumInputTk(self.radice, "Base:")
        campo.set('14*mm')
        self.assertEqual(campo.get(), 14 * unita.mm)

    def test_regge_un_espressione(self):
        campo = tkunita.unumInputTk(self.radice, "Altezza:")
        campo.set('0.25*m + 3*cm')
        self.assertEqual(campo.get(), 28 * unita.cm)

    def test_regge_una_lista(self):
        campo = tkunita.unumInputTk(self.radice, "Diametri:")
        campo.set('[12*mm, 14*mm, 16*mm]')
        self.assertEqual(campo.get(), [12 * unita.mm, 14 * unita.mm,
                                       16 * unita.mm])

    def test_un_refuso_da_NameError(self):
        campo = tkunita.unumInputTk(self.radice, "Base:")
        campo.set('14*cmm')
        with self.assertRaises(NameError):
            campo.get()

    def test_una_casella_non_esegue_codice(self):
        """La ragione per cui `valuta` ha rimpiazzato `eval`."""
        campo = tkunita.unumInputTk(self.radice, "Base:")
        campo.set('__import__("os").getcwd()')
        with self.assertRaises(NameError):
            campo.get()

    def test_getTxt_non_valuta(self):
        campo = tkunita.unumInputTk(self.radice, "Base:")
        campo.set('roba che non si valuta')
        self.assertEqual(campo.getTxt(), 'roba che non si valuta')

    # -- width, che l'originale prometteva e ignorava -------------------

    def test_width_arriva_alla_casella(self):
        campo = tkunita.unumInputTk(self.radice, "Base:", width=7)
        casella = [f for f in campo.winfo_children()
                   if f.winfo_class() == 'TEntry'][0]
        self.assertEqual(int(casella.cget('width')), 7)

    # -- l'uscita --------------------------------------------------------

    def test_l_uscita_mostra_e_ricorda(self):
        campo = tkunita.unumOutputTk(self.radice, "Momento:")
        campo.set(145.3 * unita.kNm)
        self.assertEqual(campo.var.get(), '145.3 [kNm]')
        self.assertEqual(campo.valore, 145.3 * unita.kNm)

    def test_cambiare_unita_ridisegna_subito(self):
        """La differenza voluta rispetto all'originale, che aspettava
        la prossima set()."""
        campo = tkunita.unumOutputTk(self.radice, "Momento:")
        campo.set(145.3 * unita.kNm)
        campo.unitaMisura = 'daNcm'
        campo.set(campo.valore)
        self.assertEqual(campo.var.get(), '1453000.00 daNcm')

    def test_l_etichetta_e_quella_chiesta(self):
        campo = tkunita.unumInputTk(self.radice, "Copriferro:")
        self.assertEqual(campo.titolo.cget('text'), "Copriferro:")

    # -- il contenitore --------------------------------------------------

    def test_relief_e_borderwidth_passano_ancora(self):
        """Gli unici kwarg che qualcuno abbia mai passato."""
        campo = tkunita.unumInputTk(self.radice, "Base:",
                                    relief='ridge', borderwidth=3)
        self.assertEqual(str(campo.cget('relief')), 'ridge')
        self.assertEqual(int(campo.cget('borderwidth')), 3)


@conTk
class TestLaDimostrazione(unittest.TestCase):
    """Il blocco `__main__` di tkunita.py, eseguito.

    Una dimostrazione marcisce in silenzio: nessuno la lancia finche'
    non serve, e allora non parte piu'.  Qui si esegue davvero, con
    `mainloop` neutralizzato, e si controllano le quattro strade -- il
    risultato e i tre rifiuti -- che il blocco dichiara di gestire.
    """

    def setUp(self):
        import tkinter
        self.veroMainloop = tkinter.Tk.mainloop
        tkinter.Tk.mainloop = lambda self, *a, **k: None
        import runpy
        self.ns = runpy.run_path(
            os.path.join(os.path.dirname(__file__), '..', 'tkunita.py'),
            run_name='__main__')

    def tearDown(self):
        import tkinter
        self.ns['radice'].destroy()
        tkinter.Tk.mainloop = self.veroMainloop

    def _converti(self, testo):
        self.ns['editore'].set(testo)
        self.ns['converti']()
        return self.ns['uscita'].var.get(), self.ns['stato'].get()

    def test_parte_gia_con_qualcosa_dentro(self):
        """Si apre mostrando un risultato, non una casella vuota."""
        self.assertEqual(self.ns['uscita'].var.get(), '28.00 [cm]')

    def test_converte(self):
        valore, stato = self._converti('14*mm')
        self.assertEqual(valore, '14.00 [mm]')
        self.assertIn('14*mm', stato)

    def test_col_bottone_cambia_unita(self):
        self.ns['uscita'].unitaMisura = 'mm'
        valore, _ = self._converti('0.25*m + 3*cm')
        self.assertEqual(valore, '280.00 mm')

    def test_un_refuso_lo_dice(self):
        valore, stato = self._converti('14*cmm')
        self.assertEqual(valore, '')
        self.assertIn('cmm', stato)

    def test_mele_e_pere_lo_dice(self):
        valore, stato = self._converti('3*cm + 2*kN')
        self.assertEqual(valore, '')
        self.assertIn('incompatib', stato)

    def test_un_espressione_monca_lo_dice(self):
        valore, stato = self._converti('14*')
        self.assertEqual(valore, '')
        self.assertIn('malformata', stato)

    def test_non_esegue_codice(self):
        valore, stato = self._converti('__import__("os").getcwd()')
        self.assertEqual(valore, '')
        self.assertIn('__import__', stato)


class TestIlContenitore(unittest.TestCase):
    """ttk.Frame e non tk.Frame, e non e' una preferenza estetica.

    Dal 2020 tutto quello che sta dentro e' gia' ttk.  Un `tk.Frame`
    calato in una finestra ttk -- come `vista.py`, che e' ttk da cima a
    fondo -- sarebbe l'unico pezzo di tk puro, e sullo sfondo del tema
    si vede.  Non si prova a schermo, quindi lo si fissa qui.
    """

    def test_le_due_classi_derivano_da_ttk(self):
        from tkinter import ttk
        for classe in (tkunita.unumInputTk, tkunita.unumOutputTk):
            with self.subTest(classe=classe.__name__):
                self.assertTrue(issubclass(classe, ttk.Frame))

    def test_e_non_da_tk_Frame(self):
        import tkinter
        for classe in (tkunita.unumInputTk, tkunita.unumOutputTk):
            with self.subTest(classe=classe.__name__):
                self.assertNotIn(tkinter.Frame, classe.__mro__)


class TestDirezioneDelleDipendenze(unittest.TestCase):
    """tkunita è l'unico modulo del fascio che importa tkinter.

    Se la freccia tornasse indietro, un programma senza interfaccia si
    porterebbe dietro una libreria grafica per fare due conti.
    """

    def test_solo_tkunita_importa_tkinter(self):
        import io
        import os
        qui = os.path.join(os.path.dirname(__file__), '..')
        for nome in ('unum.py', 'unita.py', 'unita_float.py',
                     'presenta.py', 'trig.py'):
            with self.subTest(modulo=nome):
                sorgente = io.open(os.path.join(qui, nome),
                                   encoding='utf-8').read()
                self.assertNotIn('tkinter', sorgente)

    def test_presenta_non_sa_di_tkunita(self):
        self.assertNotIn('tkunita', presenta.__doc__ or '')


if __name__ == '__main__':
    unittest.main()
