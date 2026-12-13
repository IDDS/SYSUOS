"""Remote integration checks against a short-lived loopback API. No paid calls."""
import asyncio
import json
import os
import resource
import secrets
import tempfile
import socket
import time
from datetime import datetime, timezone
from unittest.mock import patch

import httpx
import uvicorn

for key in ("MODEL_NAME", "MODEL_CHAT_URL", "MODEL_API_KEY", "MAX_RPM", "MAX_ACTIVE",
            "DEEPSEEK_API_KEY", "DEEPSEEK_MODEL", "COURSE_KEY_STDIN", "COURSE_PREVIEW_CONTROL"):
    os.environ.pop(key, None)
sandbox = tempfile.TemporaryDirectory()
os.environ["COURSE_DB"]=sandbox.name+"/course.sqlite3"
import app
import accounts
from chunking import build_text_chunks


async def check_review(c, sid, first, teacher_turn, second_student):
    # Create a long hidden thread in the temporary DB. No model calls or live data.
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2025, 1, 7, 15, 59, tzinfo=timezone.utc).astimezone(tz)

    thread = None
    ids = []
    for i in range(37):
        turn = accounts.save_turn(second_student, app.Query(question=f"并发示例{i}", reply=i%2==1,
                                  chapter="同步", session_id=thread), app.fallback([]))
        thread = turn["session_id"]
        ids.append(turn["turn_id"])
    with accounts.db() as con:
        con.execute("UPDATE threads SET hidden=1 WHERE id=?", (thread,))
        con.execute("UPDATE turns SET created_at=? WHERE thread=?", ("2024-12-31T15:59:59+00:00",thread))
        con.execute("UPDATE turns SET created_at=? WHERE id=?", ("2024-12-31T16:00:00+00:00",ids[1]))
        con.execute("UPDATE turns SET created_at=? WHERE id=?", ("2025-01-07T15:59:00+00:00",ids[2]))
        con.execute("UPDATE turns SET created_at=? WHERE id=?", ("2025-01-07T16:00:00+00:00",ids[3]))
        con.execute("UPDATE turns SET created_at=? WHERE id=?", ("2025-01-03T03:00:00+00:00",teacher_turn))
    with patch.object(accounts, "datetime", Clock):
        assert (await c.get("/api/teacher/overview")).json()==dict(students=1,questions=1,replies=1,unmatched=2)
        for kind, expected in (("questions",[ids[2]]),("replies",[ids[1]]),("unmatched",[ids[2],ids[1]])):
            page=(await c.get("/api/teacher/answers",params=dict(recent=True,kind=kind,search="同步",compact=True))).json()
            assert [r["id"] for r in page["items"]]==expected
            assert all("result" not in r for r in page["items"])
    page1=(await c.get("/api/teacher/answers?search=student2")).json()
    assert page1["more"] and len(page1["items"])==30
    page2=(await c.get("/api/teacher/answers",params=dict(search="student2",before=page1["items"][-1]["id"]))).json()
    assert not page2["more"] and [r["id"] for r in page1["items"]+page2["items"]]==ids[::-1]
    path="/api/teacher/context/"
    assert (await c.get(path+str(teacher_turn))).status_code==404
    assert (await c.get("/api/sessions/"+str(sid))).status_code==404
    assert len((await c.get(path+str(first))).json()["items"])==2
    path+=str(ids[18])
    main=(await c.get(path)).json()
    assert main["hidden"] and main["older"] and main["newer"]
    prev=(await c.get(path,params=dict(before=main["items"][0]["id"]))).json()
    more=(await c.get(path,params=dict(after=main["items"][-1]["id"]))).json()
    assert [r["id"] for r in prev["items"]+main["items"]+more["items"]]==ids
    assert (await c.get(path+"?before=2&after=1")).status_code==400
    print("Teacher review, scope, paging and Beijing calendar PASS")


async def check(url):
    chunks = build_text_chunks("【第1页】" + "分" * 1500 + "【第2页】页表")
    assert all(x.startswith("【第1页】") for x in chunks[:-1])
    assert chunks[-1] == "【第2页】\n页表"
    async with httpx.AsyncClient(base_url=url, trust_env=False, timeout=20,
                                 limits=httpx.Limits(max_connections=150)) as c:
        async def ask(q, **args):
            return await c.post("/api/ask", json={"question": q, **args})

        student=dict(name="student1",password=secrets.token_urlsafe(18))
        teacher=dict(name="teacher1",password=secrets.token_urlsafe(18))
        accounts.create_user(accounts.Credentials(**teacher),"teacher")
        assert (await c.get("/api/course")).status_code==401
        assert (await c.post("/api/books/search", json={"keyword":"死锁"})).status_code==401
        assert (await c.get("/api/books/section/invalid")).status_code==401
        assert (await c.get("/api/lectures/01a")).status_code == 401
        assert (await c.get("/api/papers/pdf/fast25")).status_code == 401
        assert (await c.post("/api/papers/search",json={})).status_code == 401
        for route in ("overview","context/1"):
            assert (await c.get("/api/teacher/"+route)).status_code==401
        bad=await c.post("/api/register",json={**student,"role":"teacher"})
        assert bad.status_code==422 and student["password"] not in bad.text
        assert (await c.post("/api/register",json=student)).json()["role"]=="student"
        material={"title":"补充阅读","body":"课堂演示独占条件和互斥的联系。"}
        assert (await c.post("/api/teacher/feed",json=material)).status_code==403
        assert (await c.get("/api/teacher/answers")).status_code==403
        for route in ("overview","context/1"):
            assert (await c.get("/api/teacher/"+route)).status_code==403
        first=(await ask("死锁")).json()
        sid=first["session_id"]
        second=await c.post("/api/chat",json={"session_id":sid,"question":"举例"})
        assert "[DONE:" in second.text
        path="/api/sessions/"+str(sid)
        await c.post("/api/logout",json={})
        assert (await c.get(path)).status_code==401
        second_student=(await c.post("/api/register",json=dict(name="student2",password=secrets.token_urlsafe(18)))).json()["id"]
        assert (await c.get(path)).status_code==404
        assert (await c.patch(path,json=dict(title="wrong"))).status_code==404
        assert (await ask("举例",session_id=sid)).status_code==404
        assert (await c.post("/api/chat",json=dict(question="举例",session_id=sid))).status_code==404
        assert (await c.post("/api/rate/"+str(first["turn_id"])+"?rating=4",json={})).status_code==404
        await c.post("/api/login",json=teacher)
        assert (await c.patch(path,json=dict(hide=True))).status_code==404
        assert (await c.post("/api/teacher/feed",json={**material,"body":"禁止发布成绩或试卷"})).status_code==400
        assert (await c.post("/api/teacher/feed",json=material)).status_code==200
        own=(await ask("教师提问")).json()
        teacher_turn=own["turn_id"]
        assert (await ask("继续",session_id=own["session_id"],before_turn_id=first["turn_id"])).status_code==404
        assert len((await c.get("/api/teacher/answers")).json()["items"])==2
        await check_review(c,sid,first["turn_id"],teacher_turn,second_student)
        await c.post("/api/login",json=student)
        assert len((await c.get(path)).json()["turns"])==2
        assert (await ask("互斥",category="教师补充")).json()["refs"]
        print("Account isolation, retention and teacher permissions PASS")
        info = (await c.get("/api/course")).json()
        assert not info["online"] and len(info["catalog"]["高校导读"]) >= 10
        assert info["reader"]
        if app.lectures:
            decks=info["lectures"]
            assert set(decks)==set(info["catalog"]["课件"]) and len(decks)==18
            assert len({v["code"] for v in decks.values()})==18
            assert (await c.get("/api/lectures/manifest.json")).status_code == 404
            assert (await c.get("/lectures/01a.pptx")).status_code == 404
            for title,deck in decks.items():
                async with c.stream("GET","/api/lectures/"+deck["code"],headers={"Range":"bytes=0-31"}) as resp:
                    assert resp.status_code in (200,206) and (await anext(resp.aiter_bytes())).startswith(b"PK")
                    assert "attachment" in resp.headers["content-disposition"]
                    assert resp.headers["cache-control"]=="private, no-store"
            print("Authenticated chapter downloads PASS",len(decks),sum(v["pages"] for v in decks.values()))
        if app.papers.docs:
            found = (await c.post("/api/papers/search",json={"q":"Agentix","volume":"nsdi26"})).json()
            doc = found["items"][0]
            title = doc["chapter"]
            assert title.startswith("Agentix:") and doc["related"]
            assert (await c.get("/api/papers/pdf/bad")).status_code == 404
            assert (await c.get("/proceedings/nsdi26.pdf")).status_code == 404
            assert (await c.get("/api/papers/page",params={"chapter":title,"page":doc["end"]+1})).status_code == 404
            assert (await ask("PDF 第 1 页",category="论文",chapter=title)).status_code == 400
            question = f"请解释 PDF 第 {doc['start']} 页的主要贡献"
            async def paper_reply(query, refs):
                assert len(refs)==1 and refs[0]["chapter"]==title
                prompt=json.loads(app.payload(query,refs,False)["messages"][-1]["content"])
                evidence=prompt["检索资料"]["[1]"]
                assert str(doc["start"]) in evidence[-3] and "Agentix" in evidence[-1]
                return "本页介绍了智能体服务引擎。[1]"
            with patch.multiple(app,ONLINE=True,generate=paper_reply):
                answer=(await ask(question,category="论文",chapter=title)).json()
            ref=answer["refs"][0]
            assert answer["generated"] and ref["page"]==doc["start"]
            assert ref["url"]==f"./api/papers/pdf/nsdi26#page={doc['start']}"
            async with c.stream("GET","/api/papers/pdf/nsdi26",headers={"Range":"bytes=0-31"}) as resp:
                assert resp.status_code in (200,206) and (await anext(resp.aiter_bytes())).startswith(b"%PDF")
            history=(await c.get(f"/api/sessions/{answer['session_id']}")).json()
            assert history["turns"][-1]["answer"]["refs"]==answer["refs"]
            assert app.retrieve(app.Query(question="Agentix 如何调度请求？"))[0]["chapter"]==title
            assert all(r["chapter"]==title for r in app.retrieve(app.Query(question="调度",category="论文",chapter=title)))
            if "eurosys26" in app.papers.volumes:
                editions = [d for d in app.papers.docs.values() if d["volume"]=="eurosys26"]
                first = next(d for d in editions if d["title"].startswith("Wayfinder:"))
                second = next(d for d in editions if d["title"].startswith("Squeezy:"))
                for item in (first,second):
                    key = item["chapter"]
                    page = (await c.get("/api/papers/page",params={"chapter":key,"page":1})).json()
                    source, version = page["source"], item["edition"]["version"]
                    assert item["title"].split(":")[0] in source["text"][:350]
                    assert source["url"] == f"./api/papers/pdf/arxiv-{version}#page=1"
                    assert app.papers.reading(key,"",0,True)["items"][0] == source
                    assert (await c.get("/api/papers/page",params={"chapter":key,"page":item["end"]+1})).status_code == 404
                    assert app.retrieve(app.Query(question=f"请解释 EuroSys 2026 的 arXiv {version}"))[0] == source
                    async def edition_reply(query, refs):
                        assert refs == [source]
                        msg = app.payload(query,refs,False)["messages"][-1]["content"]
                        assert version in msg and "预印本" in msg and "PDF 第 1 页" in msg
                        return "请对照预印本首页。[1]"
                    with patch.multiple(app,ONLINE=True,generate=edition_reply):
                        saved = (await ask("请分析 PDF 第 1 页",category="论文",chapter=key)).json()
                    turns = (await c.get(f"/api/sessions/{saved['session_id']}")).json()["turns"]
                    assert turns[-1]["answer"]["refs"] == [source]
                assert app.papers.lookup("EuroSys 2026 arXiv 2603.23425v10","","") == []
                assert app.papers.search(first["url"],browse=True) == [(first["chapter"],1,"")]
                assert (await c.get("/api/papers/pdf/eurosys26")).status_code == 404
                print("Independent first pages, versions, scope and saved citations PASS")
            print("Paper catalog, scope, PDF access, evidence and history PASS",len(app.papers.docs))
        assert set(info["books"]) == set(info["catalog"]["教材"])
        for key, book in info["books"].items():
            assert book["chunks"] > 0
            question = app.Query(question=f"《{book['title']}》的作者是谁？")
            refs = app.retrieve(question)
            assert refs[0]["chapter"] == key and refs[0]["file"] == "书目信息", key
            content = json.loads(app.payload(question, refs, True)["messages"][-1]["content"])
            assert book["authors"] in content["检索资料"]["[1]"][2]
            sample = app.library.documents[("教材", key)]
            assert len(sample) == book["chunks"] and all(r["page"] for r in sample)
            hits = app.library.search(sample[len(sample)//2]["text"][:80], key, "教材")
            assert hits and hits[0]["page"] and all(r["chapter"] == key for r in hits), key
        author_refs = app.library.search("Downey 写了哪些书？")
        assert {r["chapter"] for r in author_refs} == {"Think OS", "The Little Book of Semaphores"}
        print("Book metadata, body and model context PASS", len(info["books"]))
        groups = (await c.post("/api/books/search", json={"keyword":"缺页异常"})).json()["groups"]
        english = (await c.post("/api/books/search", json={"keyword":"page fault"})).json()["groups"]
        assert groups == english and len({g["chapter"] for g in groups}) == len(groups)
        chosen = [next(g["items"][0] for g in groups if g["chapter"].startswith(name)) for name in ("uCore", "MIT xv6")]
        ids = [row["passage_id"] for row in chosen]
        assert (await ask("解释缺页", passages=["invalid"])).status_code == 400
        assert (await ask("解释缺页", passages=ids, category="课件")).status_code == 400
        assert (await ask("解释缺页", passages=ids + ids[:1])).status_code == 422
        assert (await ask("解释缺页", passages=ids[:1]*2)).status_code == 400
        async def compare(query, refs):
            assert refs == chosen
            sent = json.loads(app.payload(query, refs, True)["messages"][-1]["content"])["检索资料"]
            assert [item[-1] for item in sent.values()] == [row["text"] for row in chosen]
            return "两段都介绍了缺页处理。[1] [2]"
        with patch.multiple(app, ONLINE=True, generate=compare):
            answer = (await ask("对照解释缺页", passages=ids)).json()
            assert answer["refs"] == chosen and answer["generated"]
            turn = (await c.get("/api/sessions/"+str(answer["session_id"]))).json()["turns"][0]
            assert turn["answer"]["refs"] == chosen
        print("Cross-book search and selected sources PASS")
        section_id = chosen[0]["section_id"]
        whole = (await c.get("/api/books/section/"+section_id)).json()
        assert (await c.get("/api/books/section/invalid")).status_code == 404
        assert whole["passage_id"] == section_id and whole["file"] == chosen[0]["file"]
        assert len(whole["text"]) > len(chosen[0]["text"])
        assert all(app.excerpt(r)["text"] in whole["text"] for r in app.library.documents[("教材",whole["chapter"])]
                   if r["file"] == whole["file"])
        pdf = next(g for g in groups if g["chapter"].startswith("MIT xv6"))
        pdf_id = next(r["section_id"] for r in pdf["items"] if "section_id" in r)
        section = (await c.get("/api/books/section/"+pdf_id)).json()
        assert section["text"].startswith("5.1 Lazy allocation") and "5.2 " not in section["text"]
        chosen = [whole, section]
        with patch.multiple(app, ONLINE=True, generate=compare):
            answer = (await ask("对照精读",passages=[section_id,pdf_id])).json()
            assert answer["refs"] == chosen
        for text, limit in [("死锁",8),("举例解释死锁的发生过程",12),("比较进程和线程的区别",16),
                            ("综合分析虚拟内存、文件系统与调度",20),("你好",0)]:
            assert len(app.library.search(text)) == limit
        print("Whole sections and adaptive retrieval PASS")
        for group, docs in info["catalog"].items():
            for chapter in docs:
                params = dict(category=group, chapter=chapter, featured=True)
                r = await c.get("/api/reading", params=params)
                assert r.headers["cache-control"] == "private, no-store"
                assert r.json()["items"][0]["text"], chapter
        params = dict(category="课件", chapter="第 8 章 · 死锁")
        found = (await c.get("/api/reading", params=dict(params, q="死 锁"))).json()
        assert found["total"] > 6 and len(found["items"]) == 6
        more = (await c.get("/api/reading", params=dict(params, offset=6))).json()
        assert more["items"][0]["page"] == 7
        assert (await c.get("/api/reading", params=dict(params, chapter="../app.py"))).status_code == 404
        assert (await c.get("/api/reading", params=dict(params, offset=-1))).status_code == 422
        print("Indexed chunks", info["chunks"])
        assert "app" in (await c.get("/")).text
        for path in ["/pages.json", "/app.py", "/sources.txt", "/.env"]:
            assert (await c.get(path)).status_code == 404
        assert (await ask(" ")).status_code == 400
        assert (await ask("问" * 9999+"😀")).status_code == 200
        assert (await ask("问" * 10001)).status_code == 422
        assert (await ask("进程", category="教师专用")).status_code == 400
        assert (await ask("进程", category="教材", chapter="其他")).status_code == 400
        for scope, text in [("教材","死锁"),("高校导读","轮转调度"),("课件","缺页"),
                            ("题库","进程"),("辅助材料","操作系统")]:
            answer = (await ask(text, category=scope)).json()
            assert answer["refs"] and all(r["category"] == scope for r in answer["refs"]), scope
            print(scope, answer["refs"][0]["chapter"], answer["refs"][0]["page"])
        assert (await ask("死锁有哪些必要条件")).json()["refs"][0]["chapter"].startswith("第 8 章")
        topic = "死锁的四个必要条件是什么？"
        local = (await ask(topic, **params)).json()
        assert not local["generated"] and "循环等待" in local["answer"] and "课程知识点讲解" in local["answer"]
        assert "不可抢占" not in (await ask(topic, category="教师补充")).json()["answer"]
        assert "课程知识点讲解" not in (await ask("虚拟内存", **params)).json()["answer"]
        stream = await c.post("/api/chat", json=dict(question=topic, **params))
        saved = json.loads(stream.text.splitlines()[0][6:])["result"]
        assert saved["answer"] == local["answer"]
        history = (await c.get("/api/sessions/"+str(saved["session_id"]))).json()
        assert history["turns"][-1]["answer"]["answer"] == local["answer"]
        print("Local teaching notes, scope and history PASS")
        questions = ["缺页一定要读磁盘吗", "轮转调度如何计算等待时间", "如何区分死锁和饥饿", "进程和线程有哪些区别"]
        app.recent.clear()
        start = time.perf_counter()
        results = await asyncio.gather(*(ask(q) for q in questions * 30))
        assert all(r.status_code == 200 and r.json()["refs"] for r in results)
        print("120 simultaneous loopback retrieval requests (s)", round(time.perf_counter()-start, 3))
        print("API + load generator peak RSS KiB", resource.getrusage(0).ru_maxrss)
        app.recent.clear()
        current = peak = 0

        async def simulated(query, refs):
            nonlocal current, peak
            current += 1
            peak = max(peak, current)
            await asyncio.sleep(0.2)
            current -= 1
            return "模拟回答 [1]"

        with patch.object(app, "ONLINE", True), patch.object(app, "generate", simulated):
            batch = await asyncio.gather(*(ask(q) for q in questions * 30))
            assert all(r.status_code == 200 and r.json()["generated"] for r in batch)
            print("120 simulated model requests, peak active", peak)
            assert 1 <= peak <= 40
        with patch.object(app, "ONLINE", True), patch.object(app, "generate", side_effect=TimeoutError()):
            assert not (await ask("死锁")).json()["generated"]
        with patch.object(app, "MAX_RPM", 1):
            assert (await ask("死锁")).status_code == 429
        print("PASS")
        return teacher


async def main():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app.app, log_level="warning", access_log=False,
                                          limit_concurrency=220))
    task = asyncio.create_task(server.serve(sockets=[sock]))
    try:
        while not server.started:
            if task.done():
                await task
                raise RuntimeError("API startup failed")
            await asyncio.sleep(.02)
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        teacher=await check(url)
        if os.getenv("CHECK_UI"):
            # Keep load-test traffic out of the classroom shown in the UI checks.
            accounts.DB = accounts.DB.with_name("ui.sqlite3")
            accounts.sessions.clear()
            accounts.attempts.clear()
            accounts.initialize()
            accounts.create_user(accounts.Credentials(**teacher), "teacher")
            app.library = app.load_library()

            async def demo(query, refs):
                if query.question=="停止测试":
                    yield None
                    await asyncio.sleep(2)
                if query.question=="进程创建时，父子进程怎样共享物理页？":
                    yield None
                    await asyncio.sleep(1.5)
                    yield "在采用写时复制的系统中，父子进程可以先共享物理页。\n\n"
                    await asyncio.sleep(.6)
                    yield "### 从页表看写时复制\n创建子进程时，内核会为它建立自己的地址空间。私有可写页可以暂时共享，两边的页表项都受写保护。\n\n"
                    yield "### 第一次写入\n当子进程尝试写入时，处理器触发写保护异常。内核检查页面能否复用。如果仍然需要共享原页，就分配新页并复制内容，再更新映射。\n\n"
                    yield "### 对照教学内核\n在本课选用的 xv6 版本中，`uvmcopy` 会复制已经映射的用户页。可以比较这一做法和 Linux 的 `do_wp_page`。\n\n"
                    yield "### 想一想\n如果子进程立刻调用 exec，原先的用户地址空间会发生什么变化？"
                elif query.question=="文件系统":
                    yield "**文件系统**负责组织、存储和访问文件。"
                elif query.reply:
                    yield "你列出了死锁的四个必要条件。试着想一想，按统一顺序加锁会破坏哪个条件？"
                elif query.question=="为什么？":
                    yield "在循环等待中，每个进程都在等待下一个进程持有的资源。"
                else:
                    yield "四个必要条件是互斥、占有并等待、不可抢占和**循环等待**。"
                if refs:
                    yield "[1]"
            app.recent.clear()
            with patch.multiple(app, ONLINE=True, URL=app.DEEPSEEK_URL, MODEL=app.DEEPSEEK_MODEL, stream_tokens=demo):
                proc=await asyncio.create_subprocess_exec("node","course-browser.cjs",url,stdin=asyncio.subprocess.PIPE)
                await proc.communicate(teacher["password"].encode())
                assert proc.returncode==0
    finally:
        server.should_exit = True
        await task


if __name__ == "__main__":
    asyncio.run(main())
