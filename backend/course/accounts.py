"""Single-course identity and history. No enterprise identity, token or LLM tables."""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import time
from calendar import monthrange
from collections import deque
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Literal

import anyio
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from conversation import RECENT_TURNS, earlier_summary

DB = Path(os.getenv("COURSE_DB", Path(__file__).with_name("private") / "course.sqlite3"))
router = APIRouter(prefix="/api")
sessions = {}
attempts = deque()
COOKIE = "os2027"
password_limiter = anyio.CapacityLimiter(4)


@contextmanager
def db():
    con = sqlite3.connect(DB, timeout=8)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()


def initialize():
    DB.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with db() as con:
        con.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT UNIQUE COLLATE NOCASE,
          salt BLOB NOT NULL,digest BLOB NOT NULL,role TEXT CHECK(role IN ('student','teacher')) NOT NULL);
        CREATE TABLE IF NOT EXISTS threads(id INTEGER PRIMARY KEY,owner INTEGER NOT NULL,title TEXT NOT NULL,
          folder TEXT DEFAULT '',favorited_at TEXT,created_at TEXT,updated_at TEXT,hidden INTEGER DEFAULT 0);
        CREATE INDEX IF NOT EXISTS by_owner ON threads(owner,updated_at);
        CREATE TABLE IF NOT EXISTS turns(id INTEGER PRIMARY KEY,thread INTEGER NOT NULL,question TEXT NOT NULL,
          answer TEXT NOT NULL,category TEXT,chapter TEXT,reply INTEGER,created_at TEXT,rating INTEGER);
        CREATE INDEX IF NOT EXISTS by_thread ON turns(thread,id);
        CREATE TABLE IF NOT EXISTS lab_inputs(
          turn_id INTEGER PRIMARY KEY REFERENCES turns(id), source TEXT NOT NULL, report TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS materials(id INTEGER PRIMARY KEY,author INTEGER NOT NULL,title TEXT UNIQUE,body TEXT);
        """)
    DB.chmod(0o600)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(pattern=r"^[a-zA-Z0-9_一-鿿-]{3,32}$")
    password: SecretStr = Field(min_length=10, max_length=128)


def digest(password, salt):
    return hashlib.scrypt(password.get_secret_value().encode(), salt=salt, n=32768, r=8, p=1, maxmem=67108864)


def create_user(credentials, role):
    salt = os.urandom(16)
    verifier = digest(credentials.password, salt)
    try:
        with db() as con:
            uid = con.execute("INSERT INTO users(name,salt,digest,role) VALUES(?,?,?,?)",
                              (credentials.name, salt, verifier, role)).lastrowid
            return dict(id=uid, name=credentials.name, role=role)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "此账号已被使用")


def authenticate(credentials):
    with db() as con:
        row = con.execute("SELECT * FROM users WHERE name=?", (credentials.name,)).fetchone()
    value = digest(credentials.password, row["salt"] if row else bytes(16))
    if not row or not secrets.compare_digest(value, row["digest"]):
        raise HTTPException(401, "账号或密码不正确")
    return {k: row[k] for k in ("id","name","role")}


def current(request: Request):
    entry = sessions.get(request.cookies.get(COOKIE))
    if not entry or time.monotonic() >= entry[1]:
        raise HTTPException(401, "请登录课程账号")
    expected=request.headers.get("x-course-account")
    if expected and expected!=str(entry[0]["id"]):
        raise HTTPException(401,"当前浏览器已切换账号")
    return entry[0]


def teacher(user=Depends(current)):
    if user["role"] != "teacher":
        raise HTTPException(403, "仅课程教师可操作")
    return user


@router.post("/register")
@router.post("/login")
async def login(request: Request, credentials: Credentials, response: Response):
    now = time.monotonic()
    while attempts and now-attempts[0][0] > 60:
        attempts.popleft()
    if len(attempts) >= 300 or sum(1 for _,n in attempts if n==credentials.name.lower()) > 15:
        raise HTTPException(429, "操作过于频繁，请稍后重试")
    attempts.append((now,credentials.name.lower()))
    if request.url.path.endswith("/register"):
        user = await anyio.to_thread.run_sync(create_user, credentials, "student", limiter=password_limiter)
    else:
        user = await anyio.to_thread.run_sync(authenticate, credentials, limiter=password_limiter)
    for k,(_,expires) in list(sessions.items()):
        if now>=expires or k==request.cookies.get(COOKIE):
            sessions.pop(k, None)
    key = secrets.token_urlsafe(32)
    sessions[key] = (user, now+12*3600)
    response.set_cookie(COOKIE, key, httponly=True, samesite="strict", secure=request.url.scheme=="https", path="/api")
    return user


@router.post("/logout")
async def logout(request: Request, response: Response):
    sessions.pop(request.cookies.get(COOKIE), None)
    response.delete_cookie(COOKIE, path="/api")
    return {"ok": True}


@router.get("/me")
async def me(user=Depends(current)):
    return user


def owned(con, uid, sid):
    row = con.execute("SELECT * FROM threads WHERE id=? AND owner=? AND NOT hidden", (sid,uid)).fetchone()
    if not row:
        raise HTTPException(404, "对话不存在")
    return dict(row)


def conversation_context(uid, query):
    """Read a continuous, owner-checked scope. Never accept a client-supplied transcript for a thread."""
    sid = query.session_id
    before = query.before_turn_id
    if sid is None:
        if before is not None:
            raise HTTPException(400, "请先选择对话。")
        return [(t.question, t.answer) for t in query.history], ""
    with db() as con:
        owned(con, uid, sid)
        if before is not None and not con.execute(
                "SELECT 1 FROM turns WHERE thread=? AND id=?", (sid, before)).fetchone():
            raise HTTPException(404, "未找到这轮问答。")
        rows = con.execute("""SELECT question, category, chapter,
                CASE WHEN json_extract(answer, '$.generated') THEN json_extract(answer, '$.answer')
                     ELSE '' END AS answer
            FROM turns WHERE thread=? AND (? IS NULL OR id<?)
            AND COALESCE(json_extract(answer, '$.incomplete'), 0)=0
            ORDER BY id DESC""", (sid,before,before))
        def scoped():
            for row in rows:
                if (row["category"], row["chapter"]) != (query.category, query.chapter):
                    break
                yield row
        source = scoped()
        recent = []
        for row in source:
            recent.append((row["question"], row["answer"]))
            if len(recent) == RECENT_TURNS:
                break
        return recent[::-1], earlier_summary(source)


def save_turn(uid, query, answer):
    now = timestamp()
    with db() as con:
        sid = query.session_id
        if sid is None:
            sid = con.execute("INSERT INTO threads(owner,title,created_at,updated_at) VALUES(?,?,?,?)",
                              (uid, ("实验 · " if query.lab or query.project else "") + query.question[:48], now, now)).lastrowid
        else:
            owned(con, uid, sid)
            if query.project and not con.execute("""SELECT 1 FROM lab_inputs l
                    JOIN turns t ON t.id=l.turn_id WHERE t.thread=?
                    AND json_extract(l.report,'$.mode')='kernel' LIMIT 1""", (sid,)).fetchone():
                raise HTTPException(400, "内核项目需要单独的实验对话。")
            con.execute("UPDATE threads SET updated_at=? WHERE id=?", (now,sid))
        tid = con.execute("""INSERT INTO turns(thread,question,answer,category,chapter,reply,created_at)
                            VALUES(?,?,?,?,?,?,?)""", (sid,query.question,json.dumps(answer,ensure_ascii=False),
                            query.category,query.chapter,query.reply,now)).lastrowid
        # Store the original prompt in turns.question once. Its code and trusted
        # simulation report commit with it, before any model request.
        if query.lab is not None or query.project:
            source = query.lab.source if query.lab else query._lab_result["files"][query.project.file]
            con.execute("INSERT INTO lab_inputs(turn_id,source,report) VALUES(?,?,?)",
                        (tid,source,json.dumps(query._lab_result,ensure_ascii=False)))
    return dict(session_id=sid,turn_id=tid)


@router.get("/lab")
def latest_lab(user=Depends(current)):
    with db() as con:
        row = con.execute("""SELECT t.thread AS session_id,l.source FROM lab_inputs l
            JOIN turns t ON t.id=l.turn_id JOIN threads s ON s.id=t.thread
            WHERE s.owner=? AND NOT s.hidden AND COALESCE(json_extract(l.report,'$.mode'),'')!='kernel'
            ORDER BY t.id DESC LIMIT 1""", (user["id"],)).fetchone()
        return dict(row) if row else {}


def pending_answer(text=""):
    # A process exit can leave this snapshot behind. Never treat it as a final answer.
    return dict(answer=text, generated=False, answer_source="incomplete", refs=[], incomplete=True)


def update_answer(uid, saved, answer):
    # The owner was authenticated at admission. Hiding a thread while streaming
    # must not discard the answer or reveal the thread again.
    with db() as con:
        updated = con.execute("""UPDATE turns SET answer=?
            WHERE id=? AND thread=? AND thread IN (SELECT id FROM threads WHERE owner=?)
            AND json_extract(answer,'$.incomplete')=1""",
            (json.dumps(answer, ensure_ascii=False), saved["turn_id"], saved["session_id"], uid))
        if updated.rowcount != 1:
            raise RuntimeError("问答记录更新失败")


@router.get("/sessions")
def history(search:str="", favorited:bool=False, cursor:int=0, user=Depends(current)):
    with db() as con:
        rows=con.execute("""SELECT * FROM threads t WHERE owner=? AND NOT hidden AND (?=0 OR favorited_at IS NOT NULL)
            AND (?='' OR instr(lower(title||' '||folder),lower(?)) OR EXISTS(
              SELECT 1 FROM turns WHERE thread=t.id AND instr(lower(question||' '||json_extract(answer,'$.answer')),lower(?))))
            ORDER BY favorited_at IS NULL,updated_at DESC,id DESC LIMIT 41 OFFSET ?""",
            (user["id"],favorited,search,search,search,max(0,cursor))).fetchall()
        return dict(items=[dict(r) for r in rows[:40]],has_more=len(rows)>40,next_cursor=str(cursor+40))


@router.get("/sessions/{sid}")
def messages(sid:int,user=Depends(current)):
    with db() as con:
        session=owned(con,user["id"],sid)
        rows=con.execute("SELECT * FROM turns WHERE thread=? ORDER BY id",(sid,))
        return dict(session=session,turns=[{**dict(r),"answer":json.loads(r["answer"])} for r in rows])


class Change(BaseModel):
    model_config=ConfigDict(extra="forbid")
    title: str | None = Field(default=None,max_length=80)
    folder: str | None = Field(default=None,max_length=64)
    favorite: bool | None = None
    hide: bool = False


@router.patch("/sessions/{sid}")
def update(sid:int, change:Change, user=Depends(current)):
    with db() as con:
        row=owned(con,user["id"],sid)
        if change.favorite is not None:
            row["favorited_at"]=timestamp() if change.favorite else None
        con.execute("UPDATE threads SET title=?,folder=?,favorited_at=?,hidden=? WHERE id=?",
                    ((change.title or '').strip() or row["title"], row["folder"] if change.folder is None else change.folder,
                     row["favorited_at"],change.hide,sid))
        return {} if change.hide else owned(con,user["id"],sid)


@router.post("/rate/{tid}")
def rate(tid:int, rating:int, user=Depends(current)):
    if rating not in range(1,6):
        raise HTTPException(400)
    with db() as con:
        if not con.execute("""UPDATE turns SET rating=? WHERE id=? AND thread IN
                           (SELECT id FROM threads WHERE owner=? AND NOT hidden)""",(rating,tid,user["id"])).rowcount:
            raise HTTPException(404)
        return dict(rating=rating)


# Hiding a conversation affects only the student's own history. Teacher views
# always restrict the owner role, including when resolving a single turn.
STUDENT_TURNS = """ FROM turns t JOIN threads s ON s.id=t.thread
    JOIN users u ON s.owner=u.id WHERE u.role='student' """
INCOMPLETE = "COALESCE(json_extract(t.answer,'$.incomplete'),0)"
NO_SOURCE = f"json_array_length(t.answer,'$.refs')=0 AND {INCOMPLETE}=0"
BEIJING = timezone(timedelta(hours=8))
Period = Literal["week", "month", "semester", "all"]


def review_bounds(period: Period):
    if period == "all":
        return ()
    today = datetime.now(BEIJING).replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "semester":
        # Match the growth panel: exclude the corresponding day six months ago.
        year, month = divmod(today.year * 12 + today.month - 7, 12)
        day = min(today.day, monthrange(year, month + 1)[1])
        start = today.replace(year=year, month=month + 1, day=day) + timedelta(days=1)
    else:
        start = today - timedelta(days=6 if period == "week" else 29)
    return tuple(d.astimezone(timezone.utc).isoformat()
                 for d in (start, today + timedelta(days=1)))


@router.get("/teacher/overview")
def overview(user=Depends(teacher)):
    start, end = review_bounds("week")
    with db() as con:
        row = con.execute("""SELECT count(DISTINCT u.id) AS students,
            count(*) FILTER (WHERE t.reply=0) AS questions,
            count(*) FILTER (WHERE t.reply=1) AS replies,
            count(*) FILTER (WHERE """ + NO_SOURCE + ") AS unmatched" + STUDENT_TURNS +
            " AND t.created_at>=? AND t.created_at<?", (start, end)).fetchone()
        return dict(row)


def rank_activity(items):
    # Adapt HelloBoss leaderboard_service's positive-count lists to the entire
    # class. Ties share a position, and filters never renumber the class.
    for item in items:
        item["total"] = item["questions"] + item["replies"]
        item["ranks"] = {}
    for metric in ("total", "questions", "replies", "days"):
        rows = [item for item in items if item[metric] > 0]
        rows.sort(key=lambda item: (-item[metric], item["name"]))
        previous = None
        for index, item in enumerate(rows, start=1):
            if item[metric] != previous:
                rank = index
                previous = item[metric]
            item["ranks"][metric] = rank


@router.get("/teacher/students")
def student_activity(period: Period = "semester", user=Depends(teacher)):
    bounds = review_bounds(period)
    # Keep the date filter on the join so students with zero activity remain visible.
    window = " AND t.created_at>=? AND t.created_at<?" if bounds else ""
    with db() as con:
        rows = con.execute(f"""SELECT u.id, u.name, max(t.created_at) AS last_at,
            count(DISTINCT date(substr(t.created_at,1,19),'+8 hours')) AS days,
            count(*) FILTER (WHERE t.reply=0) AS questions,
            count(*) FILTER (WHERE t.reply=1) AS replies,
            count(*) FILTER (WHERE {NO_SOURCE}) AS unmatched,
            count(*) FILTER (WHERE {INCOMPLETE}=1) AS incomplete
            FROM users u LEFT JOIN threads s ON s.owner=u.id
            LEFT JOIN turns t ON t.thread=s.id{window}
            WHERE u.role='student' GROUP BY u.id ORDER BY last_at DESC, u.name""", bounds)
        items = [dict(row) for row in rows]
    rank_activity(items)
    return {"items": items}


def unpack_turn(row):
    item = dict(row)
    if item.get("lab_report"):
        item["lab_report"] = json.loads(item["lab_report"])
    item["result"] = json.loads(item["result"])
    item["reply"] = bool(item["reply"])
    return item


@router.get("/teacher/answers")
def answers(search: str = Query("", max_length=120), before: int = Query(0, ge=0, le=2**53-1),
            kind: Literal["all", "questions", "replies", "unmatched", "incomplete", "lab"] = "all",
            recent: bool = False, compact: bool = False, user=Depends(teacher),
            period: Period | None = None,
            student_id: Annotated[int | None, Query(ge=1, le=2**53-1)] = None):
    fields = """u.name,t.id,t.question,t.created_at,t.chapter,t.reply,
                EXISTS(SELECT 1 FROM lab_inputs WHERE turn_id=t.id) AS lab"""
    if compact:
        fields += f",{INCOMPLETE} AS incomplete"
    else:
        fields += ",t.answer AS result"
    sql = "SELECT " + fields + STUDENT_TURNS
    args = []
    if before:
        sql += " AND t.id<?"
        args.append(before)
    if student_id is not None:
        sql += " AND u.id=?"
        args.append(student_id)
    bounds = review_bounds(period or ("week" if recent else "all"))
    if bounds:
        sql += " AND t.created_at>=? AND t.created_at<?"
        args.extend(bounds)
    if kind == "lab":
        sql += " AND EXISTS(SELECT 1 FROM lab_inputs WHERE turn_id=t.id)"
    elif kind == "unmatched":
        sql += " AND " + NO_SOURCE
    elif kind == "incomplete":
        sql += f" AND {INCOMPLETE}=1"
    elif kind != "all":
        sql += " AND t.reply=?"
        args.append(int(kind == "replies"))
    if search.strip():
        sql += """ AND (instr(lower(u.name),lower(?)) OR instr(lower(t.question),lower(?))
                   OR instr(lower(t.chapter),lower(?)) OR instr(lower(json_extract(t.answer,'$.answer')),lower(?))
                   OR instr(lower(json_extract(t.answer,'$.partial_answer')),lower(?)))"""
        args.extend([search.strip()] * 5)
    with db() as con:
        rows = con.execute(sql + " ORDER BY t.id DESC LIMIT 31", args).fetchall()
    items = [dict(r, reply=bool(r["reply"])) if compact else unpack_turn(r) for r in rows[:30]]
    return dict(items=items, more=len(rows)>30)


@router.get("/teacher/context/{turn_id}")
def context(turn_id: int, before: int = Query(0, ge=0, le=2**53-1),
            after: int = Query(0, ge=0, le=2**53-1), user=Depends(teacher)):
    if before and after or not 0 < turn_id < 2**53:
        raise HTTPException(400, "请指定有效的问答位置")
    with db() as con:
        origin = con.execute("SELECT t.thread,u.name,s.hidden" + STUDENT_TURNS +
                             " AND t.id=?", (turn_id,)).fetchone()
        if not origin:
            raise HTTPException(404, "未找到学生问答")
        sid = origin["thread"]
        sql = """SELECT id,question,created_at,chapter,reply,answer AS result,
                 l.source AS lab_source, l.report AS lab_report
                 FROM turns LEFT JOIN lab_inputs l ON l.turn_id=turns.id WHERE thread=? """
        if before:
            rows = con.execute(sql+"AND id<? ORDER BY id DESC LIMIT 16", (sid,before)).fetchall()
            return dict(items=[unpack_turn(r) for r in reversed(rows[:15])], older=len(rows)>15)
        if after:
            rows = con.execute(sql+"AND id>? ORDER BY id LIMIT 16", (sid,after)).fetchall()
            return dict(items=[unpack_turn(r) for r in rows[:15]], newer=len(rows)>15)
        earlier = con.execute(sql+"AND id<? ORDER BY id DESC LIMIT 9", (sid,turn_id)).fetchall()
        later = con.execute(sql+"AND id>=? ORDER BY id LIMIT 10", (sid,turn_id)).fetchall()
        rows = list(reversed(earlier[:8])) + later[:9]
        return dict(name=origin["name"], hidden=bool(origin["hidden"]),
                    items=[unpack_turn(r) for r in rows], older=len(earlier)>8, newer=len(later)>9)


if __name__ == "__main__":
    import getpass
    import sys
    if not sys.stdin.isatty():
        raise SystemExit("须在服务器的交互终端中创建教师账号")
    initialize()
    name=input("教师账号 ")
    password=getpass.getpass("密码（10 至 128 位） ")
    if password!=getpass.getpass("再次输入密码 "):
        raise SystemExit("两次密码不一致")
    try:
        create_user(Credentials(name=name,password=password),"teacher")
    except (ValueError, HTTPException):
        raise SystemExit("请检查账号是否重复、账号格式和密码长度") from None
    print("教师账号已创建")
