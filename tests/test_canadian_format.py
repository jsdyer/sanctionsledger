from datetime import date
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from canadian_format import mapped_records,LISTED

class CanadianFormats(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file=Path(folder.name)/'sanctions.xml'
        self.keys=['Country-Pays','EntityOrShip-EntiteOuNavire'] + ['optional'+str(i) for i in range(7)] + ['Item-NumeroDarticle',LISTED]

    def workbook(self,area='A1:K2',formula=''):
        cells=''.join('<tableColumn><xmlColumnPr xpath="/data-set/record/'+key+'"/></tableColumn>' for key in self.keys)
        day=(date(2026,12,8)-date(1899,12,30)).days
        with ZipFile(self.file,'w') as z:
            z.writestr('xl/tables/table1.xml',f'<table tableType="xml" ref="{area}"><tableColumns>{cells}</tableColumns></table>')
            z.writestr('xl/sharedStrings.xml','<sst><si><t>Regime</t></si><si><t>Company_x000D_Name</t></si></sst>')
            z.writestr('xl/workbook.xml','<workbook><workbookPr/></workbook>')
            z.writestr('xl/worksheets/sheet1.xml',f'''<worksheet><sheetData>
              <row r="1"><c r="A1"/></row>
              <row r="2">
                <c r="A2" t="s"><v>0</v></c>
                <c r="B2" t="s"><v>1</v></c>
                <c r="J2">{formula}<v>15</v></c>
                <c r="K2"><v>{day}</v></c>
                <c r="L2"><v>unmapped</v></c>
              </row>
              <row r="5"><c r="A5"><v>ignored</v></c></row>
            </sheetData></worksheet>''')

    def test_workbook_reads_only_mapped_columns_preserving_dates(self):
        self.workbook()
        rows=list(mapped_records(self.file,self.keys))
        self.assertEqual(len(rows),1)
        self.assertEqual({c.tag:c.text for c in rows[0]},{
            'Country-Pays':'Regime','EntityOrShip-EntiteOuNavire':'Company\rName',
            'Item-NumeroDarticle':'15',LISTED:'2026-12-08'})

    def test_workbook_rejects_missing_rows_unmapped_schema_and_formulas(self):
        for kwargs in [dict(area='A1:K3'),dict(area='A1:L2'),dict(formula='<f>1+1</f>')]:
            self.workbook(**kwargs)
            with self.assertRaises(ValueError):list(mapped_records(self.file,self.keys))

    def test_existing_xml_download_still_supported(self):
        self.file.write_text('<data-set><record><Country-Pays>Example</Country-Pays></record></data-set>')
        self.assertEqual(next(mapped_records(self.file,self.keys)).findtext('Country-Pays'),'Example')
