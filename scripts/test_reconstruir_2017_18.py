import importlib.util
import re
import unittest
from html import unescape
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("reconstruccion_2018", ROOT / "scripts/reconstruir-2017-18.py")
reconstruction = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reconstruction)


def squash(text):
    return re.sub(r"\s+", "", text)


class Reconstruction2018Test(unittest.TestCase):
    def test_each_page_contains_all_of_its_text(self):
        pdf = PdfReader(reconstruction.OUTPUT)
        self.assertEqual(len(pdf.pages), 2)
        for page, letter in zip(pdf.pages, reconstruction.OPTIONS):
            with self.subTest(option=letter):
                self.assertAlmostEqual(float(page.mediabox.width), 595, delta=1)
                self.assertAlmostEqual(float(page.mediabox.height), 842, delta=1)
                body = reconstruction.page_html(letter).split("<body>")[1]
                expected = unescape(re.sub(r"<[^>]+>", " ", body))
                self.assertEqual(squash(page.extract_text()), squash(expected))

    def test_each_page_keeps_the_official_look(self):
        pdf = PdfReader(reconstruction.OUTPUT)
        for number, page in enumerate(pdf.pages, start=1):
            with self.subTest(page=number):
                self.assertEqual(len(page.images), 1, "falta el logotipo")
                fonts = {str(font.get_object()["/BaseFont"]).split("+")[-1]
                         for font in page["/Resources"]["/Font"].values()}
                self.assertIn("LiberationSerif-Bold", fonts)
                self.assertIn("LiberationSansNarrow", fonts)
                self.assertIn("no es un facsímil", page.extract_text())


if __name__ == "__main__":
    unittest.main()
