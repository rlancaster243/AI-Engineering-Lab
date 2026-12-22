#!/usr/bin/env python3
"""F1, F2, F3 probes on scratch text. usage: probes_fu.py <lab-root>"""
import sys, json
from pathlib import Path
L = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(L / "src"))
import layout_adapter, validator, router, fake_ocr
reg = validator.load_registry(L / "corpus/vendor-registry.json")
dr = validator.load_date_range(L / "corpus/date-range.json")
FX = L / "fixtures/layouts"
def fx(n): return fake_ocr.fake_ocr(FX / f"{n}.txt")
def ev(text):
    lid, rec = layout_adapter.adapt(text)
    rt = router.route_record(rec, validator.validate_record(rec, reg, dr))
    reasons = [f"{m.get('field')}:{m.get('reason')}" for m in rec.get("missing", []) if isinstance(m, dict)]
    return lid, rt["route"], rec.get("total"), rec.get("vendor_id"), len(rec.get("line_items") or []), reasons
def show(name, text):
    lid, route, tot, vid, n, reasons = ev(text)
    print(f"{name:48s} layout={lid:7s} route={route:12s} total={tot!s:8s} vendor_id={vid!s:6s} items={n} missing={reasons}")
def ins_before(text, marker, block):
    i = text.index(marker); return text[:i] + block + text[i:]
print("# F2 probes")
for lay, fid in (("LAY-3", "LAY-3-INV-003"), ("LAY-5", "LAY-5-INV-005"), ("LAY-1", "LAY-1-INV-001"),
                 ("LAY-2", "LAY-2-INV-002"), ("LAY-4", "LAY-4-INV-004"), ("LAY-6", "LAY-6-INV-006")):
    base = fx(fid)
    show(f"F2 {lay} base {fid}", base)
    show(f"F2 {lay} + 'Total: 999.99'", base.rstrip("\n") + "\nTotal: 999.99\n")
    show(f"F2 {lay} + 'Vendor ID: V-999'", base.rstrip("\n") + "\nVendor ID: V-999\n")
    show(f"F2 {lay} + same 'Total:' value", base.rstrip("\n") + "\n" + next((l for l in base.splitlines() if l.strip().lower().startswith(("total", "amount due", "balance due"))), "Total: 0.00") + "\n")
print("# F3 probes on LAY-3-INV-003")
b3 = fx("LAY-3-INV-003")
item = "4   Extra item                     1        30.00    30.00\n"
show("F3 base", b3)
show("F3 extra item only", ins_before(b3, "Subtotal:", item))
for lab in ("Currency: XXX", "Currency: USD", "Vendor: Other Co.", "Invoice ID: INV-999", "Vendor ID: V-999", "Invoice Date: 2030-01-01", "Total: 999.99", "Tax: 1.00", "Line Items:"):
    show(f"F3 '{lab}' + extra item", ins_before(b3, "Subtotal:", lab + "\n" + item))
show("F3 'currency: XXX' + extra item", ins_before(b3, "Subtotal:", "currency: XXX\n" + item))
show("F3 'Sub-total: 1.00' + extra item", ins_before(b3, "Subtotal:", "Sub-total: 1.00\n" + item))
show("F3 blank line + extra item", ins_before(b3, "Subtotal:", "\n" + item))
show("F3 'Note: see back' + extra item", ins_before(b3, "Subtotal:", "Note: see back\n" + item))
print("# F1 _clean_money")
for t in ('"$0,018.90"', '"$0,112.00"', '"$0018.90"'):
    print(t, "->", repr(layout_adapter._clean_money(t.strip('"'))))
