#!/usr/bin/env python
"""Test file for the physbiblio.bibtexWriter module.

This file is part of the physbiblio package.
"""

import traceback
import unittest

import bibtexparser

try:
    from physbiblio.bibtexWriter import PBBibTexWriter, pbWriter
    from physbiblio.setuptests import patch, skipTestsSettings
except ImportError:
    print("Could not find physbiblio and its modules!")
    raise
except Exception:
    print(traceback.format_exc())


@unittest.skipIf(skipTestsSettings.long, "Long tests")
@patch("logging.Logger.debug")
@patch("logging.Logger.info")
@patch("logging.Logger.warning")
@patch("logging.Logger.exception")
class TestWebImportMethods(unittest.TestCase):
    """Test the functions that writes bibtexs."""

    def test_properties(self, *args):
        """Test properties of the pbWriter object"""
        self.assertIsInstance(pbWriter, PBBibTexWriter)
        # order of fields in output
        self.assertEqual(
            pbWriter.display_order,
            [
                "author",
                "collaboration",
                "title",
                "booktitle",
                "publisher",
                "journal",
                "volume",
                "year",
                "pages",
                "russian",
                "archiveprefix",
                "primaryclass",
                "eprint",
                "doi",
                "reportNumber",
            ],
        )
        self.assertEqual(
            pbWriter.bracket_fields,
            [
                "title",
                "booktitle",
                "www",
                "note",
                "abstract",
                "comment",
                "article",
                "url",
            ],
        )
        self.assertEqual(
            pbWriter.excluded_fields,
            ["adsnote", "adsurl", "slaccitation", "ENTRYTYPE", "ID"],
        )

    def test_getNewLibrary(self, *args):
        """Test getNewLibrary"""
        el = bibtexparser.Library()
        self.assertEqual(pbWriter.getNewLibrary("").entries, el.entries)
        self.assertEqual(pbWriter.getNewLibrary(123).entries, el.entries)
        with patch("bibtexparser.parse_string", return_value="ps") as _ps:
            self.assertEqual(pbWriter.getNewLibrary("attempt"), "ps")
            _ps.assert_called_once_with("attempt")

    def test_bibtexWrite(self, *args):
        """Test _entry_to_bibtex"""
        basicEntry = {
            "ID": "test",
            "ENTRYTYPE": "article",
            "author": "me",
            "title": "My title",
        }
        lib = pbWriter.getNewLibrary()
        lib.add(pbWriter.olddict2Entry(basicEntry))
        self.assertEqual(
            pbWriter.write(lib).strip(),
            pbWriter.rewrite(
                '@Article{test,\n        author = "me",\n         '
                + 'title = "My title",\n}'
            ).strip(),
        )
        entry = dict(basicEntry)
        entry["ENTRYTYPE"] = "proceeding"
        entry["eprint"] = "1721"
        entry["slaccitation"] = "1721"
        entry["title"] = "my title"
        lib = pbWriter.getNewLibrary()
        lib.add(pbWriter.olddict2Entry(entry))
        self.assertEqual(
            pbWriter.write(lib).strip(),
            pbWriter.rewrite(
                '@Proceeding{test,\n        author = "me",\n         '
                + 'title = "my title",\n        eprint = "1721",\n}'
            ).strip(),
        )
        entry = dict(basicEntry)
        entry["ENTRYTYPE"] = "custom"
        entry["myfield"] = "abcd"
        entry["journal"] = "JCAP"
        entry["title"] = "{My} title"
        lib = pbWriter.getNewLibrary()
        lib.add(pbWriter.olddict2Entry(entry))
        self.assertEqual(
            pbWriter.write(lib).strip(),
            pbWriter.rewrite(
                '@Custom{test,\n        author = "me",\n         '
                + 'title = "{My} title",\n       journal = "JCAP",'
                + '\n       myfield = "abcd",\n}'
            ).strip(),
        )

    def test_write(self, *args):
        """Test write"""
        basicEntry = {
            "ID": "test",
            "ENTRYTYPE": "article",
            "journal": "JRN",
            "author": "me",
            "title": "My title",
        }
        lib = pbWriter.getNewLibrary()
        lib.add(pbWriter.olddict2Entry(basicEntry))
        olib = pbWriter._reorder_entry_fields(lib)
        with patch("bibtexparser.write_string", return_value="abcd") as _w:
            self.assertEqual(pbWriter.write(lib), "abcd")
            _w.assert_called_once_with(olib)

    def test_rewrite(self, *args):
        """Test rewrite"""
        basicEntry = {
            "ID": "test",
            "ENTRYTYPE": "article",
            "journal": "JRN",
            "author": "me",
            "title": "My title",
        }
        lib = pbWriter.getNewLibrary()
        lib.add(pbWriter.olddict2Entry(basicEntry))
        bibtex = pbWriter.write(lib)

        with (
            patch(
                "physbiblio.bibtexWriter.PBBibTexWriter.write", return_value="abcd"
            ) as _w,
            patch(
                "physbiblio.bibtexWriter.PBBibTexWriter.getNewLibrary",
                return_value="lib",
            ) as _g,
        ):
            self.assertEqual(pbWriter.rewrite("bibtex"), "abcd")
            _w.assert_called_once_with("lib")
        self.assertEqual(
            pbWriter.rewrite(
                '@article{test,author="me",\ntitle="My title",\njournal="JRN",}'
            ),
            bibtex,
        )


if __name__ == "__main__":
    unittest.main()
