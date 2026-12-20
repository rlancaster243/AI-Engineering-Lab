"""Turn log recorder. One record per turn, adapter call, or calendar change."""


class Recorder:
    def __init__(self):
        self.seq = 0
        self.records = []

    def _add(self, kind, **fields):
        self.seq += 1
        rec = {"seq": self.seq, "kind": kind}
        rec.update(fields)
        self.records.append(rec)
        return rec

    def turn(self, role, **fields):
        return self._add("turn", role=role, **fields)

    def adapter_call(self, adapter, operation, inputs, result=None, error=None):
        rec = {"adapter": adapter, "operation": operation, "input": inputs}
        if error is not None:
            rec["error"] = error
        else:
            rec["result"] = result
        return self._add("adapter_call", **rec)

    def calendar_change(self, operation, change, before, after, identity_state):
        return self._add("calendar_change", operation=operation, change=change,
                         before=before, after=after, identity_state=identity_state)
