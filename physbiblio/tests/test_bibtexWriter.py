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

    def test_reorderEntry(self, *args):
        """Test reorderEntry"""
        fld = (
            ("author", "me"),
            ("title", "My title"),
            ("journal", "JRN"),
            ("abstract", "abd"),
            ("otherfield", "empty"),
        )
        fields = [bibtexparser.model.Field(k, v) for k, v in fld]
        basicEntryOrd = bibtexparser.model.Entry("article", "test", fields)
        for ef in (
            (
                ("abstract", "abd"),
                ("author", "me"),
                ("journal", "JRN"),
                ("otherfield", "empty"),
                ("title", "My title"),
            ),
            (
                ("abstract", "abd"),
                ("otherfield", "empty"),
                ("journal", "JRN"),
                ("author", "me"),
                ("title", "My title"),
                ("ID", "test"),
            ),
            (
                ("adsnote", "some note"),
                ("abstract", "abd"),
                ("otherfield", "empty"),
                ("journal", "JRN"),
                ("author", "me"),
                ("title", "My title"),
            ),
        ):
            f = [bibtexparser.model.Field(k, v) for k, v in ef]
            e = bibtexparser.model.Entry("article", "test", f)
            self.assertEqual(pbWriter.reorderEntry(e), basicEntryOrd)

    def test_bibtexWrite(self, *args):
        """Test write"""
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

    def test_reorder_entry_fields(self, *args):
        """Test _reorder_entry_fields"""
        rlib = pbWriter.getNewLibrary()
        for fld, key in (
            (
                (
                    ("author", "me"),
                    ("title", "My title"),
                    ("journal", "JRN"),
                    ("abstract", "abd"),
                    ("otherfield", "empty"),
                ),
                "test1",
            ),
            (
                (
                    ("author", "mee"),
                    ("title", "My 2 title"),
                    ("journal", "RN"),
                    ("otherfield", "no"),
                ),
                "test2",
            ),
        ):
            fields = [bibtexparser.model.Field(k, v) for k, v in fld]
            rlib.add(bibtexparser.model.Entry("article", key, fields))
        nlib = pbWriter.getNewLibrary()
        for fld, key in (
            (
                (
                    ("journal", "JRN"),
                    ("abstract", "abd"),
                    ("author", "me"),
                    ("title", "My title"),
                    ("otherfield", "empty"),
                ),
                "test1",
            ),
            (
                (
                    ("adsnote", "empty"),
                    ("journal", "RN"),
                    ("author", "mee"),
                    ("title", "My 2 title"),
                    ("otherfield", "no"),
                ),
                "test2",
            ),
        ):
            fields = [bibtexparser.model.Field(k, v) for k, v in fld]
            nlib.add(bibtexparser.model.Entry("article", key, fields))
        olib = pbWriter._reorder_entry_fields(nlib)
        for e, r in zip(olib.entries, rlib.entries):
            self.assertEqual(e, r)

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
        with (
            patch("bibtexparser.write_string", return_value="abcd") as _w,
            patch(
                "physbiblio.bibtexWriter.PBBibTexWriter._reorder_entry_fields",
                return_value=olib,
            ) as _re,
        ):
            self.assertEqual(pbWriter.write(lib), "abcd")
            _w.assert_called_once_with(olib)
            _re.assert_called_once_with(lib)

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
