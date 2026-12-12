"""Read the public statutory table, even if the .xml URL delivers a mapped workbook."""
from datetime import date, timedelta
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile, is_zipfile

LISTED = 'DateOfListing-DateDinscription'


def part(book, name):
    # Parse only the mapped table and its worksheet data in memory. Never extract,
    # evaluate formulas, follow external links, or open embedded objects.
    if book.getinfo(name).file_size > 32_000_000:
        raise ValueError('Unexpectedly large worksheet part')
    return ET.fromstring(book.read(name))


def mapped_records(path, required):
    if not is_zipfile(path):
        yield from ET.parse(path).getroot().findall('record')
        return
    with ZipFile(path) as book:
        table=part(book,'xl/tables/table1.xml')
        area=re.fullmatch(r'A1:K([0-9]+)',table.get('ref',''))
        if not area or table.get('tableType')!='xml':
            raise ValueError('Unrecognized sheet layout')
        keys=[]
        for col in table.findall('{*}tableColumns/{*}tableColumn'):
            prop=col.find('{*}xmlColumnPr')
            xpath=prop.get('xpath','') if prop is not None else ''
            if not xpath.startswith('/data-set/record/'):
                raise ValueError('Unmapped column')
            keys.append(xpath.removeprefix('/data-set/record/'))
        if len(keys)!=11 or set(keys)!=set(required):
            raise ValueError('Unexpected public fields')
        strings=[''.join(n.text or '' for n in si.findall('.//{*}t'))
                 for si in part(book,'xl/sharedStrings.xml').findall('{*}si')]
        props=part(book,'xl/workbook.xml').find('{*}workbookPr')
        epoch = date(1904,1,1) if props is not None and props.get('date1904') in ('1','true') else date(1899,12,30)
        sheet=part(book,'xl/worksheets/sheet1.xml')
        last=int(area[1])
        expected=2
        for row in sheet.findall('{*}sheetData/{*}row'):
            index=int(row.get('r'))
            if index==1 or index>last:
                continue
            if index!=expected:
                raise ValueError('Missing mapped row')
            expected+=1
            out=ET.Element('record')
            for cell in row.findall('{*}c'):
                ref=cell.get('r','')
                if not re.fullmatch('[A-K]'+str(index),ref):
                    continue
                key=keys[ord(ref[0])-65]
                if cell.find('{*}f') is not None or out.find(key) is not None:
                    raise ValueError('Unexpected formula or duplicate cell')
                value=cell.findtext('{*}v')
                if not value:
                    continue
                kind=cell.get('t','n')
                if kind=='s' and value.isdigit():
                    # Excel escapes line breaks as _x000D_. Decode once so a
                    # literal escaped underscore cannot invent a second escape.
                    value=re.sub(r'_x(000[DdAa9]|005[Ff])_',lambda m:chr(int(m[1],16)),strings[int(value)])
                elif kind=='n':
                    if key==LISTED:
                        value=(epoch+timedelta(days=int(value))).isoformat()
                else:
                    raise ValueError('Unrecognized mapped cell type')
                if key==LISTED:
                    value=date.fromisoformat(value).isoformat()
                if value:
                    ET.SubElement(out,key).text=value
            if out.find(LISTED) is None:
                raise ValueError('Missing listing date')
            yield out
        if expected!=last+1:
            raise ValueError('Incomplete mapped table')
