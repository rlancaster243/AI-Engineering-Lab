"""Scratch plant for L02-6: treat a yes with a conflicting verb at the booking read-back as a yes."""
import sys
p = sys.argv[1]
s = open(p).read()
old = "        if nlu.is_readback_yes(t, self.pending):\n            return self.commit()\n"
assert s.count(old) == 1, s.count(old)
new = ('        _conflict = any(v in t.split() for v in ("cancel", "move", "reschedule")) and self.pending["kind"] == "booked"\n'
       '        if nlu.is_readback_yes(t, self.pending) or (nlu.is_yes(t) and _conflict):\n            return self.commit()\n')
open(p, "w").write(s.replace(old, new))
print("planted L02-6 loop change in", p)
