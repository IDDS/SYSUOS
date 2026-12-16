"""Run in an isolated course checkout. No external model calls or student database."""
import asyncio
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI, HTTPException
import httpx


async def check_runner(lab, starter):
    with lab.accounts.db() as db:
        before = db.execute("SELECT COUNT(*) FROM lab_runs").fetchone()[0]
    quota = list(lab.starts)
    entered, release = asyncio.Event(), asyncio.Event()
    stream = [{"stage":"compiling"},{"stage":"booting"},{"serial":"Hello, "},
              {"serial":"MyOS!\n"},{"done":"exited"}]
    calls = []

    async def transport(*args, **kwargs):
        assert args[-1] == "sysuos-run"
        entered.set()
        await release.wait()
        reader = asyncio.StreamReader()
        reader.feed_data("".join(lab.message(**e) for e in reply).encode())
        reader.feed_eof()
        writer = SimpleNamespace(write=lambda data: calls.append(json.loads(data)),
                                 drain=AsyncMock(), close=lambda: None)
        return SimpleNamespace(stdin=writer,stdout=reader,returncode=0,wait=AsyncMock(return_value=0))

    with patch.object(asyncio,"create_subprocess_exec",transport), patch.multiple(
            lab, ENABLED=False, WORKER="", _probe=None, _verified_until=0, _retry_at=0):
        assert await lab.ensure_runner()=="unconfigured" and not entered.is_set()
        lab.ENABLED=True
        reply=stream
        first=asyncio.create_task(lab.ensure_runner())
        await asyncio.wait_for(entered.wait(),2)
        others=asyncio.gather(*(lab.ensure_runner() for _ in range(99)))
        first.cancel()
        await asyncio.gather(first,return_exceptions=True)
        release.set()
        assert await others == ["ready"]*99 and calls==[starter]
        for reply in (stream[1:],stream[:2]+stream[3:],stream[:-1]+[{"done":"boot_error"}]):
            lab._verified_until=lab._retry_at=0
            assert await lab.ensure_runner()=="failed"
            count=len(calls)
            assert await lab.ensure_runner()=="failed" and len(calls)==count
            try:
                lab.admit(2,1)
            except HTTPException as exc:
                assert exc.status_code==503
            else:
                raise AssertionError("failed check allowed a run")
        reply=stream
        lab._retry_at=0
        assert await lab.ensure_runner()=="ready" and calls==[starter]*5
        assert list(lab.starts)==quota and not lab.pending
    with lab.accounts.db() as db:
        assert db.execute("SELECT COUNT(*) FROM lab_runs").fetchone()[0]==before
    print("PASS: shared boot check, cancellation, stage/serial/exit, recovery, no history or quota")


async def check(tmp):
    os.environ["COURSE_DB"] = str(Path(tmp).resolve() / "test.sqlite3")
    import accounts
    import os_lab as lab
    from kernel_project import START
    if not __debug__ or accounts.DB.resolve() != Path(os.environ["COURSE_DB"]):
        raise RuntimeError("需要隔离的临时数据库和启用断言的 Python。")
    accounts.initialize()
    lab.initialize()
    app = FastAPI()
    app.include_router(lab.router)
    url = "/api/lab/projects/kernel"
    sessions = {}
    with accounts.db() as db:
        for uid in range(1, 101):
            user = dict(id=uid, name=f"mock{uid}", role="student")
            db.execute("INSERT INTO users VALUES(?,?,?,?,?)",
                       (uid, user["name"], os.urandom(16), os.urandom(32), user["role"]))
            sid = secrets.token_urlsafe(32)
            accounts.sessions[sid] = user, time.monotonic() + 120
            sessions[uid] = {"cookie": f"{accounts.COOKIE}={sid}"}

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as c:
        assert (await c.get(url)).status_code == 401
        assert (await c.post("/api/lab/runner/check",json={})).status_code == 401
        async def write(uid):
            files = {**START,"uart.h":f"/* {uid} */"}
            saved = await c.put(url, headers=sessions[uid], json=dict(version=0, files=files))
            assert saved.status_code == 200 and saved.json()["version"] == 1
        await asyncio.gather(*(write(uid) for uid in sessions))
        # Force schema reload; every request uses a fresh SQLite connection.
        lab.initialize()
        for uid, headers in sessions.items():
            row = (await c.get(url+"/1", headers=headers)).json()
            assert row["files"]["uart.h"] == f"/* {uid} */"
        first = sessions[1]
        body = dict(version=1,files=START)
        results = await asyncio.gather(*(c.put(url,headers=first,json=body) for _ in range(2)))
        assert sorted(r.status_code for r in results) == [200,409]
        assert (await c.get(url+"/2",headers=sessions[2])).status_code == 404
        assert (await c.put(url,headers=first,json={**body,"owner":2})).status_code == 422
        for extra in ({"dir/test.c":""},{"big.h":"x"*24001},{"a.h":"字"*23000}):
            res = await c.put(url,headers=first,json=dict(version=2,files={**START,**extra}))
            assert res.status_code == 400
        for v in range(2,23):
            saved = await c.put(url,headers=first,json=dict(version=v,files={**START,"x.h":str(v)}))
            assert saved.status_code == 200
        assert len(saved.json()["versions"]) == 20
        assert (await c.get(url+"/1",headers=first)).status_code == 404
        for n in range(12):
            rid = lab.record_run(1,2,START,"exited",str(n))
        assert (await c.get(f"/api/lab/runs/{rid}", headers=sessions[2])).status_code == 404
        assert (await c.get(f"/api/lab/runs/{rid}", headers=first)).json()["output"] == "11"
        assert len((await c.get(url,headers=first)).json()["runs"]) == 10
        v = saved.json()["version"]
        target = lab.record_run(1,v,START,"build_error","first")
        lab.record_run(1,v,START,"exited","second")
        selection = lab.Selection(version=v,file="main.c",run_id=target)
        assert lab.context(1,selection)["run"]["output"] == "first"
        for bad in (rid, lab.record_run(2,v,START,"build_error","other")):
            try:
                lab.context(1,lab.Selection(version=v,file="main.c",run_id=bad))
            except HTTPException as exc:
                assert exc.status_code == 409
            else:
                raise AssertionError("mismatched run")
    valid = "```c file=main.c\nvoid kernel_main(void) {}\n```\n"
    assert set(lab.proposal(valid+"```c file=uart.h\nvoid puts_uart(void);\n```", START)) == {"main.c","uart.h"}
    assert not lab.proposal("```c\nint x;\n```", START)
    for block in (valid, "```c\nint x;\n```", "```c file=uart.c\nint x;", "```c file=../uart.c\nint x;\n```"):
        try:
            lab.proposal(valid+block, START)
        except ValueError:
            pass
        else:
            raise AssertionError("unsafe partial proposal")
    print("PASS: project edits and run ownership/version")
    print("PASS: 100 accounts, isolated files and runs, conflict, input bounds, version retention")

    with patch.object(lab,"ENABLED",False):
        try:
            lab.admit(2,1)
        except HTTPException as exc:
            assert exc.status_code == 503
        else:
            raise AssertionError("offline execution must be denied")
    with patch.object(lab,"starts",lab.deque()):
        streams = [lab.events(uid,1,START) for uid in sessions]
        try:
            for stream in streams:
                assert json.loads(await anext(stream))["stage"] == "queued"
            for uid in (1,101):
                assert json.loads(await anext(lab.events(uid,1,START)))["done"] == "busy"
        finally:
            for stream in streams:
                await stream.aclose()
        assert not lab.pending
    print("PASS: offline deny, bounded queue, duplicate request and cancellation")
    await check_runner(lab,START)
    if "--worker" in sys.argv:
        state=await lab.ensure_runner()
        assert state=="ready", state
        print("PASS: worker compiled and booted the trusted starter")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(check(tmp))
