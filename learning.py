import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Textbook examples, independent problems, and rubric terms.
lessons = [
    (
        "Physics",
        "Motion",
        "Speed",
        0,
        "How does a bike computer turn wheel turns into speed?",
        "Divide distance by elapsed time.",
        "60 m in 3 s gives 20 m/s.",
        "A runner covers 80 m in 4 seconds. Speed in m/s?",
        "20",
        "10",
        "distance,time",
    ),
    (
        "Physics",
        "Motion",
        "Acceleration",
        1,
        "Why do you feel a push when a train starts?",
        "Divide the change in velocity by time.",
        "From rest to 6 m/s in 2 s gives 3 m/s².",
        "From rest to 20 m/s in 5 s. Acceleration in m/s²?",
        "4",
        "5",
        "velocity,time",
    ),
    (
        "Physics",
        "Forces",
        "Newton’s Laws",
        2,
        "Why do you lean forward when a bus brakes?",
        "Net force equals mass times acceleration.",
        "A 3 kg cart at 2 m/s² needs 6 N.",
        "A 5 kg trolley accelerates at 3 m/s². Net force in N?",
        "15",
        "8",
        "mass,acceleration",
    ),
    (
        "Physics",
        "Forces",
        "Friction",
        3,
        "Why are racing tyres different on rainy days?",
        "Kinetic friction magnitude equals coefficient times normal force.",
        "At coefficient 0.2 and normal force 10 N, friction is 2 N.",
        "A sliding box has a normal force of 40 N and coefficient 0.3. Friction in N?",
        "12",
        "40",
        "normal,coefficient",
    ),
    (
        "Physics",
        "Energy",
        "Kinetic energy",
        1,
        "Why does stopping distance rise so fast with speed?",
        "Halve the product of mass and speed squared.",
        "At 2 kg and 3 m/s the energy is 9 J.",
        "Energy of a 4 kg ball at 5 m/s in joules?",
        "50",
        "20",
        "mass,speed",
    ),
    (
        "Mathematics",
        "Algebra",
        "Linear equations",
        0,
        "How can a weighing scale solve a puzzle?",
        "Apply the same operation to both sides.",
        "If x + 3 = 8, subtract 3 to get x = 5.",
        "2x + 6 = 18. Find x.",
        "6",
        "12",
        "both,sides",
    ),
    (
        "Mathematics",
        "Algebra",
        "Slope",
        6,
        "How steep is an accessible ramp?",
        "Divide vertical rise by horizontal run.",
        "A rise of 4 over 2 gives 2.",
        "A line rises 15 over a run of 5. Find its slope.",
        "3",
        "5",
        "rise,run",
    ),
    (
        "Biology",
        "Cells",
        "Cell structure",
        0,
        "How does a cell control what enters?",
        "A membrane regulates exchange across a cell boundary.",
        "Water can move through a selectively permeable barrier.",
        "Name the selective barrier around a cell (one word).",
        "membrane",
        "nucleus",
        "cell,exchange",
    ),
    (
        "Biology",
        "Plants",
        "Photosynthesis",
        8,
        "Where does most of a tree’s dry mass come from?",
        "Plants use light energy to turn carbon dioxide and water into sugars.",
        "A growing leaf stores chemical energy in sugars.",
        "Which gas do leaves absorb for photosynthesis?",
        "carbon dioxide",
        "oxygen",
        "light,carbon",
    ),
]


def local(zone):
    return datetime.now(ZoneInfo(zone)).replace(tzinfo=None)


def phase(hour):
    return (
        "Morning"
        if 5 <= hour < 10
        else "Daytime"
        if 10 <= hour < 17
        else "Evening"
        if 17 <= hour < 19
        else "Night"
    )


def stamp(d):
    return d.isoformat(timespec="minutes")


def schedule(db, u, c, step, reason, anchor=None):
    pref = db.execute("select * from users where id=?", (u,)).fetchone()
    now = local(pref["zone"])
    anchor = anchor or now
    offsets = [0, 1, 3, 7, 14, 21, 30]
    db.execute(
        "delete from events where owner=? and concept=? and kind='Revision' and fixed=0",
        (u, c),
    )
    busy = list(
        db.execute(
            "select start,minutes,kind,concept from events where owner in (0,?)", (u,)
        )
    )
    deadline = min(
        [
            datetime.fromisoformat(e[0])
            for e in busy
            if e[3] == c and e[2] in ("Exam", "Assignment") and e[0] > stamp(now)
        ]
        + [now + timedelta(days=90)]
    )
    prev = now.date() - timedelta(days=1)
    for i in range(step, len(offsets)):
        day = max(
            prev + timedelta(days=1),
            anchor.date() + timedelta(days=offsets[i] - offsets[max(0, step - 1)]),
        )
        if i == step and step and now.date() < deadline.date() <= day:
            day = max(now.date(), deadline.date() - timedelta(days=1))
        slot = datetime.combine(day, datetime.min.time()).replace(hour=pref["hour"])
        for _ in range(3000):
            if slot.hour >= pref["endhour"]:
                slot = (slot + timedelta(days=1)).replace(hour=pref["hour"], minute=0)
            if slot >= now and not any(
                stamp(slot + timedelta(minutes=20)) > e[0]
                and slot < datetime.fromisoformat(e[0]) + timedelta(minutes=e[1])
                for e in busy
            ):
                break
            slot += timedelta(minutes=20)
        else:
            raise ValueError("No free time")
        prev = slot.date()
        label = [
            "Active recall",
            "Retrieval",
            "Practice",
            "Application",
            "Retention",
            "Recall",
            "Long review",
        ][i]
        db.execute(
            "insert into events(owner,concept,start,kind,title,minutes,reason) values(?,?,?,'Revision',?,20,?)",
            (u, c, stamp(slot), label, reason),
        )
        db.execute(
            "insert into audit values(?,?,?,?)",
            (u, c, time.time(), reason + " → " + stamp(slot)),
        )


def movement(correct, confidence, step, assisted):
    if not correct:
        return 1
    if assisted or confidence == 1:
        return max(1, step)
    return min(step + 1, 6)
