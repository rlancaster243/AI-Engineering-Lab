#!/usr/bin/env python3
"""Edge probes on scratch text. usage: edges_fu.py <lab-root>"""
import sys
from pathlib import Path
L = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(L / "src"))
import layout_adapter, validator, router, fake_ocr
reg = validator.load_registry(L / "corpus/vendor-registry.json")
dr = validator.load_date_range(L / "corpus/date-range.json")
FX = L / "fixtures/layouts"
def fx(n): return fake_ocr.fake_ocr(FX / f"{n}.txt")
def show(name, text):
    lid, rec = layout_adapter.adapt(text)
    rt = router.route_record(rec, validator.validate_record(rec, reg, dr))["route"]
    reasons = [f"{m.get('field')}:{m.get('reason')}" for m in rec.get("missing", []) if isinstance(m, dict)]
    print(f"{name:58s} layout={lid:7s} route={rt:12s} items={len(rec.get('line_items') or [])} missing={reasons}")
def ins_before(text, marker, block):
    i = text.index(marker); return text[:i] + block + text[i:]
item = "4   Extra item                     1        30.00    30.00\n"
for fid, lay in (("LAY-3-INV-003", "LAY-3"), ("LAY-5-INV-005", "LAY-5")):
    b = fx(fid)
    show(f"{lay} indented '  Total: 999.99' appended", b.rstrip("\n") + "\n  Total: 999.99\n")
    show(f"{lay} mid-text duplicate 'Currency: XXX' after header", ins_before(b, "Line Items:" if lay == "LAY-5" else "#   ", "Currency: XXX\n"))
    show(f"{lay} duplicate 'Vendor:' before Vendor ID line", ins_before(b, "Vendor ID:", "Vendor: Other Co.\n"))
    show(f"{lay} CRLF + 'Total: 999.99'", (b.rstrip("\n") + "\nTotal: 999.99\n").replace("\n", "\r\n"))
    show(f"{lay} synonym 'Amount Due: 999.99' appended", b.rstrip("\n") + "\nAmount Due: 999.99\n")
    show(f"{lay} lowercase 'total: 999.99' appended", b.rstrip("\n") + "\ntotal: 999.99\n")
b3 = fx("LAY-3-INV-003")
show("F3 'Currency: XXX' in table, no item after", ins_before(b3, "Subtotal:", "Currency: XXX\n"))
show("F3 'Currency: XXX' inserted after last item, item? no", ins_before(b3, "Subtotal:", "Currency: XXX\n"))
show("F3 extra item then 'Currency: XXX' before Subtotal", ins_before(b3, "Subtotal:", item + "Currency: XXX\n"))
show("F3 'Currency: XXX' + extra item after Subtotal/Tax", b3.rstrip("\n") + "\nCurrency: XXX\n" + item)
show("F3 'Currency: XXX' + extra item, CRLF", ins_before(b3, "Subtotal:", "Currency: XXX\n" + item).replace("\n", "\r\n"))
show("F3 'Currency: XXX' + two extra items", ins_before(b3, "Subtotal:", "Currency: XXX\n" + item + "5   Extra item 2                   1        10.00    10.00\n"))
show("F3 'Currency: XXX' + indented extra item", ins_before(b3, "Subtotal:", "Currency: XXX\n  " + item))
nosub = b3.replace("Subtotal: 137.30\n", "")
show("F3 no Subtotal line, base", nosub)
show("F3 no Subtotal line, 'Currency: XXX' + extra item before Tax", ins_before(nosub, "Tax:", "Currency: XXX\n" + item))
show("F3 'Currency: XXX' only at end after Total", b3.rstrip("\n") + "\nCurrency: XXX\n")
