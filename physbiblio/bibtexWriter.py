"""Module that contains the PBBibTexWriter class.

This file is part of the physbiblio package.
"""

import bibtexparser


class PBBibTexWriter:
    """This class is used to store the configuration for bibtexparser.write"""

    def __init__(self):
        """Constructor for the PBBibTexWriter class.
        Uses parent class constructor
        and adds some additional properties.
        """
        self.bwriterconfig = bibtexparser.BibtexFormat()
        # order of fields in output
        self.display_order = [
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
        ]
        self.excluded_fields = ["adsnote", "adsurl", "slaccitation", "ENTRYTYPE", "ID"]

    def getNewLibrary(self, string=""):
        """Create a new bibtexparser.Library"""
        if isinstance(string, str) and string:
            return bibtexparser.parse_string(string)
        return bibtexparser.Library()

    def reorderEntry(self, entry):
        """Reorder Fields from an existing Entry"""
        keys = [f.key for f in entry.fields]
        fields = [i for i in self.display_order if i in keys]
        # then all the other fields sorted alphabetically
        fields += [
            i
            for i in sorted(keys)
            if i not in self.display_order and i not in self.excluded_fields
        ]
        fields = [entry.fields_dict[k] for k in fields]
        return bibtexparser.model.Entry(entry.entry_type, entry.key, fields)

    def olddict2Entry(self, dic):
        """Convert an old dict to a new Entry"""
        fields = [i for i in self.display_order if i in dic]
        # then all the other fields sorted alphabetically
        fields += [
            i
            for i in sorted(dic)
            if i not in self.display_order and i not in self.excluded_fields
        ]
        fields = [bibtexparser.model.Field(k, dic[k]) for k in fields]
        return bibtexparser.model.Entry(dic["ENTRYTYPE"], dic["ID"], fields)

    def olddict2Library(self, dic):
        """Convert an old dict to a new Entry and add it to a new Library"""
        lib = self.getNewLibrary()
        if isinstance(dic, dict):
            lib.add(self.olddict2Entry(dic))
        elif isinstance(dic, list):
            for d in dic:
                lib.add(self.olddict2Entry(d))
        return lib

    def entry2Olddict(self, entry):
        """Convert a new Entry to an old dict"""
        dic = {i.key: i.value for i in entry.fields}
        dic["ENTRYTYPE"] = entry.entry_type
        dic["ID"] = entry.key
        return dic

    def library2Olddict(self, lib):
        """Convert a new Library to an old dict"""
        dictlist = []
        for entry in lib.entries:
            dic = {i.key.lower(): i.value for i in entry.fields}
            dic["ENTRYTYPE"] = entry.entry_type
            dic["ID"] = entry.key
            dictlist.append(dic)
        return dictlist

    def _reorder_entry_fields(self, lib):
        """Call reorderEntry on each entry in the library"""
        olib = self.getNewLibrary()
        for e in lib.entries:
            olib.add(self.reorderEntry(e))
        return olib

    def write(self, lib):
        """simple function wrapper"""
        olib = self._reorder_entry_fields(lib)
        return bibtexparser.write_string(olib)

    def writeOld(self, db):
        return self.write(self.olddict2Library(db))

    def rewrite(self, bibtex):
        """Rewrite an existing bibtex to format it according to the current version"""
        return self.write(self.getNewLibrary(bibtex))


pbWriter = PBBibTexWriter()
