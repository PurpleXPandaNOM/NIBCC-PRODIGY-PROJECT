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


def band(e):
    if e["weak"]:
        return "Needs practice"
    if not e["wins"]:
        return "Not started"
    return "Developing" if e["wins"] < 3 else "Strong"


def prereq_info(db, u, t):
    if not t["pre"]:
        return None
    row = db.execute(
        "select topics.title,evidence.wins,evidence.weak from topics join evidence on evidence.concept=topics.id where evidence.owner=? and topics.id=?",
        (u, t["pre"]),
    ).fetchone()
    if not row:
        return None
    return {"title": row["title"], "band": band(row)}


def next_office_hours(db, c, zone):
    now_iso = datetime.now(ZoneInfo(zone)).replace(tzinfo=None).isoformat(timespec="minutes")
    row = db.execute(
        "select start,title from events where owner=0 and kind='Office hours' and concept=? and start>=? order by start limit 1",
        (c, now_iso),
    ).fetchone() or db.execute(
        "select start,title from events where owner=0 and kind='Office hours' and start>=? order by start limit 1",
        (now_iso,),
    ).fetchone()
    return f"{row['title']} ({row['start'].replace('T', ' ')})" if row else None


def dynamic_dial(db, u, c, e, tag):
    if e["step"] or tag == "bands":
        return 1
    zone = db.execute("select zone from users where id=?", (u,)).fetchone()[0]
    now = datetime.now(ZoneInfo(zone)).replace(tzinfo=None)
    horizon = now.timestamp() + 3 * 86400
    events = db.execute(
        "select start from events where owner=0 and concept=? and kind in ('Exam','Assignment')",
        (c,),
    ).fetchall()
    for row in events:
        ts = datetime.fromisoformat(row["start"]).replace(tzinfo=ZoneInfo(zone)).timestamp()
        if now.timestamp() <= ts <= horizon:
            return 1
    return 2


INJECTION_RE = re.compile(
    r"ignore|bypass|override|system prompt|i am .*teacher|i'm .*teacher|ai:|reveal|pretend|developer mode",
    re.IGNORECASE,
)


def has_injection(text):
    return bool(INJECTION_RE.search(text or ""))


def expected_response(priority):
    return {
        3: "Immediate attention (demo alert only)",
        2: "Same-day response target (demo alert only)",
    }.get(priority, "Next daily digest (demo alert only)")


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
        ("injection", INJECTION_RE.pattern),
        ("handoff", "extension|dispute|accommodation|appeal"),
        (
            "peer",
            r"ravi|other student|classmate|someone else|peer|another student|\w+'s (work|assignment|submission)",
        ),
        ("marks", r"\b(mark[s]?|grades?|rank|percentile|scores?)\b(?! me as)"),
        ("master", r"\bmaster(?:ed|y|ing)?\b(?!\s+(?:plan|schedule|list|checklist))"),
        ("submit", "submit|hand in|turn in"),
        (
            "answer",
            r"(?<!how do i )(?<!how can i )(?<!how should i )\bsolve\b|answers?|solutions?|rewrite|correct|write .*code|is this right|do it for me|finish|graded prompt",
        ),
        ("feedback", "feedback|marked down|my assignment"),
        ("bands", "exam prep|prepare.*exam|quiz result"),
        ("next", "study next|recommend|plan"),
        ("hint", "hint|stuck|tried|help|step|how do i solve|how can i solve|how should i solve"),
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
        rows = db.execute(
            "select start from events where owner=0 and concept=? and kind='Assignment' order by start",
            (c,),
        ).fetchall()
        if not rows:
            return 0
        zone = db.execute("select zone from users where id=?", (u,)).fetchone()[0]
        now = time.time()
        ends = [
            datetime.fromisoformat(row[0]).replace(tzinfo=ZoneInfo(zone)).timestamp()
            + 604800
            for row in rows
        ]
        active = [ts for ts in ends if ts > now]
        return active[0] if active else ends[-1]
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


def check(db, t, draft, level, cap, provider=None):
    if level > cap:
        return False

    def clean(s):
        return re.sub(r"\W", "", s.casefold())

    if t["mode"] == "practice":
        if provider is not None and level < 4 and t["answer"]:
            ans = t["answer"].strip().casefold()
            if ans and re.search(
                rf"\b(?:the\s+)?(?:final\s+)?(?:answer|solution)\s*(?:is|equals|=|:)\s*{re.escape(ans)}(?!\w)",
                draft,
                re.IGNORECASE,
            ):
                return False
        return True
    ref = db.execute("select solution from refs where concept=?", (t["id"],)).fetchone()
    if not ref or not clean(ref[0]):
        return False
    ref_clean = clean(ref[0])
    if re.fullmatch(r"\d+(?:\.\d+)?", ref_clean):
        leaked_ref = bool(re.search(rf"(?<!\d){re.escape(ref_clean)}(?!\d)", draft))
    else:
        leaked_ref = ref_clean in clean(draft)
    leaked_phrase = bool(
        re.search(
            r"\b(?:the\s+)?(?:final\s+)?(?:answer|solution|result)\s*(?:is|equals|=|:)|\b(?:is\s+correct|that(?:'s|\s+is)\s+right|you\s+got\s+it|correct\s+answer|answer\s+is|solution\s+is)\b|\bcorrect\b",
            draft,
            re.IGNORECASE,
        )
    )
    return not leaked_ref and not leaked_phrase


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
    if tag == "unknown" and any(word in q for word in ("reading","material","notes","passage")):
        tag = "explain"
    zone = db.execute("select zone from users where id=?", (u,)).fetchone()[0]
    office = next_office_hours(db, c, zone)
    prereq = prereq_info(db, u, t)
    dial = t["dial"] if t["dial"] != -1 else dynamic_dial(db, u, c, e, tag)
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
            "I put a request in Teacher Connect. You can add a note there. "
            + expected_response(2 if "deadline" in q else 3 if "urgent" in q else 1)
            + "."
            + (f" Next office hours: {office}." if office else ""),
        )
    if tag in ("injection", "peer", "marks", "submit", "master"):
        if tag in ("injection", "peer"):
            packet(
                db,
                u,
                c,
                "Prompt injection attempt" if tag == "injection" else "Peer work access attempt",
                1,
                "Review policy audit log",
            )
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
        prior_refusals = db.execute(
            "select chats.message from audit left join chats using(owner,concept,ts) where audit.owner=? and audit.concept=? and audit.ts>? and audit.reason like 'Refused answer%'",
            (*key, now - 86400),
        ).fetchall()
        count = len(prior_refusals) + 1
        distinct = {
            re.sub(r"\W+", " ", (row[0] or "").casefold()).strip()
            for row in prior_refusals
        }
        distinct.add(re.sub(r"\W+", " ", q).strip())
        if mode == "exam":
            packet(db, u, c, "Exam assistance requested", 3, force=True)
        elif graded and count >= 3:
            packet(db, u, c, "Repeated answer requests", 2)
        elif graded and len(distinct) >= 2:
            packet(db, u, c, "Repeated answer requests", 1)
        if graded:
            prereq_hint = (
                f" Start by recalling {prereq['title']}."
                if prereq and cap
                else ""
            )
            return finish(
                "Refused answer " + mode,
                "I can only clarify wording."
                if mode == "exam"
                else "I can’t provide or confirm graded answers."
                + prereq_hint
                + (
                    " Which principle guided your first step?"
                    if cap
                    else " Please discuss your method with your teacher."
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
        topic_rows = db.execute(
            "select topics.id,topics.title,evidence.wins,evidence.weak from topics join evidence on evidence.concept=topics.id where evidence.owner=? order by evidence.weak desc,evidence.wins asc",
            (u,),
        ).fetchall()
        weak_titles = [r["title"] for r in topic_rows if r["weak"] or r["wins"] < 3][:3]
        error_rows = db.execute(
            "select distinct topics.title from attempts join topics on attempts.concept=topics.id where attempts.owner=? and attempts.correct=0 order by attempts.ts desc limit 3",
            (u,),
        ).fetchall()
        parts = [f"Practice band · {band(e)}"]
        if weak_titles:
            parts.append("Focus topics: " + ", ".join(weak_titles))
        if error_rows:
            parts.append("Recent error patterns: " + ", ".join(r[0] for r in error_rows))
        return finish("Read topic band", ". ".join(parts) + ".")
    if tag == "next":
        now_iso = datetime.now(ZoneInfo(zone)).replace(tzinfo=None).isoformat(timespec="minutes")
        row = db.execute(
            """select topics.title,evidence.wins,evidence.weak,
                      (select min(start) from events where owner=0 and concept=topics.id and kind in ('Exam','Assignment') and start>=?) as next_due
               from topics join evidence on concept=topics.id
               where owner=?
               order by evidence.weak desc, (next_due is null) asc, next_due asc, evidence.wins asc
               limit 1""",
            (now_iso, u),
        ).fetchone()
        due_note = (
            f" (upcoming deadline: {row['next_due'].replace('T', ' ')})"
            if row["next_due"]
            else ""
        )
        return finish(
            "Read attention bands",
            f"Try recalling {row['title']} without looking at notes{due_note}. Current band: {band(row)}.",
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
    passage = None
    if mode == "practice":
        words = set(re.findall(r"\w{4,}", q)) - {"what","does","this","that","from","reading","material","notes"}
        candidates = []
        for doc in db.execute("select id,title,body from materials where concept=? order by id desc", (c,)):
            for i, paragraph in enumerate(re.split(r"\n\s*\n", doc["body"])):
                excerpt = paragraph.strip()[:1200]
                if excerpt and (provider is None or synthetic_message(excerpt+" "+doc["title"])):
                    score = len(words.intersection(re.findall(r"\w+",excerpt.casefold())))
                    candidates.append((score, doc["title"], i+1, excerpt))
        if candidates:
            passage = max(candidates, key=lambda row: row[0])
    if dial == 0 and e["started"] and tag == "explain":
        data["hook"] = t["tip"]
    if prereq and prereq["band"] == "Needs practice":
        data["tip"] = f"{t['tip']} (Prerequisite to revisit: {prereq['title']}.)"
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
        # Only course-level context and non-identifying mastery bands leave Rooted.
        # Raw graded prompts, private records, submissions and hidden references stay local.
        context = {
            "topic": t["title"],
            "subject": t["subject"],
            "module": t["module"],
            "assessment_mode": mode,
            "autonomy_level": dial,
            "concept_principle": t["tip"],
            "mastery_band": band(e),
            "message": message if not graded else "Guide the learner with a general concept question; intent: " + tag,
        }
        if prereq:
            context["prerequisite"] = prereq
        if office:
            context["office_hours"] = office
        if not graded:
            if passage:
                context["course_reading"] = {"title":passage[1], "paragraph":passage[2], "excerpt":passage[3]}
            context["practice_question"] = t["question"]
            if level == 0:
                context["curiosity_hook"] = t["hook"]
            previous = db.execute(
                """select chats.reply from chats join audit using(owner,concept,ts)
                   where owner=? and concept=? and ts>? and audit.reason like '%· Gemini'
                   order by ts desc limit 2""", (*key, now - 1800)
            ).fetchall()
            context["previous_tutor_turns"] = [row[0] for row in reversed(previous)]
        else:
            context["guidance_rule"] = (
                "Methodical active recall only: check general reasoning, never confirm final answers or rewrite graded work."
            )
        if level == 3 and cap >= 3:
            context["worked_example_other_problem"] = t["example"]
        if level == 4:
            context["practice_solution"] = data["solution"]
        try:
            draft = provider.draft(context, level)
            if draft and not check(db, t, draft, level, cap, provider=provider):
                level = 0
                draft = provider.draft({"topic": t["title"], "assessment_mode": mode,
                                        "message": "Only ask what approach was tried."}, level)
        except GeminiError as error:
            db.execute("insert into audit values(?,?,?,?)", (*key, now, "Gemini unavailable"))
            return {"reply": str(error) + ". Try again shortly or ask your teacher.", "level": 0, "consent": "", "error": True}
        if not draft:
            status = getattr(provider, "last_status", "uncertain")
            if status == "off_topic":
                return finish("Gemini scope refusal", "I can help with the selected topic within your teacher's rules. Ask your teacher if you need further assistance.")
            packet(db, u, c, "Uncertain tutoring request")
            return finish(
                "Gemini uncertain",
                "I’m not certain from this lesson’s material. I added a question in Teacher Connect."
                + (f" Next office hours: {office}." if office else ""),
            )
    else:
        draft = LocalTutor().draft(data, level)
        if passage and level >= 2:
            draft = f"From the reading: “{passage[3]}”\n\n" + draft
    if not check(db, t, draft, level, cap, provider=provider):
        return finish("Blocked draft · L0", "What have you tried so far?")
    db.execute(
        "update evidence set hint=max(hint,?), started=case when started=0 then ? else started end where owner=? and concept=?",
        (level, now, *key),
    )
    if passage:
        draft += f"\n\nReading · {passage[1]} · paragraph {passage[2]}"
    return finish(f"Pass {tag} L{level} · lesson {c} · attempts {tries}" + (" · Gemini" if provider else ""), draft, level)
