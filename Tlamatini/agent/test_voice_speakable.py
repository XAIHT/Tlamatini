# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 2: what she says out loud (agent/voice_speakable.py)."""
from django.test import SimpleTestCase

from agent import host_voice
from agent import voice_speakable as vs


def spoken(text, language="en", step=0, **options):
    """The captions of every sentence, feeding ``step`` characters at a time (0 = all at once)."""
    chunker = vs.SpeechChunker(language, **options)
    out = []
    if step:
        for index in range(0, len(text), step):
            out += chunker.feed(text[index:index + step])
    else:
        out += chunker.feed(text)
    out += chunker.finish()
    return [sentence.text for sentence in out]


STREAM_SAMPLES = [
    "Yes, Angela, Ollama is running with two models loaded. It answered in 1.2 s and used 50% of 6 GB.",
    "Dr. Smith arrived at 3.14 pm with 1,000 people. J. R. R. Tolkien wrote it, e.g. The Hobbit. Done!",
    "Here is the script:\nBEGIN-CODE<<<C:/work/report.py>>>\nprint('hi. there.')\nEND-CODE\nRun it when you like.",
    "Steps:\n- First open the folder C:\\Development\\XAIHT\\Tlamatini.\n- Then read https://github.com/XAIHT.\n"
    "- Third.\n- Fourth.\n- Fifth.\nThat is all for now, Angela.",
    "| Name | Size |\n|---|---|\n| a | 1 |\n| b | 2 |\n| c | 3 |\nThe table shows three files clearly.",
    "<p>Hello <b>Angela</b>.</p><table><tr><th>x</th></tr><tr><td>1</td></tr><tr><td>2</td></tr></table>"
    " Next we go on with the plan.",
    "Well, Angela, this is a rather long first sentence that keeps going, with many clauses. END-RESPONSE",
    "<think>Private reasoning. Many words.</think>The answer is 42, Angela, and nothing else matters.",
    "✅ All tests passed 🎉 and the build is green, Angela.",
    "```python\nx = 1. y\n```\nListo, Angela, ya quedó todo como querías.",
]


class ChunkerTests(SimpleTestCase):
    def test_a_sentence_is_released_the_moment_it_is_complete(self):
        chunker = vs.SpeechChunker("en")
        first = chunker.feed("Ollama is running with two models loaded on the graphics card. It ans")
        self.assertEqual([s.text for s in first], ["Ollama is running with two models loaded on the graphics card."])
        self.assertEqual(chunker.feed("wered quickly."), [])     # no space after the period yet
        self.assertEqual([s.text for s in chunker.finish()], ["It answered quickly."])

    def test_any_split_of_the_stream_gives_the_same_sentences(self):
        for text in STREAM_SAMPLES:
            whole = spoken(text)
            self.assertTrue(whole, text)
            for step in (1, 2, 5, 13):
                self.assertEqual(spoken(text, step=step), whole, (text, step))

    def test_numbers_abbreviations_and_initials_do_not_end_a_sentence(self):
        self.assertEqual(
            spoken("Dr. Smith arrived at 3.14 pm with 1,000 people. J. R. R. Tolkien wrote it, e.g. "
                   "The Hobbit, and more."),
            ["Dr. Smith arrived at 3.14 pm with 1,000 people.",
             "J. R. R. Tolkien wrote it, e.g. The Hobbit, and more."])

    def test_etc_ends_a_sentence_only_before_a_capital(self):
        self.assertEqual(spoken("Bring apples, pears, etc. and some bread for the trip. Then we leave early."),
                         ["Bring apples, pears, etc. and some bread for the trip.", "Then we leave early."])
        self.assertEqual(spoken("We packed apples, pears and bread, etc. Then we left very early."),
                         ["We packed apples, pears and bread, etc.", "Then we left very early."])

    def test_the_first_sentence_may_end_at_a_comma_when_it_is_long(self):
        self.assertEqual(
            spoken("Well, Angela, this is a rather long first sentence that keeps going, with many "
                   "clauses after it and still more words."),
            ["Well, Angela, this is a rather long first sentence that keeps going,",
             "with many clauses after it and still more words."])

    def test_but_not_when_the_sentence_ends_a_few_words_later(self):
        self.assertEqual(spoken("The build finished without any errors, Angela. Next comes the report."),
                         ["The build finished without any errors, Angela.", "Next comes the report."])

    def test_short_pieces_are_joined_to_the_next(self):
        self.assertEqual(spoken("Sure. Done. Now the long part of the answer begins here."),
                         ["Sure. Done. Now the long part of the answer begins here."])

    def test_long_sentences_are_split_and_nothing_is_lost(self):
        text = "This sentence is deliberately very long, " * 12 + "and it ends here."
        pieces = spoken(text)
        self.assertGreater(len(pieces), 2)
        self.assertTrue(all(len(piece) <= vs.MAX_UNIT_CHARS for piece in pieces), pieces)
        self.assertEqual(" ".join(pieces).split(), text.split())

    def test_end_response_is_never_spoken_even_in_pieces(self):
        text = "The build finished and all the tests passed. END-RES" + "PONSE"
        for step in (0, 3, 4):
            self.assertEqual(spoken(text, step=step), ["The build finished and all the tests passed."])

    def test_hidden_reasoning_is_never_spoken(self):
        self.assertEqual(spoken("<think>Private. Reasoning.</think>The answer is 42, and nothing else matters."),
                         ["The answer is 42, and nothing else matters."])


class OnScreenTests(SimpleTestCase):
    def test_code_stays_on_screen_and_she_names_it(self):
        self.assertEqual(spoken("Here it is:\nBEGIN-CODE<<<C:/work/report.py>>>\nx = 1. y\nEND-CODE\nRun it later."),
                         ["Here it is: I've put the code for report.py on screen.", "Run it later."])
        self.assertEqual(spoken("```js\nlet a = 1;\n```\nThat is the whole function, Angela."),
                         ["I've put some code on screen.", "That is the whole function, Angela."])

    def test_tables_say_how_many_rows(self):
        html = "<table><tr><th>A</th></tr>" + "<tr><td>x</td></tr>" * 12 + "</table>"
        self.assertEqual(spoken(html), ["There's a table with twelve rows on screen."])
        markdown = "| A | B |\n|---|---|\n| 1 | 2 |\nThat was the only row, Angela."
        self.assertEqual(spoken(markdown), ["There's a table with one row on screen.",
                                            "That was the only row, Angela."])

    def test_long_lists_name_three_items_and_count_the_rest(self):
        items = "".join("- Item number %d of the list.\n" % n for n in range(1, 10))
        self.assertEqual(spoken(items + "That is everything for today, Angela."),
                         ["Item number 1 of the list.", "Item number 2 of the list.",
                          "Item number 3 of the list.",
                          "And six more on screen. That is everything for today, Angela."])
        html = "<ul>" + "".join("<li>Point %d is here</li>" % n for n in range(1, 6)) + "</ul>"
        self.assertEqual(spoken(html), ["Point 1 is here. Point 2 is here.", "Point 3 is here. And two more on screen."])
        self.assertEqual(spoken("- First step\n- Second step, and the last one\nDone, Angela."),
                         ["First step. Second step, and the last one.", "Done, Angela."])

    def test_links_and_paths_are_named_not_read(self):
        self.assertEqual(vs.clean_inline("See https://www.github.com/XAIHT/Tlamatini/issues?q=1.", "en"),
                         "See a link to github.com.")
        self.assertEqual(vs.clean_inline("Open the link https://ollama.com/library now", "en"),
                         "Open the link ollama.com now")
        self.assertEqual(vs.clean_inline(r"I saved C:\Development\XAIHT\report.pdf for you", "en"),
                         "I saved the file report.pdf for you")
        self.assertEqual(vs.clean_inline(r"Open the folder C:\Development\XAIHT\Tlamatini", "en"),
                         "Open the folder Tlamatini")
        self.assertEqual(vs.clean_inline("It is in /home/ana/notes/ and ~/work/plan.txt", "en"),
                         "It is in the folder notes and the file plan.txt")
        self.assertEqual(vs.clean_inline("Read [the guide](https://example.com/guide) and the and/or rule", "en"),
                         "Read the guide and the and/or rule")

    def test_markdown_html_and_emojis_are_never_read(self):
        self.assertEqual(vs.clean_inline("## **Bold** and *italic* with `code` and ~~old~~ <b>tags</b> 🎉", "en"),
                         "Bold and italic with code and old tags")
        self.assertEqual(vs.clean_inline("Tests ✓, build ⚠.", "en"), "Tests done, build warning.")
        self.assertEqual(vs.clean_inline("✅ All tests passed", "en"), "All tests passed")
        self.assertEqual(vs.clean_inline("voice_mode_settings &amp; more", "en"), "voice mode settings & more")

    def test_units_are_said_like_a_person(self):
        self.assertEqual(vs.clean_inline("It took 1.2 s, then 300 ms, 1 min, 50 % of 6 GB at 3.5 GHz.", "en"),
                         "It took 1.2 seconds, then 300 milliseconds, 1 minute, 50 percent of 6 gigabytes "
                         "at 3.5 gigahertz.")
        self.assertEqual(vs.clean_inline("Music of the 1990s, version v1.2 s", "en"), "Music of the 1990s, version v1.2 s")
        self.assertEqual(vs.clean_inline("It is 21°C and 90° outside", "en"), "It is 21 degrees Celsius and 90 degrees outside")

    def test_spanish(self):
        self.assertEqual(spoken("Hola, Ángela. Puse 50 % del archivo /home/ana/notas/plan.txt, p. ej. el resumen. "
                                "Tardó 2 s.", "es"),
                         ["Hola, Ángela. Puse 50 por ciento del archivo plan.txt, p. ej. el resumen.",
                          "Tardó 2 segundos."])
        self.assertEqual(spoken("BEGIN-CODE<<<app.py>>>x\nEND-CODE", "es"), ["Puse el código de app.py en la pantalla."])
        self.assertEqual(vs.describe_table(1, "es"), "Hay una tabla con una fila en la pantalla.")
        self.assertEqual(vs.describe_table(12, "es"), "Hay una tabla con doce filas en la pantalla.")
        self.assertEqual(vs.describe_more(6, "es"), "Y seis más en la pantalla.")
        self.assertEqual(vs.clean_inline("Visita https://github.com/XAIHT ✓", "es"), "Visita un enlace a github.com listo")


class PronunciationTests(SimpleTestCase):
    def test_captions_keep_the_spelling_and_the_voice_reads_the_lexicon(self):
        chunker = vs.SpeechChunker("en")
        sentence = (chunker.feed("Tlamatini checked Ollama and ACPX for the STM32er board just now. ")
                    + chunker.finish())[0]
        self.assertEqual(sentence.text, "Tlamatini checked Ollama and ACPX for the STM32er board just now.")
        self.assertEqual(sentence.spoken, "Tla-ma-tee-nee checked Oh-lah-mah and A C P X for the "
                                          "S T M thirty-two er board just now.")

    def test_spanish_accents_her_name_and_spells_acronyms(self):
        self.assertEqual(vs.pronounce("Angela, Ollama y ACPX con STM32er.", "es"),
                         "Ángela, Olama y A C P X con S T M treinta y dos er.")

    def test_only_whole_words_change(self):
        self.assertEqual(vs.pronounce("MCPs and MCP-Doctor and XMCP", "en"), "M C Ps and MCP-Doctor and XMCP")


class SharedDefinitionTests(SimpleTestCase):
    def test_host_voice_uses_the_same_markup_rules(self):
        answer = ("<p>Done &amp; <b>dusted</b>.</p>"
                  "<table class='exec-report-table'><tr><td>secret</td></tr></table>END-RESPONSE")
        self.assertEqual(host_voice.plain_text(answer), vs.markup_to_text(answer))
        self.assertEqual(vs.markup_to_text(answer), "Done & dusted .")

    def test_the_language_falls_back_to_the_edition(self):
        self.assertEqual(vs.language_of("es-MX"), "es")
        self.assertEqual(vs.language_of("fr"), vs.EDITION_LANGUAGE)
        self.assertEqual(vs.language_of(None), vs.EDITION_LANGUAGE)
