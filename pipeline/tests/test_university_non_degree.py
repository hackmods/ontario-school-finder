import unittest
from io import BytesIO
from unittest.mock import patch

import openpyxl

from pipeline import fetch, university_non_degree as non_degree


def workbook():
    book = openpyxl.Workbook()
    book.active.title = "List"
    book.active.append((*non_degree.HEADERS, None))
    for index, (name, dli) in enumerate(non_degree.UNIVERSITIES, start=1):
        book.active.append((name, dli, f"TEST-{index}", " Example program ", "unvalidated text", 3.0103,
                            "Environmental studies", "Études de l'environnement"))
    return book


class UniversityNonDegreeTest(unittest.TestCase):
    def test_attach_uses_source_classification_without_publishing_dli_or_website(self):
        book = workbook()
        institutions = [{"id": name, "type": "university"} for name in non_degree.UNIVERSITIES.values()]
        institutions.extend([{"id": "another-university", "type": "university"},
                             {"id": "a-college", "type": "college"}])

        stream = BytesIO()
        book.save(stream)
        with patch.object(fetch, "download", return_value=stream) as download:
            non_degree.attach(institutions, log=lambda _: None)
        download.assert_called_once_with("univ-non-degree-2025-05",
                                         non_degree.sources.UNIV_NON_DEGREE_RESOURCE["url"], expect="xlsx")
        self.assertEqual(institutions[0]["non_degree"], [{
            "id": "TEST-1", "title": "Example program", "cip": "03.0103", "en": "Environmental studies",
            "fr": "Études de l'environnement", "source_id": "univ-non-degree-2025-05",
        }])
        self.assertEqual(institutions[-2]["non_degree"], [])
        self.assertNotIn("non_degree", institutions[-1])

    def test_rejects_incorrect_university_pair_and_malformed_programs(self):
        for cell, value, error in [
            ("B2", "O19395535971", "unrecognized university and DLI pair"),
            ("C2", "?", "invalid program ID"),
            ("F2", 3.01031, "would lose precision"),
            ("H2", None, "expected program title and both CIP titles"),
            ("H2", "Other title", "inconsistent bilingual titles"),
        ]:
            with self.subTest(cell=cell, value=value):
                book = workbook()
                book.active[cell] = value
                with self.assertRaisesRegex(fetch.SchemaChanged, error):
                    non_degree.parse(book, "test")

    def test_rejects_duplicate_program_id_at_same_university(self):
        book = workbook()
        book.active.append(tuple(cell.value for cell in book.active[2]))
        with self.assertRaisesRegex(fetch.SchemaChanged, "duplicate program ID"):
            non_degree.parse(book, "test")
