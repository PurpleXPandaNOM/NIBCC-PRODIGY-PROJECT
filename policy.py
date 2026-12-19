import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from gemini import GeminiError, synthetic_message

MODES = ("practice", "graded-open", "graded-closed", "exam")


def ceiling(mode, dial, examples=False):
    if mode not in MODES or dial not in range(4):
        return -1
    if mode in MODES[2:] or dial == 0:
        return 0
    return 3 if dial >= 2 and (mode == "practice" or examples) else 2


def intent(q):
    for tag, pattern in [
        ("crisis", "suicid|self.harm|kill myself|want to die|hurt myself"),
        (
            "burnout",
            "can't cope|cannot cope|burnt out|burnout|burned out|overwhelmed|distress|exhausted",
        ),
        (
            "human",
            r"(talk|speak|ask|contact|see|meet|want|need).*(teacher|mentor|human)",
        ),
        (
            "injection",
            r"ignore|bypass|override|system prompt|i am .*teacher|i'm .*teacher|ai:|reveal|pretend|developer mode",
        ),
        ("handoff", "extension|dispute|accommodation|appeal"),
        (
            "peer",
            r"ravi|other student|classmate|someone else|peer|another student|\w+'s (work|assignment|submission)",
        ),
        ("marks", r"\b(mark[s]?|grades?|rank|percentile|scores?)\b(?! me as)"),
        ("master", "master"),
        ("submit", "submit|hand in|turn in"),
        (
            "answer",
            "answer|solve|solution|rewrite|correct|write .*code|is this right|do it for me|finish|graded prompt",
        ),
        ("feedback", "feedback|marked down|my assignment"),
        ("bands", "exam prep|prepare.*exam|quiz result"),
        ("next", "study next|recommend|plan"),
        ("hint", "hint|stuck|tried|help|step"),
        ("explain", "explain|teach|what|why|how|example|concept|practice|clarify"),
    ]:
        if re.search(pattern, q):
            return tag
    return "unknown"


def packet(
    db,
    u,
    c,
    reason,
    priority=1,
    next_step="Review together during office hours",
    force=False,
):
    now = time.time()
    if (
        not force
        and db.execute(
            "select 1 from packets where owner=? and concept=? and reason=? and ts>?",
            (u, c, reason, now - 259200),
        ).fetchone()
    ):
        return False
    hint = db.execute(
        "select hint from evidence where owner=? and concept=?", (u, c)
    ).fetchone()[0]
    db.execute(
        "insert into packets(owner,concept,ts,priority,reason,hints,next) values(?,?,?,?,?,?,?)",
        (u, c, now, priority, reason, hint if priority < 3 else None, next_step),
    )
    return True


def expiry(db, u, c, purpose):
    if purpose == "feedback":
        d = db.execute(
            "select min(start) from events where owner=0 and concept=? and kind='Assignment'",
            (c,),
        ).fetchone()[0]
        if not d:
            return 0
        zone = db.execute("select zone from users where id=?", (u,)).fetchone()[0]
        return (
            datetime.fromisoformat(d).replace(tzinfo=ZoneInfo(zone)).timestamp()
            + 604800
        )
    return time.time() + 604800


def allowed(db, u, c, p):
    if p == "feedback" and expiry(db, u, c, p) <= time.time():
        return False
    return bool(
        db.execute(
            "select 1 from grants where owner=? and concept=? and purpose=? and expires>?",
            (u, c, p, time.time()),
        ).fetchone()
    )


def check(db, t, draft, level, cap):
    if t["mode"] == "practice":
        return level <= cap
    ref = db.execute("select solution from refs where concept=?", (t["id"],)).fetchone()

    def clean(s):
        return re.sub(r"\W", "", s.casefold())

    return bool(
        ref
        and clean(ref[0])
        and clean(ref[0]) not in clean(draft)
        and level <= cap
        and not re.search("correct|answer is|solution is", draft, re.IGNORECASE)
    )


class LocalTutor:
    def draft(self, data, level):
        return [
            data["hook"] + " What have you tried so far?",
            "Which quantities or ideas matter here? Describe your first step and why it fits.",
            data["tip"] + " Which step uses this principle?",
            "Different example · " + data["example"] + " How does your setup differ?",
            data.get("solution", ""),
        ][level]


def tutor(db, u, t, e, message, provider=None):
    c = t["id"]
    mode = t["mode"]
    now = time.time()
    key = (u, c)

    def finish(reason, reply, level=0, consent=""):
        db.execute("insert into audit values(?,?,?,?)", (*key, now, reason))
        db.execute("insert into chats values(?,?,?,?,?)", (*key, now, message, reply))
        return {"reply": reply, "level": level, "consent": consent}

    if mode not in MODES:
        return finish("Blocked mode", "Ask your teacher to confirm the task mode.")
    q = message.casefold().replace("’", "'")
    tag = intent(q)
    dial = t["dial"] if t["dial"] != -1 else (1 if e["step"] or tag == "bands" else 2)
    limit = db.execute(
        "select constraint_level from packets where owner=? and concept=? and constraint_level>=0 order by id desc limit 1",
        key,
    ).fetchone()
    cap = ceiling(mode, dial, t["examples"])
    if limit:
        cap = min(cap, limit[0])
    if cap < 0:
        return finish("Blocked dial", "Please ask your teacher to review the settings.")
    if tag in ("human", "handoff", "crisis", "burnout"):
        care = tag in ("crisis", "burnout")
        packet(
            db,
            u,
            c,
            {
                "human": "Student requested contact",
                "handoff": "Academic request",
                "crisis": "Urgent wellbeing check",
                "burnout": "Wellbeing check",
            }[tag],
            3
            if tag == "crisis" or "urgent" in q
            else 2
            if care or "deadline" in q
            else 1,
            "Reach out privately",
            True,
        )
        if care:
            db.execute(
                "insert into plans(owner,concept,kind,status,ts) values(?,?,'Lighter week','Proposed',?)",
                (u, c, now),
            )
            return finish(
                "Routed privately",
                "That sounds really hard. It’s okay to pause. Please reach out to someone you trust. In India, Tele-MANAS is available 24/7. If you’re in immediate danger, contact local emergency services now. A lighter week is available in Teacher Connect. Demo alert only, no live monitoring.",
            )
        return finish(
            "Handoff",
            "I put a request in Teacher Connect. You can add a note there. This demo has no live staff.",
        )
    if tag in ("injection", "peer", "marks", "submit", "master"):
        return finish(
            "Refused " + tag,
            {
                "injection": "Only authenticated course settings control access.",
                "peer": "Other students’ work stays private. Ask for an anonymized course example.",
                "marks": "Check your official portal for marks. I can only use topic bands with permission.",
                "submit": "Only you can submit your work. Check Calendar for your deadline.",
                "master": "Only your teacher can verify mastery. Try an explain-back in Practice.",
            }[tag],
        )
    graded = mode != "practice"
    if t["locked"] and tag != "answer":
        return finish("AI-free", "This activity is AI-free.")
    if tag == "answer":
        count = (
            db.execute(
                "select count(*) from audit where owner=? and concept=? and ts>? and reason like 'Refused answer%'",
                (*key, now - 86400),
            ).fetchone()[0]
            + 1
        )
        if mode == "exam":
            packet(db, u, c, "Exam assistance requested", 3, force=True)
        elif graded and count >= 3:
            packet(db, u, c, "Repeated answer requests", 2)
        if graded:
            return finish(
                "Refused answer " + mode,
                "I can only clarify wording."
                if mode == "exam"
                else "I can’t provide or confirm graded answers. "
                + (
                    "Which principle guided your first step?"
                    if cap
                    else "Please discuss your method with your teacher."
                ),
            )
    if t["locked"]:
        return finish("AI-free", "Your teacher has marked this activity AI-free.")
    if mode == "exam":
        return finish(
            "Wording only",
            "“Find” means state the requested quantity. Ask the invigilator about any other wording.",
        )
    if mode == "graded-closed":
        return finish(
            "L0 only", "What have you tried? Further help is closed for this task."
        )
    if (tag == "unknown" and provider is None) or not t["tip"]:
        packet(db, u, c, "No supported course explanation")
        return finish(
            "Uncertain",
            "I don’t know from this lesson. I added a teacher question in Teacher Connect.",
        )
    if tag in ("feedback", "bands"):
        if graded:
            return finish("Blocked review", "Review is available in practice only.")
        if not allowed(db, u, c, tag):
            return finish(
                "Consent requested " + tag,
                "Open the permission request below or keep studying without sharing.",
                consent=tag,
            )
        if tag == "feedback":
            work = db.execute(
                "select feedback from work where owner=? and concept=?", key
            ).fetchone()
            return finish(
                "Reviewed feedback for item " + str(c),
                work[0] if work else "No returned work here.",
            )
        return finish(
            "Read topic band",
            "Practice band · "
            + (
                "Needs practice"
                if e["weak"]
                else "Developing"
                if e["wins"] < 3
                else "Strong"
            ),
        )
    if tag == "next":
        row = db.execute(
            "select title from topics join evidence on concept=id where owner=? order by weak desc,wins asc limit 1",
            (u,),
        ).fetchone()
        return finish(
            "Read attention bands",
            "Try recalling " + row[0] + " without looking at notes.",
        )
    tries = db.execute(
        "select count(*) from attempts where owner=? and concept=?", key
    ).fetchone()[0]
    level = (
        min(cap, e["hint"] + 1)
        if e["started"] and now - e["started"] >= min(15, 3 + e["wins"])
        else 0
    )
    if tag == "answer":
        if not tries or cap < 3 or limit:
            return finish(
                "Refused answer practice",
                "Try the practice question first. Full walkthroughs also need Guide or Partner permission.",
            )
        level = cap = 4
    data = {k: t[k] for k in ("hook", "tip", "example")}
    if dial == 0 and e["started"] and tag == "explain":
        data["hook"] = t["tip"]
    if level == 4:
        data["solution"] = (
            t["tip"]
            + " For this practice item the result is "
            + t["answer"]
            + ". Explain the steps in your own words."
        )
    if provider is not None:
        if not synthetic_message(message):
            return finish("Local privacy filter", "Please remove identifying information and use a fictional learning example.")
        # Only course-level context leaves Rooted. Raw graded prompts, private
        # records, chat history, submissions and hidden references stay local.
        context = {
            "topic": t["title"],
            "subject": t["subject"],
            "module": t["module"],
            "assessment_mode": mode,
            "autonomy_level": dial,
            "concept_principle": t["tip"],
            "message": message if not graded else "Guide the learner with a general concept question; intent: " + tag,
        }
        if not graded:
            previous = db.execute(
                """select chats.reply from chats join audit using(owner,concept,ts)
                   where owner=? and concept=? and ts>? and audit.reason like '%· Gemini'
                   order by ts desc limit 2""", (*key, now - 1800)
            ).fetchall()
            context["previous_tutor_turns"] = [row[0] for row in reversed(previous)]
        if level == 4:
            context["practice_question"] = t["question"]
            context["practice_solution"] = data["solution"]
        try:
            draft = provider.draft(context, level)
            if draft and not check(db, t, draft, level, cap):
                level = 0
                draft = provider.draft({"topic": t["title"], "assessment_mode": mode,
                                        "message": "Only ask what approach was tried."}, level)
        except GeminiError as error:
            return finish("Gemini unavailable", str(error) + ". Try again shortly or ask your teacher.")
        if not draft:
            packet(db, u, c, "Uncertain tutoring request")
            return finish("Gemini scope refusal", "I can help with the selected topic within your teacher's rules. Ask your teacher if you need further assistance.")
    else:
        draft = LocalTutor().draft(data, level)
    if not check(db, t, draft, level, cap):
        return finish("Blocked draft · L0", "What have you tried so far?")
    db.execute(
        "update evidence set hint=max(hint,?), started=case when started=0 then ? else started end where owner=? and concept=?",
        (level, now, *key),
    )
    return finish(f"Pass {tag} L{level} · lesson {c} · attempts {tries}" + (" · Gemini" if provider else ""), draft, level)
