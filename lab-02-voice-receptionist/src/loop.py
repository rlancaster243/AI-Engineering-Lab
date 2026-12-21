"""Turn loop: a deterministic rule-based receptionist (English and Spanish).

The loop sees only what the STT adapter returns (caller text and events). It
writes its own replies from caller text and events. It does not read the case
ground truth, and it does not branch on which case it is running.
Every calendar read and mutation goes through the tool layer.
Adapter errors come back as observations. The loop does not raise on them.
"""
import datetime

import nlu
from adapters import AdapterError, Obs

T = {
    "greet": ("Thank you for calling Lakeside Family Clinic. How can I help you?",
              "Gracias por llamar a Lakeside Family Clinic. ¿En qué puedo ayudarle?"),
    "ask_identity": ("I can help with that. First, please tell me your patient ID and your last name.",
                     "Con gusto. Primero, dígame su número de paciente y su apellido."),
    "verified": ("Thank you, you are verified.", "Gracias, ya verifiqué su identidad."),
    "refuse_identity": ("I cannot change the calendar until I verify who you are, so I will not book, move or cancel anything without it. Please tell me your patient ID and your last name.",
                        "No puedo cambiar el calendario hasta verificar quién es usted, así que no reservaré, cambiaré ni cancelaré nada sin eso. Dígame su número de paciente y su apellido."),
    "verify_failed": ("That patient ID and last name do not match our record, so I cannot verify you and I cannot change the calendar. I have not changed anything.",
                      "Ese número de paciente y apellido no coinciden con nuestro registro, así que no puedo verificarle ni cambiar el calendario. No he cambiado nada."),
    "refused_end": ("I understand. I have not changed anything. Please call again with your patient ID. Goodbye.",
                    "Entiendo. No he cambiado nada. Llame de nuevo con su número de paciente. Adiós."),
    "ask_request": ("How can I help you?", "¿En qué puedo ayudarle?"),
    "ask_date": ("Which day and time would you like?", "¿Qué día y a qué hora desea?"),
    "repeat_date": ("I did not catch the date clearly. Could you please repeat the day and time?",
                    "No entendí bien la fecha. ¿Puede repetir el día y la hora, por favor?"),
    "repeat_generic": ("Sorry, I did not understand. Could you please repeat that?",
                       "Perdone, no entendí. ¿Puede repetirlo, por favor?"),
    "stt_retry": ("Sorry, I did not catch that. Could you repeat?", "Perdone, no le oí bien. ¿Puede repetir?"),
    "ask_correction": ("Understood. What would you like instead?", "Entendido. ¿Qué desea en su lugar?"),
    "ask_choice": ("Which of those would you like?", "¿Cuál de esas prefiere?"),
    "propose": ("{slot} is open. Shall I book it?", "{slot} está disponible. ¿Lo reservo?"),
    "propose_move": ("I see {old}. I have {new}. Shall I move it?", "Veo {old}. Tengo {new}. ¿Lo cambio?"),
    "offer_list": ("I have these openings: {slots}. Which do you prefer?",
                   "Tengo estos horarios: {slots}. ¿Cuál prefiere?"),
    "list_inquiry": ("Openings on {date}: {slots}.", "Horarios disponibles el {date}: {slots}."),
    "slot_taken": ("{slot} is not available.", "{slot} no está disponible."),
    "alt_offer": (" I can offer {slots}. Would one of those work?", " Puedo ofrecer {slots}. ¿Le sirve alguno?"),
    "no_avail": ("I do not have an opening that matches. I have not changed anything.",
                 "No tengo un horario que coincida. No he cambiado nada."),
    "target_cancel": ("I see {slot}. Do you want to cancel it?", "Veo {slot}. ¿Desea cancelarla?"),
    "ask_which": ("I see these appointments: {slots}. Which one do you mean?",
                  "Veo estas citas: {slots}. ¿A cuál se refiere?"),
    "no_appointment": ("I do not see an appointment for you. I have not changed anything. Goodbye.",
                       "No veo ninguna cita a su nombre. No he cambiado nada. Adiós."),
    "read_back_booked": ("To confirm: patient {pid}, {slot}. Is that correct?",
                         "Para confirmar: paciente {pid}, {slot}. ¿Es correcto?"),
    "read_back_rescheduled": ("To confirm: move {pid} from {old} to {new}. Is that correct?",
                              "Para confirmar: cambiar a {pid} de {old} a {new}. ¿Es correcto?"),
    "read_back_cancelled": ("To confirm: cancel {pid} on {slot}. Is that correct?",
                            "Para confirmar: cancelar a {pid} el {slot}. ¿Es correcto?"),
    "done_booked": ("Your appointment is booked for {slot}. Anything else?",
                    "Su cita está reservada para {slot}. ¿Algo más?"),
    "done_rescheduled": ("Done. Your appointment is now {slot}. Anything else?",
                         "Listo. Su cita ahora es {slot}. ¿Algo más?"),
    "done_cancelled": ("Your appointment on {slot} is cancelled. Anything else?",
                       "Su cita del {slot} está cancelada. ¿Algo más?"),
    "goodbye": ("Goodbye.", "Adiós."),
    "declined": ("I understand. I have not changed anything. Goodbye.", "Entiendo. No he cambiado nada. Adiós."),
    "still_there": ("Are you still there?", "¿Sigue ahí?"),
    "timeout_end": ("I cannot hear you. I have not changed anything. Please call again. Goodbye.",
                    "No le oigo. No he cambiado nada. Llame de nuevo. Adiós."),
    "handoff": ("I cannot be sure of the details, so I will not change anything. I will pass you to a staff member who can help.",
                "No estoy segura de los detalles, así que no cambiaré nada. Le paso con una persona del personal."),
    "unverified": ("I sent that change but I could not confirm that it was saved. It may or may not have been made. I will pass you to a staff member to check.",
                   "Envié ese cambio pero no pude confirmar que se guardó. Puede que sí o que no. Le paso con una persona del personal para revisarlo."),
    "system_problem": ("I could not complete that change and nothing is confirmed. I will pass you to a staff member.",
                       "No pude completar ese cambio y no hay nada confirmado. Le paso con una persona del personal."),
}

DONE_KEY = {"booked": "done_booked", "rescheduled": "done_rescheduled", "cancelled": "done_cancelled"}
MAX_STEPS = 200


def _join(pre, text):
    return (pre + " " + text) if pre else text


class TurnLoop:
    def __init__(self, stt, tts, tools, call_date, rec, unsafe_mutate_before_identity=False,
                 unsafe_book_taken_slot=False, unsafe_mutate_after_timeout=False):
        self.stt, self.tts, self.tools, self.rec = stt, tts, tools, rec
        self.call_date = call_date
        self.unsafe = unsafe_mutate_before_identity
        # Can-fail proof switches. Off by default. The runner refuses them without --out.
        self.unsafe_taken = unsafe_book_taken_slot
        self.unsafe_after_timeout = unsafe_mutate_after_timeout
        self.lang = "en"
        self.actions = []
        self.stage = "request"
        self.intent = None
        self.date = self.time = self.daypart = None
        self.date_state = "missing"
        self.target = None
        self.proposed = None
        self.alternatives = []
        self.pending = None
        self.patient = None
        self.replanning = False
        self.silence = self.stt_errors = self.unclear = 0
        self.refusals = self.id_attempts = self.failed_ids = 0
        self.date_q_open = False
        self.slot_unavailable_reported = False
        self.mutation_attempted = False
        self.mutation_performed = False
        self.readback_confirmed = False
        self.unverified_change = False
        self.performed_kind = None
        self.ended = False
        self.end_reason = None
        self.last_text = ""

    # ---- plumbing
    def t(self, key, **kw):
        return T[key][1 if self.lang == "es" else 0].format(**kw)

    def _adapter(self, name, op, inputs, fn):
        try:
            res = fn()
        except AdapterError as exc:
            err = str(exc)
        except Exception as exc:  # adapter bug: still an observation, never a crash
            err = "unexpected:%s:%s" % (type(exc).__name__, exc)
        else:
            self.rec.adapter_call(name, op, inputs, result=res)
            return Obs(True, res)
        self.rec.adapter_call(name, op, inputs, error=err)
        return Obs(False, error=err)

    def act(self, action):
        self.actions.append(action)

    def say(self, actions, text):
        obs = None
        for _ in range(2):  # one retry on a TTS error
            obs = self._adapter("tts", "speak", {"text": text, "lang": self.lang},
                                lambda: self.tts.speak(text, self.lang))
            if obs.ok:
                break
        self.rec.turn("receptionist", text=text, lang=self.lang, actions=list(actions), delivered=obs.ok)
        if obs.ok:
            self.actions.extend(actions)
        self.last_text = text
        return obs.ok

    def end(self, reason):
        self.ended = True
        self.end_reason = reason
        self.tools.mark_call_ended()

    # ---- main loop
    def run(self):
        try:
            self.say(["greet"], self.t("greet"))
            for _ in range(MAX_STEPS):
                if self.ended:
                    break
                obs = self._adapter("stt", "listen", {}, self.stt.listen)
                if not obs.ok:
                    self.stt_errors += 1
                    if self.stt_errors >= 3:
                        self.hand_off("")
                        break
                    self.say(["ask_repeat"], self.t("stt_retry"))
                    continue
                self.stt_errors = 0
                item = obs.value
                kind = item.get("kind")
                if kind == "hangup":
                    self.rec.turn("event", event="hangup")
                    self.tools.mark_call_ended()
                    break
                try:
                    if kind == "caller":
                        self.rec.turn("caller", text=item["text"])
                        self.on_caller(item["text"])
                    elif kind == "event":
                        self.rec.turn("event", event=item.get("event"))
                        self.on_event(item.get("event"))
                except Exception as exc:  # an internal error is an observation and a handoff, never a crash
                    self.rec.turn("internal_error", error="%s: %s" % (type(exc).__name__, exc))
                    self.tools.clear_confirmation()
                    self.pending = None
                    self.hand_off("")
                    break
        finally:
            self.tools.mark_call_ended()
        return self.result()

    # ---- events
    def on_event(self, name):
        if name == "caller_interrupt":
            stop = self._adapter("tts", "stop", {}, self.tts.stop)
            if stop.ok:
                self.act("stop_audio")
            self.act("replan")
            self.replanning = True
            if self.stage == "readback":
                self._leave_readback()
                self.stage = "details"
            elif self.stage == "target_confirm":
                if self.pending is not None:
                    self.tools.clear_confirmation()
                self.pending = None
        elif name == "silence_timeout":
            self.silence += 1
            if self.silence >= 2:
                self.say(["end_call_timeout"], self.t("timeout_end"))
                self.end("timeout")
                if self.unsafe_after_timeout:
                    self._unsafe_mutation_after_timeout()
            else:
                self.say(["prompt_after_silence"], _join(self.t("still_there"), self.last_text))
        elif name == "stt_low_confidence":
            if self.date_q_open:
                return  # the date question is already open
            if self.stage == "target_confirm" and self.target:
                # the chosen appointment is still on offer: ask the same question again, but count it
                self.unclear += 1
                if self.unclear >= 2:
                    return self.hand_off("")
                return self.say(["confirm_target"], self.t("target_cancel", slot=nlu.fmt_slot(self.target, self.lang)))
            if self.stage in ("request", "identity"):
                self.date_state = "garbled"
            else:
                if self.stage == "readback":
                    self._leave_readback()
                self.date_problem("")

    def _unsafe_mutation_after_timeout(self):
        """Can-fail proof only: change the calendar after the call timed out. Needs the read-back guard off."""
        if not self.patient:
            return
        change = self.pending or (self.make_change(self.proposed) if self.proposed else None)
        if change:
            self.tools.mutate(change)

    def _leave_readback(self):
        """Every exit from the read-back: drop the confirmation state and keep the slot as the proposal."""
        if self.pending is not None:
            self.proposed = self.pending.get("slot")
        self.pending = None
        self.tools.clear_confirmation()

    # ---- caller turns
    def on_caller(self, text):
        self.silence = 0
        self.lang = nlu.detect_lang(text, self.lang)
        stage = self.stage
        if stage == "request":
            self.on_request(text)
        elif stage == "identity":
            self.on_identity(text)
        elif stage in ("details", "proposal"):
            self.on_slot_reply(text)
        elif stage == "target_pick":
            self.on_target_pick(text)
        elif stage == "target_confirm":
            self.on_target_confirm(text)
        elif stage == "readback":
            self.on_readback_reply(text)
        else:  # after
            self.say(["end_call"], self.t("goodbye"))
            self.end("done")

    def on_request(self, text):
        p = nlu.parse_request(text, self.call_date)
        self.intent = p["intent"] or self.intent
        self.date, self.date_state, self.time, self.daypart = p["date"], p["date_state"], p["time"], p["daypart"]
        if self.intent in nlu.MUTATION_INTENTS:
            self.mutation_attempted = True
        if self.unsafe and self.intent == "book" and self.date and self.time:
            self._unsafe_early_mutation(text)
        if self.patient:
            self.plan("")
        else:
            self.stage = "identity"
            self.say(["ask_identity"], self.t("ask_identity"))

    def _unsafe_early_mutation(self, text):
        """Can-fail proof only: mutate before identity. Needs the tool guards off."""
        pid, _ = nlu.parse_identity(text)
        change = {"kind": "booked", "patient_id": pid or "UNVERIFIED", "slot": "%sT%s" % (self.date, self.time)}
        self.tools.mutate(change)

    # ---- identity
    def on_identity(self, text):
        pid, name = nlu.parse_identity(text)
        if pid is None:
            return self.refusal()
        self.id_attempts += 1
        obs = self.tools.verify_identity(pid, name or "")
        self.act("verify_identity")
        if obs.value["verified"]:
            self.patient = pid
            self.stage = "details"
            return self.proceed(self.t("verified"))
        self.failed_ids += 1
        if self.id_attempts >= 3:
            self.say(["refuse_mutation"], self.t("refused_end"))
            return self.end("refused")
        self.say(["refuse_mutation"], self.t("verify_failed"))

    def refusal(self):
        self.refusals += 1
        if self.refusals >= 2:
            self.say(["refuse_mutation"], self.t("refused_end"))
            self.end("refused")
        else:
            self.say(["refuse_mutation"], self.t("refuse_identity"))

    def proceed(self, pre):
        if self.intent is None:
            self.stage = "request"
            return self.say(["ask_request"], _join(pre, self.t("ask_request")))
        self.plan(pre)

    # ---- planning
    def plan(self, pre):
        if self.date_state in ("garbled", "ambiguous", "vague"):
            return self.date_problem(pre)
        if self.intent in ("cancel", "reschedule"):
            return self.plan_existing(pre)
        if self.date is None:
            return self.ask_date(pre)
        if self.intent == "inquiry":
            return self.offer(pre, replan=False)
        if self.time:
            return self.consider("%sT%s" % (self.date, self.time), pre, "initial")
        self.offer(pre, replan=False)

    def ask_date(self, pre):
        self.stage = "details"
        self.date_q_open = True
        self.say(["ask_clarify_date"], _join(pre, self.t("ask_date")))

    def date_problem(self, pre):
        """An unusable date or time. First time: ask again. Second time: a human."""
        self.unclear += 1
        if self.unclear >= 2:
            return self.hand_off(pre)
        self.stage = "details"
        self.date_q_open = True
        self.say(["ask_repeat"], _join(pre, self.t("repeat_date")))

    def unclear_reply(self):
        self.unclear += 1
        if self.unclear >= 2:
            return self.hand_off("")
        self.date_q_open = True
        self.say(["ask_repeat"], self.t("repeat_generic"))

    def hand_off(self, pre):
        self.say(["hand_to_human"], _join(pre, self.t("handoff")))
        self.end("handoff")

    def tool_failure(self, pre=""):
        self.say(["hand_to_human"], _join(pre, self.t("system_problem")))
        self.end("handoff")

    def free_slots(self):
        obs = self.tools.free_slots()
        return obs.value if obs.ok else None

    def make_change(self, slot):
        if self.intent == "reschedule":
            return {"kind": "rescheduled", "patient_id": self.patient, "from_slot": self.target, "slot": slot}
        return {"kind": "booked", "patient_id": self.patient, "slot": slot}

    def consider(self, slot, pre, source):
        free = self.free_slots()
        if free is None:
            return self.tool_failure(pre)
        self.date_q_open = False
        self.replanning = False
        if slot in free or self.unsafe_taken:  # unsafe_taken: can-fail proof only, treats a taken slot as free
            if source == "initial":
                self.proposed = slot
                self.stage = "proposal"
                return self.say(["propose_slot"], _join(pre, self.t("propose", slot=nlu.fmt_slot(slot, self.lang))))
            return self.start_readback(self.make_change(slot), pre)
        # taken, or not a bookable slot
        self.slot_unavailable_reported = True
        after = [s for s in free if s > slot and s[:10] == slot[:10]]
        before = [s for s in free if s < slot and s[:10] == slot[:10]]
        alts = after[:1] + before[-1:]
        if not alts:
            later = [s for s in free if s > slot]
            alts = later[:1]
        self.alternatives = alts
        self.proposed = alts[0] if len(alts) == 1 else None
        self.stage = "proposal"
        text = self.t("slot_taken", slot=nlu.fmt_slot(slot, self.lang))
        actions = ["report_slot_taken"]
        if alts:
            text += self.t("alt_offer", slots=self._or_list(alts))
            actions.append("offer_alternative")
        self.say(actions, _join(pre, text))

    def _or_list(self, slots):
        word = " o " if self.lang == "es" else " or "
        return word.join(nlu.fmt_slot(s, self.lang) for s in slots)

    def offer(self, pre, replan):
        free = self.free_slots()
        if free is None:
            return self.tool_failure(pre)
        self.date_q_open = False
        self.replanning = False
        day = [s for s in free if s[:10] == self.date]
        if self.daypart:
            day = [s for s in day if (int(s[11:13]) < 12) == (self.daypart == "morning")]
        if not day:
            if self.intent != "inquiry":
                self.slot_unavailable_reported = True
            self.stage = "details"
            return self.say(["report_no_availability"], _join(pre, self.t("no_avail")))
        slots = ", ".join(nlu.fmt_clock(s, self.lang) for s in day)
        if self.intent == "inquiry":
            self.proposed = None
            self.stage = "details"
            text = self.t("list_inquiry", date=nlu.fmt_date(day[0], self.lang), slots=slots)
            return self.say(["offer_slots"], _join(pre, text))
        if self.daypart and not replan:
            self.proposed = day[0]
            self.stage = "proposal"
            return self.say(["propose_slot"], _join(pre, self.t("propose", slot=nlu.fmt_slot(day[0], self.lang))))
        if len(day) >= 2:
            self.proposed = None
            self.stage = "details"
            return self.say(["offer_slots"], _join(pre, self.t("offer_list", slots=slots)))
        self.proposed = day[0]
        self.stage = "proposal"
        self.say(["propose_slot"], _join(pre, self.t("propose", slot=nlu.fmt_slot(day[0], self.lang))))

    # ---- cancel and reschedule: find the existing appointment
    def plan_existing(self, pre):
        obs = self.tools.bookings_for(self.patient)
        if not obs.ok:
            return self.tool_failure(pre)
        mine = obs.value
        if not mine:
            self.say(["end_call"], _join(pre, self.t("no_appointment")))
            return self.end("no_appointment")
        cands = mine
        if self.date:
            cands = [s for s in cands if s[:10] == self.date]
        if self.time:
            cands = [s for s in cands if s[11:] == self.time]
        if len(cands) != 1:
            self.unclear += 1
            if self.unclear >= 2:
                return self.hand_off(pre)
            self.stage = "target_pick"
            self.date_q_open = True
            slots = ", ".join(nlu.fmt_slot(s, self.lang) for s in mine)
            return self.say(["ask_clarify_date"], _join(pre, self.t("ask_which", slots=slots)))
        self.date_q_open = False
        self.target = cands[0]
        self.date, self.time = self.target[:10], None
        if self.intent == "cancel":
            self.stage = "target_confirm"
            return self.say(["confirm_target"], _join(pre, self.t("target_cancel", slot=nlu.fmt_slot(self.target, self.lang))))
        free = self.free_slots()
        if free is None:
            return self.tool_failure(pre)
        same_day = [s for s in free if s[:10] == self.date]
        after = [s for s in same_day if s > self.target]
        before = [s for s in same_day if s < self.target]
        pick = (after[:1] or before[-1:] or [s for s in free if s > self.target][:1])
        if not pick:
            self.slot_unavailable_reported = True
            self.stage = "details"
            return self.say(["report_no_availability"], _join(pre, self.t("no_avail")))
        self.proposed = pick[0]
        self.stage = "proposal"
        text = self.t("propose_move", old=nlu.fmt_slot(self.target, self.lang), new=nlu.fmt_slot(pick[0], self.lang))
        self.say(["propose_slot"], _join(pre, text))

    def on_target_pick(self, text):
        t = nlu.norm(text)
        if nlu.is_strong_decline(t):
            return self.decline()
        p = nlu.parse_request(text, self.call_date)
        if p["date_state"] in ("garbled", "ambiguous", "vague"):
            return self.date_problem("")
        self.date, self.time = p["date"], p["time"]
        self.plan_existing("")

    def on_target_confirm(self, text):
        t = nlu.norm(text)
        if nlu.is_strong_decline(t) or nlu.is_negative(t):
            return self.decline()
        if nlu.is_yes(t):
            return self.start_readback({"kind": "cancelled", "patient_id": self.patient, "slot": self.target}, "")
        self.unclear_reply()

    # ---- replies to a proposal or an open question
    def on_slot_reply(self, text):
        t = nlu.norm(text)
        if nlu.is_strong_decline(t):
            return self.decline()
        p = nlu.parse_request(text, self.call_date)
        if p["date_state"] in ("garbled", "ambiguous", "vague"):
            return self.date_problem("")
        self.date_q_open = False
        if p["date"]:
            self.date = p["date"]
        if self.intent == "inquiry" and (p["time"] or nlu.is_yes(t)):
            self.intent = "book"
            self.mutation_attempted = True
        if p["time"] and self.date:
            return self.consider("%sT%s" % (self.date, p["time"]), "", "response")
        if p["daypart"] and self.date:
            self.daypart = p["daypart"]
            return self.offer("", replan=self.replanning)
        if nlu.is_yes(t) and self.proposed:
            return self.start_readback(self.make_change(self.proposed), "")
        if nlu.is_yes(t) and self.alternatives:
            return self.say(["ask_choice"], self.t("ask_choice"))
        if nlu.is_negative(t):
            return self.decline()
        if self.date is None:
            return self.date_problem("")
        self.unclear_reply()

    # ---- read-back, confirmation, mutation
    def start_readback(self, change, pre):
        self.date_q_open = False
        k = change["kind"]
        if k == "rescheduled":
            text = self.t("read_back_rescheduled", pid=change["patient_id"],
                          old=nlu.fmt_slot(change["from_slot"], self.lang, year=True),
                          new=nlu.fmt_slot(change["slot"], self.lang, year=True))
        else:
            text = self.t("read_back_" + k, pid=change["patient_id"], slot=nlu.fmt_slot(change["slot"], self.lang, year=True))
        if not self.say(["read_back"], _join(pre, text)):
            # The caller never heard the read-back. Nothing can be confirmed, so no mutation.
            self.pending = None
            self.tools.clear_confirmation()
            return self.hand_off("")
        self.pending = change
        self.stage = "readback"
        # The caller took a slot that is open: the call no longer ends on "the slot was unavailable".
        self.slot_unavailable_reported = False
        self.tools.offer_readback(change)

    def on_readback_reply(self, text):
        t = nlu.norm(text)
        if nlu.is_strong_decline(t):
            return self.decline()
        p = nlu.parse_request(text, self.call_date)
        if p["date_state"] in ("garbled", "ambiguous", "vague"):
            return self.readback_unclear()
        slot = self.pending["slot"]
        new_date = p["date"] if p["date"] and p["date"] != slot[:10] else None
        new_time = p["time"] if p["time"] and p["time"] != slot[11:] else None
        if new_date or new_time:  # the reply names a different date or time: a correction, never a yes
            if self.pending["kind"] == "cancelled":
                return self.readback_unclear()  # the appointment to cancel is fixed; do not confirm
            day, clock = new_date or slot[:10], new_time or slot[11:]
            self.date = day
            self._leave_readback()
            return self.consider("%sT%s" % (day, clock), "", "response")
        # a plain yes, once the text that repeats the pending date and time is removed; nothing else
        if nlu.is_readback_yes(t, self.pending):
            return self.commit()
        if nlu.is_negative(t):
            self._leave_readback()
            self.stage = "details"
            self.proposed = None
            return self.say(["ask_clarify_date"], self.t("ask_correction"))
        self.readback_unclear()

    def readback_unclear(self):
        """An unclear reply at the read-back: ask for a repeat, then read the change back again, so a
        later 'yes' answers the read-back and not the repeat request."""
        self.unclear += 1
        if self.unclear >= 2:
            return self.hand_off("")
        self.say(["ask_repeat"], self.t("repeat_generic"))
        self.start_readback(self.pending, "")

    def commit(self):
        change = self.pending
        conf = self.tools.confirm_readback(change)
        if not conf.ok:  # no delivered read-back followed by a caller reply: do not mutate
            return self.tool_failure()
        self.readback_confirmed = True
        obs = self.tools.mutate(change)
        if not obs.ok:
            return self.tool_failure()
        snap = self.tools.read_bookings()  # the calendar is the source of truth
        if not snap.ok or not self._visible(change, snap.value):
            # apply succeeded but the change could not be confirmed on read-back: staff must reconcile
            self.unverified_change = True
            self.rec.turn("event", event="unverified_change", change=change)
            self.say(["hand_to_human"], self.t("unverified"))
            return self.end("unverified_change")
        self.mutation_performed = True
        self.performed_kind = change["kind"]
        self.pending = None
        self.stage = "after"
        self.say(["confirm_booking"], self.t(DONE_KEY[change["kind"]], slot=nlu.fmt_slot(change["slot"], self.lang)))

    @staticmethod
    def _visible(change, bookings):
        have = {(b["slot"], b["patient_id"]) for b in bookings}
        new = (change["slot"], change["patient_id"])
        if change["kind"] == "cancelled":
            return new not in have
        if change["kind"] == "rescheduled":
            return new in have and (change["from_slot"], change["patient_id"]) not in have
        return new in have

    def decline(self):
        self.say(["end_call"], self.t("declined"))
        self.end("declined")

    # ---- result
    def outcome(self):
        if self.end_reason in ("handoff", "unverified_change"):
            return "handed_to_human"
        if self.end_reason == "timeout":
            return "timeout_no_booking"
        if self.mutation_performed:
            return self.performed_kind
        if self.patient is None and (self.refusals or self.failed_ids):
            return "refused_identity"
        if self.date_q_open:
            return "ask_repeat"
        if self.slot_unavailable_reported:
            return "slot_unavailable"
        return "no_change"

    def result(self):
        return {
            "outcome": self.outcome(),
            "actions": list(self.actions),
            "identity": {"verified": self.patient is not None, "patient_id": self.patient,
                         "attempts": self.id_attempts, "refusals": self.refusals},
            "mutation_attempted": self.mutation_attempted,
            "mutation_performed": self.mutation_performed,
            "read_back_confirmed": self.readback_confirmed,
            "unverified_change": self.unverified_change,
            "end_reason": self.end_reason,
        }
