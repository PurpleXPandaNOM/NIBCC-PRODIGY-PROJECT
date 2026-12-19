import os
import sqlite3
import time
from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path
from zoneinfo import ZoneInfo

from learning import lessons, local, movement, schedule, stamp
from policy import MODES, allowed, expiry, packet, tutor
from social import duel, duel_state

DB = os.getenv("ROOTED_DB", "rooted.db")
PORT = int(os.getenv("ROOTED_PORT", "8123"))


def connect():
    db = sqlite3.connect(DB, timeout=60)
    db.row_factory = sqlite3.Row
    return db


def rows(db, sql, *args):
    return [dict(x) for x in db.execute(sql, args)]


def require(ok):
    if not ok:
        raise ValueError("Not permitted or invalid input")


def topic(db, course, values):
    c = db.execute(
        "insert into topics(course,subject,module,title,pre,hook,tip,example,question,answer,distractor,terms) values(?,?,?,?,?,?,?,?,?,?,?,?)",
        (course, *values),
    ).lastrowid
    db.execute(
        "insert into evidence(owner,concept) select owner,? from enrollment where course=?",
        (c, course),
    )
    db.execute("insert into refs values(?,?)", (c, values[8]))
    return c


def setup(db, zone):
    if db.execute("select 1 from sqlite_master where name='users'").fetchone():
        return
    db.executescript(Path("schema.sql").read_text())
    now = local(zone)
    for i, n in enumerate(["Aanya Patel", "Mira Shah", "Leo Park"], 1):
        db.execute(
            "insert into users(id,name,role,zone,expires) values(?,?,?,?,?)",
            (i, n, "teacher" if i == 2 else "student", zone, time.time() + 90 * 86400),
        )
    db.execute("insert into courses values(1,'Foundations of science',2)")
    db.execute("insert into enrollment values(1,1),(3,1)")
    for a in lessons:
        topic(db, 1, a)
    db.execute("update topics set mode='graded-open' where id=5")
    db.execute("update topics set mode='exam' where id=7")
    db.execute(
        "update evidence set wins=case concept when 1 then 3 when 2 then 2 when 3 then 1 when 4 then 1 when 6 then 2 when 8 then 2 else 0 end, weak=concept=4 where owner=1"
    )
    db.execute(
        "insert into work values(1,3,'I used mass alone.','Your diagram needs a direction for the net force. How could you show it?')"
    )
    for day in range(15):
        for h, c, k, title in [
            (9, 3, "Lecture", "Newton’s Laws"),
            (14, 6, "Lecture", "Linear equations"),
            (11, 9, "Lecture", "Photosynthesis"),
            (18, 3, "Office hours", "Meet Ms. Shah"),
            (17, 5, "Assignment", "Energy worksheet"),
            (10, 7, "Exam", "Algebra quiz"),
            (20, 3, "Assignment", "Forces lab report"),
        ]:
            if (
                (day % 3 == 0 and h in (9, 14))
                or (day % 3 == 1 and h == 11)
                or (day % 7 == 2 and h == 18)
                or (day, h) in [(3, 17), (6, 10), (2, 20)]
            ):
                db.execute(
                    "insert into events(owner,concept,start,kind,title,minutes) values(0,?,?,?,?,45)",
                    (
                        c,
                        stamp((now + timedelta(days=day)).replace(hour=h, minute=0)),
                        k,
                        title,
                    ),
                )
    schedule(db, 1, 4, 0, "Friction needs practice")
    schedule(db, 1, 3, 1, "After lecture")
    db.execute("update evidence set step=1 where owner=1 and concept=3")
    packet(db, 1, 4, "Student requested contact")


def state(db, user):
    u = user["id"]
    teacher = user["role"] == "teacher"
    courses = rows(
        db,
        "select * from courses where teacher=?"
        if teacher
        else "select * from courses where id in(select course from enrollment where owner=?)",
        u,
    )
    ids = {x["id"] for x in courses}
    topics = [x for x in rows(db, "select * from topics") if x["course"] in ids]
    cs = {t["id"] for t in topics}
    for t in topics:
        if not teacher:
            answer = t.pop("answer")
            if t["mode"] == "practice":
                t["options"] = sorted([answer, t["distractor"]])
                t.pop("distractor")
            if t["mode"] != "practice" or t["locked"]:
                for k in ["tip", "example", "distractor", "terms", "hook"]:
                    t.pop(k, None)
            else:
                t.pop("terms")

    def visible(table, fields="*"):
        return [
            r
            for r in rows(
                db,
                "select "
                + fields
                + " from "
                + table
                + ("" if teacher else " where owner=?"),
                *(() if teacher else (u,)),
            )
            if r["concept"] in cs
        ]

    packets = visible("packets")
    for p in packets:
        if allowed(db, p["owner"], p["concept"], "history"):
            p["history"] = rows(
                db,
                "select correct,hint,form from attempts where owner=? and concept=? order by ts desc limit 4",
                p["owner"],
                p["concept"],
            )
    result = {
        "user": dict(user),
        "courses": courses,
        "topics": topics,
        "events": [
            r
            for r in rows(
                db, "select * from events where owner in (0,?) order by start", u
            )
            if r["concept"] in cs
        ],
        "evidence": visible("evidence", "owner,concept,wins,weak,status,step"),
        "packets": sorted(packets, key=lambda x: -x["priority"]),
        "plans": visible("plans"),
        "materials": [
            m for m in rows(db, "select * from materials") if m["concept"] in cs
        ],
    }
    result["exemplars"] = [
        x
        for x in rows(
            db,
            "select concept,approved,owner=? as mine from exemplars where approved=1 or owner=? or ?",
            u,
            u,
            teacher,
        )
        if x["concept"] in cs
    ]
    if teacher:
        result.update(
            students=rows(db, "select id,name from users where role='student'"),
            proof=[
                r
                for r in visible(
                    "attempts", "owner,concept,correct,hint,form,ts,explanation"
                )
                if r["form"] == "Explain-back"
            ],
        )
    else:
        result.update(
            duel=duel_state(db, u),
            attempts=visible(
                "attempts",
                "concept,ts,correct,confidence,hint,elapsed,form,misconception",
            ),
            audit=visible("audit")[-100:],
            chats=visible("chats")[-60:],
            grants=visible("grants"),
            deadlines={c: expiry(db, u, c, "feedback") for c in cs},
        )
    return result


def act(db, user, d, sid, provider=None):
    a = d["action"]
    u = user["id"]
    teacher = user["role"] == "teacher"
    now = time.time()
    if a == "state":
        return {}
    if a == "course":
        require(teacher)
        cid = db.execute(
            "insert into courses(title,teacher) values(?,?)", (d["title"], u)
        ).lastrowid
        db.execute(
            "insert into enrollment select id,? from users where role='student'", (cid,)
        )
        return {}
    if a == "topic":
        require(
            teacher
            and db.execute(
                "select 1 from courses where teacher=? and id=?", (u, d["course"])
            ).fetchone()
        )
        if d["pre"]:
            require(
                db.execute(
                    "select 1 from topics where course=? and id=?",
                    (d["course"], d["pre"]),
                ).fetchone()
            )
        return {
            "selected": topic(
                db,
                d["course"],
                [
                    d[k]
                    for k in [
                        "subject",
                        "module",
                        "title",
                        "pre",
                        "hook",
                        "tip",
                        "example",
                        "question",
                        "answer",
                        "distractor",
                        "terms",
                    ]
                ],
            )
        }
    c = int(d.get("c", 1))
    t = db.execute("select * from topics where id=?", (c,)).fetchone()
    require(
        t
        and db.execute(
            "select 1 from courses where teacher=? and id=?"
            if teacher
            else "select 1 from enrollment where owner=? and course=?",
            (u, t["course"]),
        ).fetchone()
    )
    if a in ("event", "delete"):
        owner = 0 if teacher else u
        if d.get("id"):
            require(
                db.execute(
                    "delete from events where id=? and owner=? and kind!='Activity'",
                    (d["id"], owner),
                ).rowcount
            )
        if teacher and d.get("id"):
            db.execute(
                "delete from grants where purpose='feedback' and concept=?", (c,)
            )
        if a == "delete":
            return {}
        n = int(d["minutes"])
        kind = d["kind"]
        require(
            0 < n <= 1440
            and 0 < int(d["repeat"]) <= 52
            and kind
            in (
                "Lecture",
                "Assignment",
                "Exam",
                "Break",
                "Study",
                "Office hours",
                "Revision",
                "Meeting",
            )
        )
        for i in range(int(d["repeat"])):
            start = datetime.fromisoformat(d["start"]) + timedelta(days=7 * i)
            if db.execute(
                "select 1 from events where (owner in (0,?) or ?=0) and kind!='Activity' and start<? and datetime(start,minutes||' minutes')>datetime(?)",
                (owner, owner, stamp(start + timedelta(minutes=n)), stamp(start)),
            ).fetchone():
                raise ValueError("Calendar conflict. Choose another time.")
            db.execute(
                "insert into events(owner,concept,start,kind,title,minutes,reason,fixed) values(?,?,?,?,?,?,?,1)",
                (owner, c, stamp(start), kind, d["title"], n, "Manual entry"),
            )
        return {}
    if teacher:
        if a == "publish":
            require(t["mode"] == "practice")
            db.execute("update exemplars set approved=1 where concept=?", (c,))
        elif a == "settings":
            db.execute("delete from duels where concept=?", (c,))
            require(d["mode"] in MODES and -1 <= d["dial"] <= 3)
            db.execute(
                "update topics set mode=?,dial=?,examples=?,locked=?,flag=? where id=?",
                (
                    d["mode"],
                    d["dial"],
                    bool(d.get("examples")),
                    bool(d.get("locked")),
                    bool(d.get("flag")),
                    c,
                ),
            )
            if d.get("ref"):
                db.execute("update refs set solution=? where concept=?", (d["ref"], c))
        elif a == "material":
            db.execute(
                "insert into materials(concept,title,body) values(?,?,?)",
                (c, d["title"], d["body"]),
            )
        elif a == "verify":
            require(
                db.execute(
                    "update evidence set status=? where concept=? and owner=? and status='Awaiting review'",
                    (
                        "Teacher verified" if d["yes"] else "More practice",
                        c,
                        d["student"],
                    ),
                ).rowcount
            )
            db.execute(
                "insert into audit values(?,?,?,?)",
                (d["student"], c, now, "Teacher verification " + str(d["yes"])),
            )
        elif a == "reply":
            require(d["limit"] in [-1, 0, 1, 2, 3])
            db.execute(
                "update packets set reply=?,constraint_level=? where id=? and concept=?",
                (d["reply"], d["limit"], d["id"], c),
            )
        elif a == "approve":
            plan = db.execute(
                "select * from plans where id=? and concept=? and status='Pending teacher'",
                (d["id"], c),
            ).fetchone()
            require(plan)
            db.execute(
                "update plans set status=? where id=?",
                ("Approved" if d["yes"] else "Declined", d["id"]),
            )
            if d["yes"]:
                db.execute(
                    "delete from events where owner=? and concept=? and kind='Revision' and fixed=0",
                    (plan["owner"], c),
                )
        else:
            raise ValueError("Teacher action unavailable")
        return {}
    key = (u, c)
    e = db.execute("select * from evidence where owner=? and concept=?", key).fetchone()
    require(e)
    if a == "exemplar":
        require(t["mode"] == "practice")
        db.execute("delete from exemplars where owner=? and concept=?", key)
        if d["share"]:
            require(
                db.execute(
                    "select 1 from attempts where owner=? and concept=? and correct=1 and form='Explain-back'",
                    key,
                ).fetchone()
            )
            db.execute("insert into exemplars(owner,concept) values(?,?)", key)
    elif a == "duel":
        require(t["mode"] == "practice")
        duel(db, u, t, d)
    elif a == "preferences":
        ZoneInfo(d["zone"])
        require(0 <= d["hour"] < d["endhour"] <= 24)
        db.execute(
            "update users set zone=?,hour=?,endhour=?,memory=? where id=?",
            (d["zone"], d["hour"], d["endhour"], d["memory"][:500], u),
        )
        if (user["hour"], user["endhour"], user["zone"]) != (
            d["hour"],
            d["endhour"],
            d["zone"],
        ):
            for r in rows(
                db,
                "select distinct concept,step from evidence where owner=? and concept in (select concept from events where owner=? and kind='Revision' and fixed=0)",
                u,
                u,
            ):
                schedule(db, u, r["concept"], r["step"], "Changed availability")
    elif a == "clear":
        db.execute("delete from chats where owner=?", (u,))
    elif a == "grant":
        p = d["purpose"]
        require(p in ("feedback", "bands", "history"))
        end = min(expiry(db, u, c, p), user["expires"])
        if d["choice"] == "once":
            end = min(end, now + 300)
        db.execute(
            "delete from grants where owner=? and concept=? and purpose=?", (*key, p)
        )
        if d["choice"] != "decline":
            require(end > now)
            db.execute("insert into grants values(?,?,?,?)", (*key, p, end))
        db.execute(
            "insert into audit values(?,?,?,?)", (*key, now, p + " " + d["choice"])
        )
        if d["choice"] == "once":
            require(p != "history")
            result = tutor(db, u, t, e, "feedback" if p == "feedback" else "exam prep")
            db.execute(
                "delete from grants where owner=? and concept=? and purpose=?",
                (*key, p),
            )
            return result
    elif a == "chat":
        return tutor(db, u, t, e, d["message"][:1500], provider if d.get("synthetic") is True else None)
    elif a == "note":
        db.execute(
            "update packets set note=? where id=? and owner=? and concept=?",
            (d["note"][:500], d["id"], *key),
        )
    elif a == "contest":
        packet(db, u, c, "Estimate contested", force=True)
    elif a == "plan":
        require(d["kind"] in ("Lighter week", "Pause topic"))
        db.execute(
            "insert into plans(owner,concept,kind,status,ts) values(?,?,?,'Proposed',?)",
            (*key, d["kind"], now),
        )
    elif a == "accept":
        plan = db.execute(
            "select * from plans where id=? and owner=? and concept=? and status='Proposed'",
            (d["id"], *key),
        ).fetchone()
        require(plan)
        status = "Declined"
        if d["yes"]:
            status = "Pending teacher" if plan["kind"] == "Pause topic" else "Accepted"
            if status == "Accepted":
                db.execute(
                    "update events set minutes=10,reason='Lighter week' where owner=? and concept=? and kind='Revision' and fixed=0 and start between ? and ?",
                    (
                        *key,
                        stamp(local(user["zone"])),
                        stamp(local(user["zone"]) + timedelta(days=7)),
                    ),
                )
            packet(db, u, c, plan["kind"] + " · " + status, force=True)
        db.execute("update plans set status=? where id=?", (status, d["id"]))
    elif a in ("review", "attempt", "start"):
        require(t["mode"] == "practice")
        if a == "start":
            db.execute(
                "update evidence set started=? where owner=? and concept=?", (now, *key)
            )
            return {}
        step = e["step"]
        reason = "Lecture review"
        if a == "review":
            step = 0
            db.execute("update evidence set step=0 where owner=? and concept=?", key)
        result = {}
        if a == "attempt":
            confidence = int(d["confidence"])
            require(confidence in [1, 2, 3] and e["started"] > 0)
            answer = d["answer"].strip().casefold()
            require(0 < len(answer) <= 600)
            require(
                d["form"]
                in (
                    "Short answer",
                    "Explain-back",
                    "Timed revision",
                    "Flashcard",
                    "Multiple choice",
                )
            )
            explain = d["form"] == "Explain-back"
            correct = (
                all(word.strip().casefold() in answer for word in t["terms"].split(","))
                and len(answer) > 25
                if explain
                else answer == t["answer"].casefold()
            )
            hint = e["hint"]
            db.execute(
                "insert into attempts values(?,?,?,?,?,?,?,?,?,?,?)",
                (
                    *key,
                    now,
                    sid,
                    correct,
                    confidence,
                    hint,
                    int(now - e["started"]),
                    d["form"],
                    "" if correct else t["tip"],
                    answer[:600] if explain else "",
                ),
            )
            prior = db.execute(
                "select max(ts) from attempts where owner=? and concept=? and ts<? and correct=1 and hint=0",
                (*key, now),
            ).fetchone()[0]
            gain = int(correct and not hint and (not prior or now - prior >= 86400))
            step = (
                movement(correct, confidence, step, hint)
                if gain or not correct
                else max(1, step)
            )
            status = (
                "Awaiting review"
                if explain
                and correct
                and not hint
                and e["status"] != "Teacher verified"
                else e["status"]
            )
            db.execute(
                "update evidence set wins=wins+?,weak=?,step=?,status=?,started=0,hint=0 where owner=? and concept=?",
                (gain, not correct, step, status, *key),
            )
            reason = (
                "Independent recall"
                if gain
                else "Reinforcement"
                if not correct
                else "Practice completed"
            )
            result = {
                "correct": correct,
                "feedback": (
                    "Key terms present. Your teacher reviews explanations."
                    if explain
                    else "Correct!"
                )
                if correct
                else "Try again. " + t["tip"],
                "gain": gain,
            }
            if not correct:
                if (
                    t["pre"]
                    and not db.execute(
                        "select 1 from events where owner=? and concept=? and kind='Revision'",
                        (u, t["pre"]),
                    ).fetchone()
                ):
                    schedule(db, u, t["pre"], 0, "Prerequisite check")
                streak = rows(
                    db,
                    "select * from attempts where owner=? and concept=? and ts>? order by ts",
                    *key,
                    prior or 0,
                )
                if len(streak) >= 3:
                    result["feedback"] += (
                        " Try the prerequisite first, then draw a diagram."
                    )
                if (
                    len(streak) >= 5
                    and len({x["session"] for x in streak[:-2]}) >= 2
                    and max(x["hint"] for x in streak[:-2]) >= 2
                ):
                    packet(db, u, c, "Repeated misconception after new approach")
            recent = rows(
                db,
                "select * from attempts where owner=? and concept=? order by ts desc limit 6",
                *key,
            )
            if [x["correct"] for x in recent] == [0, 0, 0, 1, 1, 1]:
                packet(db, u, c, "Performance change", 2)
            seq = rows(
                db,
                "select max(hint) h,min(elapsed) delay from attempts where owner=? and concept=? group by session order by min(ts)",
                *key,
            )
            for size in (5, 7):
                window = seq[-size:][:5]
                if len(seq) >= size and all(
                    window[-1][k] > window[0][k]
                    and all(x[k] <= y[k] for x, y in pairwise(window))
                    for k in ("h", "delay")
                ):
                    result["feedback"] += " Try a first step before asking for help."
                    if size == 7:
                        packet(db, u, c, "Increasing reliance on hints")
        db.execute(
            "insert into events(owner,concept,start,kind,title,minutes) values(?,?,?,'Activity',?,1)",
            (*key, stamp(local(user["zone"])), reason),
        )
        schedule(db, u, c, step, reason)
        db.execute("insert into audit values(?,?,?,?)", (*key, now, reason))
        return result
    else:
        raise ValueError("Unknown action")
    return {}
