# -*- coding: utf-8 -*-
"""Tests for the Python 3 port of Unum.

Each test here walks a code path that contained a Python 2 idiom, or a
behaviour listed in the LOCAL CHANGES block at the top of unum.py.  If
one of these fails, the port is wrong -- not the caller.

**COPIA DIVERGENTE.**  Questo file viene da
companionpilastri_isolato/tests/test_unum.py e ne differisce per
**quattro test soli**, tutti su `rad`, perche' qui `rad` e' un'unita' di
base (local change 4).  Tre usavano `rad` come testimone adimensionale
solo perche' era a portata di mano, e ora usano un rapporto vero;
il quarto documentava la vecchia semantica ed e' stato **rovesciato**.
Ogni adattamento e' marcato `FORK:` qui sotto.  In piu' c'e'
`TestEmpirica`, che prova codice che di la' non esiste.  Se le due copie si
riuniranno -- quando questo diventera' l'unum del progetto -- saranno
questi quattro punti a fondersi, e nessun altro.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import unita
from unum import Unum, empirica

cm, mm, m = unita.cm, unita.mm, unita.m
daN, kN, N = unita.daN, unita.kN, unita.N
MPa, s = unita.MPa, unita.s


class TestDivisione(unittest.TestCase):
    """Local change 5.  Without __truediv__ every N/mm**2 raises."""

    def test_truediv(self):
        sigma = 1000 * N / (100 * mm ** 2)
        self.assertAlmostEqual(sigma.asNumber(MPa), 10.0, delta=1e-9)

    def test_rtruediv_numero_diviso_unum(self):
        f = 1 / (2 * s)
        self.assertAlmostEqual(f.asNumber(1 / s), 0.5, delta=1e-12)

    def test_alias_div_conservato(self):
        self.assertIs(Unum.__div__, Unum.__truediv__)
        self.assertIs(Unum.__rdiv__, Unum.__rtruediv__)

    def test_divisione_non_tronca(self):
        """py2 would floor-divide two ints; py3 must not."""
        self.assertAlmostEqual((3 * cm / 2).asNumber(cm), 1.5, delta=1e-12)


class TestConfronti(unittest.TestCase):
    """Local change 6.  __cmp__ does not exist in Python 3."""

    def test_tutti_gli_operatori(self):
        self.assertTrue(2 * cm < 3 * cm)
        self.assertTrue(2 * cm <= 2 * cm)
        self.assertTrue(3 * cm > 2 * cm)
        self.assertTrue(3 * cm >= 3 * cm)
        self.assertTrue(2 * cm == 20 * mm)
        self.assertTrue(2 * cm != 3 * cm)

    def test_confronto_fra_unita_diverse_ma_compatibili(self):
        self.assertTrue(1 * m > 99 * cm)
        self.assertTrue(1 * kN == 100 * daN)

    def test_ordinamento_di_una_lista(self):
        """sorted() needs __lt__, which __cmp__ used to provide."""
        diam = [16 * mm, 12 * mm, 20 * mm, 14 * mm]
        self.assertEqual(sorted(diam), [12 * mm, 14 * mm, 16 * mm, 20 * mm])

    def test_unita_incompatibili_sollevano(self):
        with self.assertRaises(Unum.DimensionError):
            _ = (2 * cm) < (2 * daN)


class TestConfrontoConZero(unittest.TestCase):
    """Local change 1.  A pre-existing patch that legacy relies on.

    piledit.py sign-tests forces and moments as `nsd < 0`, `mzd == 0.0`
    in a dozen places.  Dropping this would break them silently-ish.
    """

    def test_minore_di_zero(self):
        self.assertTrue(-5 * daN < 0)
        self.assertFalse(5 * daN < 0)

    def test_maggiore_di_zero_float(self):
        self.assertTrue(5 * kN > 0.0)
        self.assertFalse(-5 * kN > 0.0)

    def test_uguale_a_zero(self):
        self.assertTrue(0 * daN == 0.0)
        self.assertFalse(1 * daN == 0.0)

    def test_confronto_con_non_zero_richiede_unita(self):
        """The exemption is for zero only, not for bare numbers."""
        with self.assertRaises(Unum.DimensionError):
            _ = (5 * daN) < 3


class TestFormattazione(unittest.TestCase):
    """Local change 3.  Per-use formatting, not one global."""

    def test_format_con_specifica(self):
        self.assertEqual("{:.2f}".format(145.3 * unita.kNm), "145.30 [kNm]")

    def test_fstring(self):
        mrd = 145.297 * unita.kNm
        self.assertEqual(f"{mrd:.1f}", "145.3 [kNm]")

    def test_format_vuoto_usa_value_format(self):
        self.assertEqual("{}".format(2 * cm), str(2 * cm))

    def test_str_ha_unita(self):
        self.assertIn("[cm]", str(2 * cm))


class TestNonHashabile(unittest.TestCase):
    """Local change 4.  Loud TypeError beats a silently wrong lookup."""

    def test_non_usabile_come_chiave(self):
        with self.assertRaises(TypeError):
            {2 * cm: 'due'}

    def test_non_usabile_in_un_set(self):
        with self.assertRaises(TypeError):
            {2 * cm, 3 * cm}

    def test_ma_in_una_lista_funziona(self):
        """`in` on a list uses __eq__, not __hash__."""
        self.assertIn(14 * mm, [12 * mm, 14 * mm, 16 * mm])


class TestDefinizioneUnita(unittest.TestCase):
    """Walks __init__'s conv branch: keys()[0], values()[0], has_key."""

    def test_unita_derivata(self):
        quintale = Unum.unit('q_test', 100 * daN, 'quintale')
        self.assertAlmostEqual((1 * quintale).asNumber(daN), 100.0, delta=1e-9)

    def test_simbolo_duplicato_solleva(self):
        Unum.unit('dup_test', 2 * cm, 'primo')
        with self.assertRaises(Unum.UnumError):
            Unum.unit('dup_test', 3 * cm, 'secondo')

    def test_unita_base(self):
        base = Unum.unit('base_test', 0, 'una base')
        self.assertEqual(base.asNumber(), 1.0)

    def test_tabella_contiene_le_unita(self):
        tabella = Unum.getUnitTable()
        for simbolo in ['m', 'cm', 'daN', 'MPa']:
            self.assertIn(simbolo, tabella)


class TestConversioni(unittest.TestCase):
    def test_as_unit(self):
        self.assertEqual(str((1 * m).asUnit(cm)), str(100 * cm))

    def test_as_number_con_unita(self):
        self.assertAlmostEqual((1 * m).asNumber(mm), 1000.0, delta=1e-9)

    def test_as_number_senza_unita(self):
        self.assertAlmostEqual((2.5 * cm).asNumber(), 2.5, delta=1e-12)

    def test_converted(self):
        """Walks converted(), which indexed .keys() in py2."""
        self.assertIsNotNone((1 * kN).converted())

    def test_as_unit_verso_unita_incompatibile(self):
        with self.assertRaises(Unum.DimensionError):
            (1 * m).asUnit(daN)


class TestAritmetica(unittest.TestCase):
    def test_somma_e_differenza(self):
        self.assertEqual(2 * cm + 30 * mm, 5 * cm)
        self.assertEqual(5 * cm - 2 * cm, 3 * cm)

    def test_somma_incompatibile_solleva(self):
        with self.assertRaises(Unum.DimensionError):
            _ = 2 * cm + 3 * daN

    def test_potenza(self):
        self.assertAlmostEqual((3 * cm ** 2).asNumber(unita.cm2), 3.0,
                               delta=1e-12)

    def test_esponente_con_unita_solleva(self):
        with self.assertRaises(Unum.DimensionError):
            _ = (2 * cm) ** (2 * cm)

    def test_unari(self):
        self.assertEqual(abs(-3 * cm), 3 * cm)
        self.assertEqual(-(3 * cm), -3 * cm)
        self.assertEqual(+(3 * cm), 3 * cm)

    def test_operatori_riflessi(self):
        # FORK: il testimone adimensionale era `rad`, che qui non lo e'
        # piu'.  Un rapporto vero fa lo stesso lavoro ed e' piu' onesto:
        # cio' che si sta provando e' __radd__, non gli angoli.
        self.assertEqual(2 + 0 * (cm / cm), 2 * (cm / cm))
        self.assertEqual(3 * cm, cm * 3)

    def test_moltiplicazione_compone_le_unita(self):
        self.assertAlmostEqual((2 * daN * (3 * cm)).asNumber(unita.daNcm),
                               6.0, delta=1e-12)


class TestConversioneANumeriPython(unittest.TestCase):
    """__long__ is gone; the others must still work."""

    def test_float_e_int_su_adimensionale(self):
        # FORK: era `rad`, vedi sopra.
        self.assertAlmostEqual(float(2.5 * cm / cm), 2.5, delta=1e-12)
        self.assertEqual(int(2.9 * cm / cm), 2)

    def test_complex(self):
        # FORK: era `rad`, vedi sopra.
        self.assertEqual(complex(2 * cm / cm), complex(2))

    def test_float_su_dimensionale_solleva(self):
        with self.assertRaises(Unum.DimensionError):
            float(2 * cm)

    def test_long_rimosso(self):
        self.assertFalse(hasattr(Unum, '__long__'))


class TestRappresentazione(unittest.TestCase):
    """strUnit sorted its items in place in py2."""

    def test_unita_composta_ordinata(self):
        self.assertEqual((1 * daN * cm).strUnit(), '[cm.daN]')

    def test_denominatore(self):
        self.assertEqual((1 * daN / unita.cm2).strUnit(), '[daN/cm2]')

    def test_esponente(self):
        self.assertEqual((1 * cm ** 3).strUnit(), '[cm3]')

    def test_adimensionale(self):
        self.assertEqual((1 * cm / cm).strUnit(), '[]')

    def test_repr_uguale_a_str(self):
        x = 2 * cm
        self.assertEqual(repr(x), str(x))


class TestValoriIndicizzabili(unittest.TestCase):
    """__getitem__/__setitem__/__len__ over a list-valued unum."""

    def test_lettura_e_lunghezza(self):
        v = Unum({'cm': 1}, [1.0, 2.0, 3.0])
        self.assertEqual(len(v), 3)
        self.assertEqual(v[1], 2 * cm)

    def test_scrittura_converte(self):
        v = Unum({'cm': 1}, [1.0, 2.0, 3.0])
        v[0] = 50 * mm
        self.assertAlmostEqual(v[0].asNumber(cm), 5.0, delta=1e-12)


class TestNormalizzazione(unittest.TestCase):
    def test_normalize_semplifica(self):
        x = (1 * kN / unita.cm2).copy(normalized=True)
        self.assertIsNotNone(x)

    def test_fix_impedisce_normalizzazione(self):
        x = (2 * cm).fix()
        self.assertTrue(x._normal)

    def test_check_no_unit(self):
        (2 * cm / cm).checkNoUnit()
        with self.assertRaises(Unum.DimensionError):
            (2 * cm).checkNoUnit()

    def test_rad_non_si_normalizza_via_mai(self):
        """FORK: il rovescio del test che stava qui.

        Nella copia originale `rad` e' definito `m/m`, quindi
        `checkNoUnit` lo rifiuta *finche'* non lo si normalizza, e dopo
        lo accetta: l'angolo diventa un numero.  Qui `rad` e' un'unita'
        di base e non ha niente in cui normalizzarsi, quindi il rifiuto
        e' definitivo.  E' tutto il fork, in due righe.
        """
        with self.assertRaises(Unum.DimensionError):
            (2 * unita.rad).checkNoUnit()
        with self.assertRaises(Unum.DimensionError):
            (2 * unita.rad).copy(normalized=True).checkNoUnit()

    def test_max_level(self):
        self.assertGreater((1 * MPa).maxLevel(), 0)


class TestMessaggiDiErrore(unittest.TestCase):
    """The error text itself, which is what you read at 2am.

    DimensionError.__str__ had no test at all until coverage pointed at
    it -- a broken message would surface as a confusing traceback at
    exactly the moment the guardian is trying to help.
    """

    def test_unita_incompatibili_nomina_entrambe(self):
        with self.assertRaises(Unum.DimensionError) as ctx:
            _ = 2 * cm + 3 * daN
        testo = str(ctx.exception)
        self.assertIn('cm', testo)
        self.assertIn('daN', testo)
        self.assertIn('incompatible', testo)

    def test_unita_inattesa_nomina_quella_di_troppo(self):
        with self.assertRaises(Unum.DimensionError) as ctx:
            (2 * cm).checkNoUnit()
        testo = str(ctx.exception)
        self.assertIn('cm', testo)
        self.assertIn('unexpected', testo)

    def test_unita_non_base_in_as_unit(self):
        with self.assertRaises(Unum.UnumError):
            (1 * m).asUnit(2 * cm)          # 2*cm is not a unit

    def test_unita_non_base_in_as_number(self):
        with self.assertRaises(Unum.UnumError):
            (1 * m).asNumber(2 * cm)

    def test_definizione_non_base(self):
        with self.assertRaises(Unum.UnumError):
            Unum({'x_test': 2}, 1.0, 3 * cm, 'due esponenti')

    def test_converted_su_unita_multipla(self):
        with self.assertRaises(Unum.UnumError):
            (1 * daN * cm).converted()

    def test_converted_su_unita_base(self):
        """A base unit has no conversion to fall back on."""
        with self.assertRaises(Unum.UnumError):
            (1 * m).converted()


class TestCasiLimiteAritmetici(unittest.TestCase):

    def test_potenza_zero_toglie_le_unita(self):
        self.assertEqual(((2 * cm) ** 0).strUnit(), '[]')

    def test_rsub(self):
        adim = 2 * cm / cm
        self.assertAlmostEqual(float(5 - adim), 3.0, delta=1e-12)

    def test_rsub_incompatibile_solleva(self):
        with self.assertRaises(Unum.DimensionError):
            _ = 5 - 2 * cm

    def test_rpow(self):
        self.assertAlmostEqual(float(2 ** (3 * cm / cm)), 8.0, delta=1e-12)


class TestRappresentazioneCasiLimite(unittest.TestCase):

    def test_denominatore_con_due_unita(self):
        self.assertEqual((1 * daN / (cm * s)).strUnit(), '[daN/cm.s]')

    def test_solo_denominatore(self):
        self.assertEqual((1 / (2 * s)).strUnit(), '[1/s]')

    def test_unit_hide_empty(self):
        originale = Unum.UNIT_HIDE_EMPTY
        try:
            Unum.UNIT_HIDE_EMPTY = True
            self.assertEqual((2 * cm / cm).strUnit(), '')
        finally:
            Unum.UNIT_HIDE_EMPTY = originale

    def test_una_unita_e_preferita_a_nessuna(self):
        """normalize(forDisplay=True) keeps a lone unit rather than
        reducing it away.

        rad is defined as m/m, so normalising would leave nothing at
        all; the display rule keeps '[rad]' because a bare number tells
        the reader less.  Same for giro.
        """
        self.assertIn('[rad]', str(2 * unita.rad))
        self.assertIn('[giro]', str(1 * unita.giro))

    def test_ma_un_rapporto_resta_adimensionale(self):
        """Nothing is invented when there was no unit to begin with."""
        self.assertIn('[]', str((2 * cm) / (1 * cm)))

    def test_unit_sorting_disattivabile(self):
        originale = Unum.UNIT_SORTING
        try:
            Unum.UNIT_SORTING = False
            self.assertIn('daN', (1 * daN * cm).strUnit())
        finally:
            Unum.UNIT_SORTING = originale


class TestTabellaUnita(unittest.TestCase):
    """reset() wipes global state, so put it back."""

    def test_reset_e_ripristino(self):
        salvata = Unum.getUnitTable()
        try:
            Unum.reset()
            self.assertEqual(Unum.getUnitTable(), {})
            Unum.reset(salvata)
            self.assertIn('cm', Unum.getUnitTable())
        finally:
            Unum.reset(salvata)
        # e tutto funziona ancora
        self.assertAlmostEqual((1 * m).asNumber(cm), 100.0, delta=1e-9)


class TestPersistenza(unittest.TestCase):
    """__getstate__/__setstate__ exist because of __slots__."""

    def test_pickle_round_trip(self):
        import pickle
        x = 145.3 * unita.kNm
        y = pickle.loads(pickle.dumps(x))
        self.assertEqual(y, x)


class TestEmpirica(unittest.TestCase):
    """Local change 15.  Il presidio che il radiante NON può dare.

    Tutto qui gira attorno a una cosa sola: `daN/cm2` e `MPa` hanno la
    stessa dimensione, quindi nessun controllo dimensionale distingue
    un valore giusto da uno scritto nell'unità sbagliata.
    """

    def setUp(self):
        @empirica(out_unit=MPa, fck=MPa)
        def fctm(fck):
            """Resistenza a trazione media, NTC.  fck in MPa."""
            return 0.30 * fck ** (2.0 / 3.0)

        self.fctm = fctm

    # -- il motivo per cui esiste --------------------------------------

    def test_converte_nell_unita_dichiarata(self):
        """Lo stesso fck, scritto in due unità, dà lo stesso risultato."""
        a = self.fctm(25 * MPa)
        b = self.fctm(250 * daN / unita.cm2)
        self.assertAlmostEqual(a.asNumber(MPa), b.asNumber(MPa), delta=1e-12)
        self.assertAlmostEqual(a.asNumber(MPa), 2.5650, delta=1e-4)

    def test_senza_il_decoratore_sarebbe_sbagliato_di_dieci(self):
        """Il danno evitato, in numeri.

        250 daN/cm2 È 25 MPa.  Chi lo passa a una formula scritta per i
        MPa senza convertirlo ottiene un numero plausibile e sbagliato,
        e nessuna DimensionError può fermarlo: le due unità hanno la
        stessa dimensione.
        """
        senza = 0.30 * 250 ** (2.0 / 3.0)
        self.assertAlmostEqual(senza, 11.9055, delta=1e-4)
        self.assertGreater(senza / 2.5650, 4.0)
        # la premessa: le due scritture SONO la stessa grandezza
        self.assertAlmostEqual((250 * daN / unita.cm2).asNumber(MPa),
                               25.0, delta=1e-12)

    def test_il_risultato_esce_gia_protetto(self):
        self.assertEqual(self.fctm(25 * MPa).strUnit(), '[MPa]')

    def test_la_dimensione_sbagliata_solleva_lo_stesso(self):
        """Il controllo dimensionale non sparisce, si aggiunge."""
        with self.assertRaises(Unum.DimensionError):
            self.fctm(25 * kN)

    # -- il numero nudo -------------------------------------------------

    def test_numero_nudo_rifiutato(self):
        with self.assertRaises(TypeError):
            self.fctm(25)

    def test_e_il_messaggio_dice_cosa_manca(self):
        with self.assertRaises(TypeError) as ctx:
            self.fctm(25)
        testo = str(ctx.exception)
        self.assertIn('fctm', testo)
        self.assertIn('fck', testo)
        self.assertIn('MPa', testo)

    # -- i parametri che numeri sono davvero ----------------------------

    def test_parametro_puro_dichiarato_None(self):
        @empirica(out_unit=None, phi=unita.deg, k=None)
        def formula(phi, k):
            return phi / k

        self.assertAlmostEqual(formula(11 * unita.deg, 30), 11.0 / 30.0,
                               delta=1e-12)

    def test_un_unum_dove_serve_un_numero_puro_solleva(self):
        @empirica(k=None)
        def raddoppia(k):
            return 2 * k

        self.assertAlmostEqual(raddoppia(3), 6.0, delta=1e-12)
        with self.assertRaises(Unum.DimensionError):
            raddoppia(3 * cm)

    def test_un_rapporto_adimensionale_passa(self):
        @empirica(k=None)
        def raddoppia(k):
            return 2 * k

        self.assertAlmostEqual(raddoppia(4 * cm / (2 * cm)), 4.0,
                               delta=1e-12)

    # -- l'incidente, se la formula fosse stata dichiarata --------------

    def test_la_formula_empirica_in_gradi(self):
        """`angolo / 30` dentro una funzione dichiarata è sicuro.

        Fuori no: quello lo presidia il radiante unità di base.  I due
        controlli coprono momenti diversi.
        """
        @empirica(out_unit=unita.deg, angolo=unita.deg)
        def empirico(angolo):
            return angolo / 30.0

        self.assertAlmostEqual(empirico(11 * unita.deg).asNumber(unita.deg),
                               11.0 / 30.0, delta=1e-12)
        # e l'angolo può arrivare in radianti: viene convertito
        import math
        self.assertAlmostEqual(
            empirico(math.radians(11) * unita.rad).asNumber(unita.deg),
            11.0 / 30.0, delta=1e-12)

    # -- chiamata: posizionali, keyword, default ------------------------

    def test_posizionali_e_keyword_sono_equivalenti(self):
        self.assertEqual(self.fctm(25 * MPa), self.fctm(fck=25 * MPa))

    def test_i_default_si_applicano_e_si_convertono(self):
        @empirica(out_unit=cm, base=cm, spessore=cm)
        def area(base, spessore=20 * mm):
            return base * spessore

        self.assertAlmostEqual(area(10 * cm).asNumber(cm), 20.0, delta=1e-12)
        self.assertAlmostEqual(area(10 * cm, 3 * cm).asNumber(cm), 30.0,
                               delta=1e-12)

    def test_un_default_numerico_dove_serve_un_unita_protesta(self):
        """Il default non è una scorciatoia: passa dallo stesso vaglio."""
        @empirica(out_unit=cm, base=cm, spessore=cm)
        def area(base, spessore=2.0):
            return base * spessore

        with self.assertRaises(TypeError):
            area(10 * cm)

    # -- gli errori di dichiarazione, visti all'import ------------------

    def test_un_parametro_non_dichiarato_si_vede_subito(self):
        with self.assertRaises(Unum.UnumError) as ctx:
            @empirica(out_unit=MPa, fck=MPa)
            def due(fck, gamma):
                return fck / gamma
        self.assertIn('gamma', str(ctx.exception))

    def test_un_nome_inventato_si_vede_subito(self):
        with self.assertRaises(Unum.UnumError) as ctx:
            @empirica(out_unit=MPa, fkc=MPa)
            def uno(fck):
                return fck
        self.assertIn('fkc', str(ctx.exception))

    def test_args_e_kwargs_non_si_dichiarano(self):
        with self.assertRaises(Unum.UnumError) as ctx:
            @empirica(out_unit=MPa)
            def variabile(*valori):
                return sum(valori)
        self.assertIn('valori', str(ctx.exception))

    # -- l'involucro non deve nascondere la funzione --------------------

    def test_conserva_nome_e_docstring(self):
        self.assertEqual(self.fctm.__name__, 'fctm')
        self.assertIn('NTC', self.fctm.__doc__)

if __name__ == '__main__':
    unittest.main()
