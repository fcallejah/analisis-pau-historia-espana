import importlib.util
import os
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("reconstruccion", ROOT / "scripts/reconstruir-1995-96.py")
reconstruction = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reconstruction)


def normalize(text):
    text = re.sub(r"\b[1-5]\.\s*", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"\s+([.,:;])", r"\1", text)


class BodyText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_body = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.in_body = True

    def handle_endtag(self, tag):
        if tag == "body":
            self.in_body = False

    def handle_data(self, data):
        if self.in_body:
            self.parts.append(data)


class ReconstructionTest(unittest.TestCase):
    def test_both_pages_contain_all_reconstructed_text(self):
        pdf = PdfReader(reconstruction.OUTPUT)
        self.assertEqual(len(pdf.pages), 2)
        for page, option in zip(pdf.pages, ("option-a", "option-b")):
            with self.subTest(option=option):
                self.assertAlmostEqual(float(page.mediabox.width), 595, delta=1)
                self.assertAlmostEqual(float(page.mediabox.height), 842, delta=1)
                body = BodyText()
                body.feed(reconstruction.page_html(option))
                self.assertEqual(normalize(page.extract_text()), normalize(" ".join(body.parts)))

    @unittest.skipUnless(os.environ.get("EXAMEN_1996_ORIGINAL"), "Falta el PDF original")
    def test_matches_every_word_of_original(self):
        original = PdfReader(os.environ["EXAMEN_1996_ORIGINAL"])
        reconstructed = PdfReader(reconstruction.OUTPUT)
        self.assertEqual(len(original.pages), len(reconstructed.pages))
        for source, output in zip(original.pages, reconstructed.pages):
            self.assertEqual(
                re.sub(r"\s+", " ", source.extract_text()).strip(),
                re.sub(r"\s+", " ", output.extract_text()).strip(),
            )


if __name__ == "__main__":
    unittest.main()
