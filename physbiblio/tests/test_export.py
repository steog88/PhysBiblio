#!/usr/bin/env python
"""Test file for the physbiblio.export module.

This file is part of the physbiblio package.
"""

import os
import traceback
import unittest
from unittest.mock import patch

try:
    from physbiblio.bibtexWriter import pbWriter
    from physbiblio.config import pbConfig
    from physbiblio.database import pBDB
    from physbiblio.export import pBExport
    from physbiblio.setuptests import skipTestsSettings, today_ymd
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
class TestExportMethods(unittest.TestCase):
    """Tests for methods in physbiblio.export"""

    def setUp(self):
        """Generate filenames"""
        self.testBibName = os.path.join(pbConfig.dataPath, f"tests_{today_ymd}.bib")
        self.testTexName = os.path.join(pbConfig.dataPath, f"tests_{today_ymd}.tex")

    def tearDown(self):
        """remove files"""
        if os.path.exists(self.testBibName):
            os.remove(self.testBibName)
        if os.path.exists(self.testTexName):
            os.remove(self.testTexName)

    def test_backup(self, *args):
        """Test backup file creation and related"""
        emptyFileName = self.testBibName
        if os.path.exists(emptyFileName):
            os.remove(emptyFileName)
        if os.path.exists(emptyFileName + pBExport.backupExtension):
            os.remove(emptyFileName + pBExport.backupExtension)
        self.assertFalse(pBExport.backupCopy(emptyFileName))
        self.assertFalse(os.path.exists(emptyFileName))
        self.assertFalse(os.path.exists(emptyFileName + pBExport.backupExtension))
        open(emptyFileName, "a").close()
        self.assertTrue(pBExport.backupCopy(emptyFileName))
        self.assertTrue(os.path.exists(emptyFileName + pBExport.backupExtension))
        os.remove(emptyFileName)
        self.assertFalse(os.path.exists(emptyFileName))
        self.assertTrue(pBExport.restoreBackupCopy(emptyFileName))
        self.assertTrue(os.path.exists(emptyFileName))
        with (
            patch("os.path.isfile", side_effect=[False, True, True]) as _isf,
            patch("shutil.copy2", side_effect=[True, IOError]) as _cp2,
            patch("logging.Logger.exception") as _ex,
        ):
            self.assertFalse(pBExport.restoreBackupCopy(emptyFileName))
            self.assertTrue(pBExport.restoreBackupCopy(emptyFileName))
            self.assertFalse(pBExport.restoreBackupCopy(emptyFileName))
            _ex.assert_called_once()
        self.assertTrue(pBExport.rmBackupCopy(emptyFileName))
        self.assertFalse(os.path.exists(emptyFileName + pBExport.backupExtension))

    def test_offlineExports(self, *args):
        """Test of offline export functions exportSelected,
        updateExportedBib
        """
        testBibName = self.testBibName
        sampleList = [
            {"bibtex": '@article{empty,\nauthor="me",\ntitle="no"\n}'},
            {"bibtex": '@article{empty2,\nauthor="me2",\ntitle="yes"\n}'},
        ]
        sampleTxt = (
            '@article{empty,\nauthor="me",\ntitle="no"\n}\n'
            + '@article{empty2,\nauthor="me2",\ntitle="yes"\n}\n'
        )
        pBDB.bibs.lastFetched = sampleList
        pBExport.exportLast(testBibName)
        with open(testBibName) as f:
            self.assertEqual(f.read(), sampleTxt)
        os.remove(testBibName)

        sampleList = [{"bibtex": "@article{empty2,\nauthor={me2},\ntitle={yes}\n}"}]
        sampleTxt = "@article{empty2,\nauthor={me2},\ntitle={yes}\n}\n"
        pBExport.exportSelected(testBibName, sampleList)
        with open(testBibName) as f:
            self.assertEqual(f.read(), sampleTxt)

        with patch(
            "physbiblio.database.Entries.getByBibkey",
            return_value=[
                {
                    "bibtexDict": {
                        "ID": "empty2",
                        "ENTRYTYPE": "article",
                        "author": "me et al",
                        "title": "yes",
                    }
                }
            ],
            autospec=True,
        ) as _mock:
            pBExport.updateExportedBib(testBibName, overwrite=True)
        with open(testBibName) as f:
            self.assertEqual(
                f.read().replace(" ", "").replace("\n", ""),
                pbWriter.rewrite(sampleTxt.replace("me2", "me et al"))
                .replace(" ", "")
                .replace("\n", ""),
            )
        pBExport.rmBackupCopy(testBibName)

    def test_exportAll(self, *args):
        """Test of exportAll"""
        testBibName = self.testBibName
        sampleList = [
            {"bibtex": '@Article{empty,\nauthor="me",\ntitle="no"\n}'},
            {"bibtex": '@Article{empty2,\nauthor="me2",\ntitle="yes"\n}'},
        ]
        sampleTxt = (
            '@Article{empty,\nauthor="me",\ntitle="no"\n}\n'
            + '@Article{empty2,\nauthor="me2",\ntitle="yes"\n}\n'
        )
        with patch(
            "physbiblio.database.Entries.fetchCursor",
            return_value=sampleList,
            autospec=True,
        ) as _curs:
            pBExport.exportAll(testBibName)
        with open(testBibName) as f:
            self.assertEqual(f.read(), sampleTxt)
        sampleList = [
            {
                "bibtex": '@Article{empty,\nauthor="me",\ntitle="no"\n}',
                "bibdict": "{}".format(
                    {
                        "ID": "empty",
                        "ENTRYTYPE": "article",
                        "author": "me",
                        "title": "no",
                    }
                ),
                "citations": 12,
            },
            {
                "bibtex": '@Article{empty2,\nauthor="me2",\ntitle="yes"\n}',
                "bibdict": "{}".format(
                    {
                        "ID": "empty2",
                        "ENTRYTYPE": "article",
                        "author": "me2",
                        "title": "yes",
                    }
                ),
                "citations": 32,
            },
        ]
        self.maxDiff = None
        sampleTxt = (
            "@article{empty,\n"
            + '        author = "me",\n'
            + '         title = "no",\n'
            + '     citations = "12",\n'
            + "}\n\n@article{empty2,\n"
            + '        author = "me2",\n'
            + '         title = "yes",\n'
            + '     citations = "32",\n'
            + "}\n\n"
        )
        with patch(
            "physbiblio.database.Entries.fetchCursor",
            return_value=sampleList,
            autospec=True,
        ) as _curs:
            pBExport.exportAll(testBibName, citations=True)
        with open(testBibName) as f:
            self.assertEqual(f.read(), pbWriter.rewrite(sampleTxt).replace("\n\n", ""))

    def test_exportForTexFile(self, *args):
        """test exportForTexFile function with a fake tex and database"""
        testBibName = self.testBibName
        testTexName = self.testTexName
        texString = (
            r"\cite{empty,prova., empty2+}\citep{empty2+}"
            + r"\citet{Gariazzo:2015rra}, \citet{Gariazzo:2017rra}\n"
        )
        with open(testTexName, "w") as f:
            f.write(texString)
        with open(testTexName) as f:
            self.assertEqual(f.read(), texString)

        self.assertFalse(os.path.exists(testBibName))
        with (
            patch(
                "physbiblio.database.CatsEntries.insert",
                return_value=True,
                autospec=True,
            ) as _ceins,
            patch(
                "physbiblio.database.Entries.getByBibtex",
                side_effect=[
                    [
                        {
                            "bibkey": "empty",
                            "bibtexDict": {},
                            "bibtex": '@Article{empty,\nauthor="me",\ntitle="no"\n}',
                        }
                    ],
                    [],
                    [
                        {
                            "bibkey": "empty2+",
                            "bibtexDict": {},
                            "bibtex": '@Article{empty2+,\nauthor="me2",\ntitle="yes"\n}',
                        }
                    ],
                    [
                        {
                            "bibkey": "Gariazzo:2015rra",
                            "bibtexDict": {},
                            "bibtex": "@article{Gariazzo:2015rra,\nauthor= "
                            + '"Gariazzo, S. and others",\ntitle='
                            + '"Light sterile neutrinos",\n}',
                        }
                    ],
                    [],
                ],
                autospec=True,
            ) as _getbbibt,
            patch(
                "physbiblio.database.Entries.getByKey",
                side_effect=[
                    [
                        {
                            "bibkey": "Gariazzo:2015rra",
                            "bibtexDict": {},
                            "bibtex": "@article{Gariazzo:2015rra,\nauthor= "
                            + '"Gariazzo, S. and others",\ntitle='
                            + '"Light sterile neutrinos",\n}',
                        }
                    ],
                    [],
                    [],
                ],
                autospec=True,
            ) as _getbbik,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                side_effect=[
                    "@article{Gariazzo:2015rra,\nauthor= "
                    + '"Gariazzo, S. and others",\ntitle='
                    + '"Light sterile neutrinos",\n}',
                    "@article{Gariazzo:2015rra,\nauthor= "
                    + '"Gariazzo, S. and others",\ntitle='
                    + '"Light sterile neutrinos",\n}',
                    "",
                ],
                autospec=True,
            ) as _mock,
        ):
            output = pBExport.exportForTexFile(
                testTexName,
                testBibName,
                overwrite=True,
                autosave=False,
                checkDuplicates=False,
            )
        self.assertEqual(
            output[0],
            ["empty", "prova.", "empty2+", "Gariazzo:2015rra", "Gariazzo:2017rra"],
        )  # requiredBibkeys
        self.assertEqual(output[1], ["prova.", "Gariazzo:2017rra"])  # missing
        self.assertEqual(output[2], ["Gariazzo:2015rra"])  # retrieved
        self.assertEqual(output[3], ["Gariazzo:2017rra"])  # notFound
        self.assertEqual(output[4], [])  # unexpected
        self.assertEqual(output[5], {"prova.": "Gariazzo:2015rra"})  # newKeys
        self.assertEqual(output[6], 2)  # warnings
        self.assertEqual(output[7], 5)  # total
        self.assertTrue(os.path.exists(testBibName))
        with open(testBibName) as f:
            newTextBib = f.read()
        for t in (
            "%file written by PhysBiblio\n",
            pbWriter.rewrite(
                '@Article{empty,\n        author = "me",\n         title = '
                + '"no",\n}\n\n'
            ),
            pbWriter.rewrite(
                '@Article{prova.,\n        author = "Gariazzo, S. and others",'
                + '\n         title = "Light sterile neutrinos",'
                + "\n}\n\n"
            ),
            pbWriter.rewrite(
                '@Article{empty2+,\n        author = "me2",\n         title = '
                + '"yes",\n}\n\n'
            ),
            pbWriter.rewrite(
                "@Article{Gariazzo:2015rra,\n        author = "
                + '"Gariazzo, S. and others",\n         title = '
                + '"Light sterile neutrinos",\n}\n\n'
            ),
        ):
            self.assertIn(t, newTextBib)

        with open(testTexName, "a") as f:
            f.write(r"\cite{newcite}")
        with (
            patch(
                "physbiblio.database.CatsEntries.insert",
                return_value=True,
                autospec=True,
            ) as _ceins,
            patch(
                "physbiblio.database.Entries.getByBibtex",
                side_effect=[
                    [],
                    [],
                    [],
                    [
                        {
                            "bibkey": "newcite",
                            "bibtexDict": {},
                            "bibtex": '@article{newcite,\nauthor= "myself",\ntitle='
                            + '"some paper",\n}',
                        }
                    ],
                ],
                autospec=True,
            ) as _getbbibt,
            patch(
                "physbiblio.database.Entries.getByKey",
                side_effect=[
                    [],
                    [
                        {
                            "bibkey": "newcite",
                            "bibtexDict": {},
                            "bibtex": '@article{newcite,\nauthor= "myself",\ntitle='
                            + '"some paper",\n}',
                        }
                    ],
                    ["gkk"],
                ],
                autospec=True,
            ) as _getbbik,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                side_effect=[
                    "",
                    '@article{newcite,\nauthor= "myself",\ntitle=' + '"some paper",\n}',
                ],
                autospec=True,
            ) as _mock,
            patch(
                "physbiblio.database.Entries.checkDuplicates",
                return_value="cd",
            ) as _cd,
            patch(
                "physbiblio.database.Entries.printDuplicatesString",
                return_value="pds",
            ) as _pds,
        ):
            output = pBExport.exportForTexFile(testTexName, testBibName, autosave=False)
            _getbbik.assert_any_call(
                pBDB.bibs,
                [
                    "Gariazzo:2015rra",
                    "Gariazzo:2017rra",
                    "empty",
                    "empty2+",
                    "newcite",
                    "prova.",
                ],
                verbose=False,
            )
            _cd.assert_called_once_with(entries=["gkk"])
            _pds.assert_called_once_with("cd")
        self.assertEqual(output[0], ["Gariazzo:2017rra", "newcite"])  # requiredBibkeys
        self.assertEqual(output[1], ["Gariazzo:2017rra", "newcite"])  # missing
        self.assertEqual(output[2], ["newcite"])  # retrieved
        self.assertEqual(output[3], ["Gariazzo:2017rra"])  # notFound
        self.assertEqual(output[4], [])  # unexpected
        self.assertEqual(output[5], {})  # newKeys
        self.assertEqual(output[6], 1)  # warnings
        self.assertEqual(output[7], 6)  # total
        self.assertTrue(os.path.exists(testBibName))
        with open(testBibName) as f:
            newTextBib = f.read()
        for t in (
            "%file written by PhysBiblio\n",
            pbWriter.rewrite(
                '@Article{empty,\n        author = "me",\n         title = '
                + '"no",\n}\n\n'
            ),
            pbWriter.rewrite(
                '@Article{prova.,\n        author = "Gariazzo, S. and others"'
                + ',\n         title = "Light sterile neutrinos",\n}\n\n'
            ),
            pbWriter.rewrite(
                '@Article{empty2+,\n        author = "me2",\n         title = '
                + '"yes",\n}\n\n'
            ),
            pbWriter.rewrite(
                "@Article{Gariazzo:2015rra,\n        author = "
                + '"Gariazzo, S. and others",\n         title = '
                + '"Light sterile neutrinos",\n}\n\n'
            ),
            pbWriter.rewrite(
                '@Article{newcite,\n        author = "myself",'
                + '\n         title = "some paper",\n}\n\n'
            ),
        ):
            self.assertIn(t, newTextBib)

        with open(testTexName, "w") as f:
            f.write(r"\cite{newcite:NOW18}")
        with (
            patch(
                "physbiblio.database.Entries.getByBibtex",
                side_effect=[
                    [
                        {
                            "bibkey": "newcite:now18",
                            "bibtexDict": {},
                            "bibtex": '@article{newcite:now18,\nauthor= "myself",\ntitle='
                            + '"some paper",\n}',
                        }
                    ]
                ],
                autospec=True,
            ) as _getbbibt,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                return_value=[],
                autospec=True,
            ) as _lai,
        ):
            output = pBExport.exportForTexFile(
                testTexName, testBibName, overwrite=True, autosave=False
            )
        self.assertEqual(output[0], ["newcite:NOW18"])  # requiredBibkeys
        self.assertEqual(output[1], [])  # missing
        self.assertEqual(output[2], [])  # retrieved
        self.assertEqual(output[3], [])  # notFound
        self.assertEqual(output[4], [])  # unexpected
        self.assertEqual(output[5], {})  # newKeys
        self.assertEqual(output[6], 0)  # warnings
        self.assertEqual(output[7], 1)  # total
        self.assertTrue(os.path.exists(testBibName))
        with open(testBibName) as f:
            newTextBib = f.read()
        for t in (
            "%file written by PhysBiblio\n",
            pbWriter.rewrite(
                '@Article{newcite:NOW18,\n        author = "myself",\n         '
                + 'title = "some paper",\n}\n\n'
            ),
        ):
            self.assertIn(t, newTextBib)

        with open(testTexName, "w") as f:
            f.write(r"\cite{newcite:NOW18}\cite{bib1}\cite{bib2}")
        bibtex1 = '@Article{newcite,\nauthor="S. Gariazzo",\ntitle=' + '"newtitle"\n}'
        bibtex2 = (
            '@article{bib1,\nauthor="SG",\ntitle=' + '"Light sterile neutrinos",\n}'
        )
        bibtex3 = '@Article{bib2,\nauthor="me",\ntitle="title"\n}'
        with (
            patch(
                "physbiblio.database.Entries.getByBibtex",
                side_effect=[
                    [
                        {
                            "bibkey": "newcite:now18",
                            "bibtexDict": pbWriter.getNewLibrary(bibtex1).entries[0],
                            "bibtex": bibtex1,
                        }
                    ],
                    [
                        {
                            "bibkey": "bib1",
                            "bibtexDict": pbWriter.getNewLibrary(bibtex2).entries[0],
                            "bibtex": bibtex2,
                        }
                    ],
                    [
                        {
                            "bibkey": "bib2",
                            "bibtexDict": pbWriter.getNewLibrary(bibtex3).entries[0],
                            "bibtex": bibtex3,
                        }
                    ],
                ],
                autospec=True,
            ) as _getbbibt,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                return_value=[],
                autospec=True,
            ) as _lai,
        ):
            output = pBExport.exportForTexFile(
                testTexName, testBibName, autosave=False, updateExisting=True
            )
        self.assertEqual(output[0], ["bib1", "bib2"])  # requiredBibkeys
        self.assertEqual(output[1], [])  # missing
        self.assertEqual(output[2], [])  # retrieved
        self.assertEqual(output[3], [])  # notFound
        self.assertEqual(output[4], [])  # unexpected
        self.assertEqual(output[5], {})  # newKeys
        self.assertEqual(output[6], 0)  # warnings
        self.assertEqual(output[7], 3)  # total
        self.assertTrue(os.path.exists(testBibName))
        self.maxDiff = None
        with open(testBibName) as f:
            newTextBib = f.read()
        for t in (
            "%file written by PhysBiblio\n",
            pbWriter.rewrite(
                '@Article{newcite:NOW18,\n        author = "S. Gariazzo",'
                + '\n         title = "newtitle",\n}\n\n'
            ),
            pbWriter.rewrite(
                '@Article{bib1,\n        author = "SG",\n         title = '
                + '"Light sterile neutrinos",\n}\n\n'
            ),
            pbWriter.rewrite(
                '@Article{bib2,\n        author = "me",\n         title = '
                + '"title",\n}\n\n'
            ),
        ):
            self.assertIn(t, newTextBib)

        with open(testTexName, "w") as f:
            f.write(r"\cite{newcite:NOW18}\cite{bib1}")
        bibtex1 = (
            '@Article{newcite:now18,\nauthor="S. Gariazzo",\ntitle=' + '"{newtitle}"\n}'
        )
        bibtex2 = (
            '@article{bib1,\nauthor="SG",\ntitle=' + '"{Light sterile neutrinos}",\n}'
        )
        with (
            patch(
                "physbiblio.database.Entries.getByBibtex",
                side_effect=[
                    [
                        {
                            "bibkey": "newcite:now18",
                            "bibtexDict": pbWriter.getNewLibrary(bibtex1).entries[0],
                            "bibtex": bibtex1,
                        }
                    ],
                    [
                        {
                            "bibkey": "bib1",
                            "bibtexDict": pbWriter.getNewLibrary(bibtex2).entries[0],
                            "bibtex": bibtex2,
                        }
                    ],
                ],
                autospec=True,
            ) as _getbbibt,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                return_value=[],
                autospec=True,
            ) as _lai,
        ):
            output = pBExport.exportForTexFile(
                testTexName, testBibName, autosave=False, removeUnused=True
            )
        self.assertEqual(output[0], [])  # requiredBibkeys
        self.assertEqual(output[1], [])  # missing
        self.assertEqual(output[2], [])  # retrieved
        self.assertEqual(output[3], [])  # notFound
        self.assertEqual(output[4], [])  # unexpected
        self.assertEqual(output[5], {})  # newKeys
        self.assertEqual(output[6], 0)  # warnings
        self.assertEqual(output[7], 2)  # total
        self.assertTrue(os.path.exists(testBibName))
        self.maxDiff = None
        with open(testBibName) as f:
            newTextBib = f.read()
        for t in (
            "%file written by PhysBiblio\n",
            pbWriter.rewrite(
                '@Article{newcite:NOW18,\n        author = "S. Gariazzo",'
                + '\n         title = "newtitle",\n}\n\n'
            ),
            pbWriter.rewrite(
                '@Article{bib1,\n        author = "SG",\n         '
                + 'title = "Light sterile neutrinos",\n}\n\n'
            ),
        ):
            self.assertIn(t, newTextBib)

        with open(testTexName, "w") as f:
            f.write(r"\cite{newcite}")
        bibtex1 = '@Article{newcite,\nauthor="S. Gariazzo",' + '\ntitle="{title}"\n}'
        with (
            patch(
                "physbiblio.database.Entries.getByBibtex",
                side_effect=[
                    [
                        {
                            "bibkey": "newcite",
                            "bibtexDict": pbWriter.getNewLibrary(bibtex1).entries[0],
                            "bibtex": bibtex1,
                        }
                    ]
                ],
                autospec=True,
            ) as _getbbibt,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                return_value=[],
                autospec=True,
            ) as _lai,
        ):
            output = pBExport.exportForTexFile(
                testTexName, testBibName, autosave=False, overwrite=True
            )
        self.assertEqual(output[0], ["newcite"])  # requiredBibkeys
        self.assertEqual(output[1], [])  # missing
        self.assertEqual(output[2], [])  # retrieved
        self.assertEqual(output[3], [])  # notFound
        self.assertEqual(output[4], [])  # unexpected
        self.assertEqual(output[5], {})  # newKeys
        self.assertEqual(output[6], 0)  # warnings
        self.assertEqual(output[7], 1)  # total
        self.assertTrue(os.path.exists(testBibName))
        self.maxDiff = None
        with open(testBibName) as f:
            newTextBib = f.read()
        for t in (
            "%file written by PhysBiblio\n",
            pbWriter.rewrite(
                '@Article{newcite,\n        author = "S. Gariazzo",'
                + '\n         title = "{title}",\n}\n\n'
            ),
        ):
            self.assertIn(t, newTextBib)

        with open(testBibName, "w") as f:
            f.write(
                "%file written by PhysBiblio\n"
                + '@Article{empty,\n    author = "me",\n         title = '
                + '"{no}",\n}\n\n'
                + '@Article{prova,\n  author = "Gariazzo, S. and others",'
                + '\n         title = "{Light sterile neutrinos}",'
                + "\n\n"
                + '@Article{empty2,\n   author = "",\n         title = '
                + '"{yes}",\n}\n\n'
                + "@Article{Gariazzo:2015rra,\n        author = "
                + '"Gariazzo, S. and others",\n         %title = '
                + '"{Light sterile neutrinos}",\n}\n\n'
            )
        with (
            patch(
                "physbiblio.database.Entries.getByBibtex", autospec=True
            ) as _getbbibt,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                return_value=[],
                autospec=True,
            ) as _lai,
        ):
            output = pBExport.exportForTexFile(
                testTexName,
                testBibName,
                autosave=False,
                removeUnused=True,
                updateExisting=True,
            )
        self.assertEqual(output[0], ["newcite"])  # requiredBibkeys
        self.assertEqual(output[1], ["newcite"])  # missing
        self.assertEqual(output[2], [])  # retrieved
        self.assertEqual(output[3], ["newcite"])  # notFound
        self.assertEqual(output[4], [])  # unexpected
        self.assertEqual(output[5], {})  # newKeys
        self.assertEqual(output[6], 1)  # warnings
        self.assertEqual(output[7], 1)  # total
        self.assertTrue(os.path.exists(testBibName))
        with open(testBibName) as f:
            newTextBib = f.read()
        self.assertEqual(newTextBib, "%file written by PhysBiblio\n")

        os.remove(testBibName)
        with (
            patch("logging.Logger.exception") as _er,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                return_value=[],
                autospec=True,
            ) as _lai,
        ):
            output = pBExport.exportForTexFile(testTexName, testBibName, autosave=False)
            _er.assert_any_call(f"Cannot read file {testBibName}.\nCreating one.")
        self.assertEqual(len(output), 8)
        self.assertTrue(os.path.exists(testBibName))
        with (
            patch("logging.Logger.exception") as _ex,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                return_value=[],
                autospec=True,
            ) as _lai,
        ):
            self.assertFalse(
                pBExport.exportForTexFile(
                    testTexName, "/surely/not/existing/path.bib", autosave=False
                )
            )
            _ex.assert_any_call("Cannot create file /surely/not/existing/path.bib!")

        texString = (
            r"\cite{someA&A...123,prova., empty2+}\citep{empty2+}"
            + r"\citet{Gariazzo:2015rra}, \citet{Gariazzo:2017rra}\n"
        )
        with open(testTexName, "w") as f:
            f.write(texString)
        with (
            patch(
                "physbiblio.database.Entries.getByBibtex",
                return_value=[
                    {
                        "bibkey": "newcite:now18",
                        "bibtexDict": pbWriter.getNewLibrary(bibtex1).entries[0],
                        "bibtex": bibtex1,
                    }
                ],
                autospec=True,
            ) as _getbbibt,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                return_value=[],
                autospec=True,
            ) as _lai,
        ):
            output = pBExport.exportForTexFile(testTexName, testBibName, autosave=False)
        self.assertEqual(
            output[0],
            [
                "someA&A...123",
                "prova.",
                "empty2+",
                "Gariazzo:2015rra",
                "Gariazzo:2017rra",
            ],
        )  # requiredBibkeys
        self.assertEqual(output[1], [])  # missing
        self.assertEqual(output[2], [])  # retrieved
        self.assertEqual(output[3], [])  # notFound
        self.assertEqual(output[4], [])  # unexpected
        self.assertEqual(output[5], {})  # newKeys
        self.assertEqual(output[6], 0)  # warnings
        self.assertEqual(output[7], 5)  # total

        with open(testBibName, "w") as f:
            f.write(
                "%file written by PhysBiblio\n"
                + '@Article{empty,\n    author = "me",\n         title = '
                + '"{no}",\n}\n\n'
                + '@Article{prova,\n  author = "Gariazzo, S. and others",'
                + '\n         title = "{Light sterile neutrinos}",'
                + "}\n\n"
                + '@Article{empty2,\n   author = "boh",\n         title = '
                + '"{yes}",\n}\n\n'
                + "@Article{Gariazzo:2015rra,\n        author = "
                + '"Gariazzo, S. and others",\n         title = '
                + '"{Light sterile neutrinos}",\n}\n\n'
            )
        with open(testTexName, "w") as f:
            f.write(
                r"\cite{prova,empty2}\citep{empty}"
                + r"\citet{Gariazzo:2015rra}, \citet{Gariazzo:2017rra}\n"
            )
        with (
            patch(
                "physbiblio.database.Entries.getByBibtex",
                return_value=[],
                autospec=True,
            ) as _getbbibt,
            patch(
                "physbiblio.database.Entries.loadAndInsert",
                return_value=[],
                autospec=True,
            ) as _lai,
        ):
            output = pBExport.exportForTexFile(
                testTexName, testBibName, autosave=False, reorder=True
            )
        self.assertEqual(output[0], ["Gariazzo:2017rra"])  # requiredBibkeys
        self.assertEqual(output[1], ["Gariazzo:2017rra"])  # missing
        self.assertEqual(output[2], [])  # retrieved
        self.assertEqual(output[3], ["Gariazzo:2017rra"])  # notFound
        self.assertEqual(output[4], [])  # unexpected
        self.assertEqual(output[5], {})  # newKeys
        self.assertEqual(output[6], 1)  # warnings
        self.assertEqual(output[7], 5)  # total
        with open(testBibName) as f:
            newTextBib = f.readlines()
        useful = [x for x in newTextBib if "@" in x]
        for i, e in enumerate(["empty", "empty2", "Gariazzo:2015rra", "prova"]):
            self.assertIn(e, useful[i])


if __name__ == "__main__":
    unittest.main()
