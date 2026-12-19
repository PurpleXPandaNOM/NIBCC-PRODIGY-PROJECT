import time


def duel_state(db, u):
    item = db.execute(
        "select * from duels where (host=? or guest=?) and ((started is null and created>?) or started>?) order by id desc limit 1",
        (u, u, time.time() - 300, time.time() - 90),
    ).fetchone()
    if not item:
        return None
    mine, other = (
        (item["host_result"], item["guest_result"])
        if item["host"] == u
        else (item["guest_result"], item["host_result"])
    )
    outcome = "Waiting"
    if mine is not None and other is not None:
        outcome = (
            "Draw" if mine == other else "You won" if mine > other else "Round complete"
        )
    return {
        "concept": item["concept"],
        "start": item["started"],
        "sent": mine is not None,
        "outcome": outcome,
    }


def duel(db, u, t, d):
    now = time.time()
    c = t["id"]
    current = duel_state(db, u)
    if d["op"] == "join":
        if current:
            raise ValueError("Already in a challenge")
        match = db.execute(
            "select id from duels where host!=? and guest is null and concept=? and created>? order by id limit 1",
            (u, c, now - 300),
        ).fetchone()
        if match:
            db.execute(
                "update duels set guest=?,started=? where id=?", (u, now, match[0])
            )
        else:
            db.execute(
                "insert into duels(concept,host,created) values(?,?,?)", (c, u, now)
            )
    elif d["op"] == "leave":
        db.execute(
            "delete from duels where concept=? and (host=? or guest=?)", (c, u, u)
        )
    else:
        if not (
            current
            and current["concept"] == c
            and current["start"]
            and not current["sent"]
            and now - current["start"] <= 60
        ):
            raise ValueError("Round closed")
        score = int(d["answer"].strip().casefold() == t["answer"].casefold())
        for who in ("host", "guest"):
            db.execute(
                f"update duels set {who}_result=? where {who}=? and concept=? and started=?",
                (score, u, c, current["start"]),
            )
