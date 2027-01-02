"""Company overhead lives in workspace metadata, outside client/project expenses."""
from datetime import date
from io import BytesIO
import re
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED

CATEGORIES = set("ads website tools clothing vehicle fuel insurance licenses telecom subscriptions rent banking accounting wages training other".split())
METHODS = {"", "cash", "credit", "debit", "bank", "check", "other"}


def validate_overhead(data):
    custom = data.get("businessCategories", [])
    records = data.get("businessExpenses", [])
    if not isinstance(custom, list) or not isinstance(records, list):
        raise ValueError("Invalid overhead")
    names = set()
    for name in custom:
        if not isinstance(name, str) or not 1 <= len(name) <= 64 or name.strip()!=name or name.casefold() in names:
            raise ValueError("Invalid category")
        names.add(name.casefold())
    allowed = CATEGORIES | {"custom:"+name for name in custom}
    ids = {str(e.get("id")) for c in data["clients"] for e in c.get("expenses") or [] if isinstance(e,dict)}
    for row in records:
        if not isinstance(row,dict) or set(row) != {"id","date","category","description","vendor","method","repeat","amountCents"}:
            raise ValueError("Invalid expense")
        if any(not isinstance(v,str) or len(v)>300 for k,v in row.items() if k!="amountCents"):
            raise ValueError("Invalid field")
        if not re.fullmatch(r"biz-[0-9a-f-]{36}",row["id"]) or row["id"] in ids:
            raise ValueError("Invalid expense ID")
        ids.add(row["id"])
        if date.fromisoformat(row["date"]).isoformat()!=row["date"] or row["category"] not in allowed:
            raise ValueError("Invalid date or category")
        if row["method"] not in METHODS or row["repeat"] not in ("","weekly","monthly","yearly"):
            raise ValueError("Invalid payment")
        if type(row["amountCents"]) is not int or not 0 < row["amountCents"] <= 999999999999:
            raise ValueError("Invalid amount")


def expense_sheet(rows):
    """One Excel sheet with literal text cells and an exact numeric USD column."""
    ns = "http://schemas.openxmlformats.org/"
    rel = ns+"officeDocument/2006/relationships"
    sheet = ns+"spreadsheetml/2006/main"
    def relationship(kind, target):
        return f'<Relationships xmlns="{ns}package/2006/relationships"><Relationship Id="rId1" Type="{rel}/{kind}" Target="{target}"/></Relationships>'
    def cell(value):
        if type(value) is int:
            return f'<c t="n"><v>{value//100}.{value%100:02}</v></c>'
        text = escape(re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", value))
        return f'<c t="inlineStr"><is><t>{text}</t></is></c>'
    body = ''.join('<row>'+''.join(map(cell,row))+'</row>' for row in rows)
    output = BytesIO()
    with ZipFile(output,"w",ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'<Types xmlns="{ns}package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/worksheets/expenses.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr("_rels/.rels",relationship("officeDocument","xl/workbook.xml"))
        z.writestr("xl/_rels/workbook.xml.rels",relationship("worksheet","worksheets/expenses.xml"))
        z.writestr("xl/workbook.xml",f'<workbook xmlns="{sheet}" xmlns:r="{rel}"><sheets><sheet name="Expenses" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/worksheets/expenses.xml",f'<worksheet xmlns="{sheet}"><cols><col min="1" max="9" width="24" customWidth="1"/></cols><sheetData>{body}</sheetData></worksheet>')
    return output.getvalue()
