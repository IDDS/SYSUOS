"""Offline provider protocol tests on the remote build host."""
import asyncio
import json
import os
from unittest.mock import patch

import httpx

for name in ("MODEL_NAME", "MODEL_API_KEY", "MODEL_CHAT_URL", "DEEPSEEK_API_KEY", "DEEPSEEK_MODEL", "COURSE_KEY_STDIN", "COURSE_PREVIEW_CONTROL"):
    os.environ.pop(name, None)
import tempfile
import secrets
sandbox=tempfile.TemporaryDirectory()
os.environ["COURSE_DB"]=sandbox.name+"/course.sqlite3"
import app


async def main():
    status = 200
    effort = "low"
    messages = []
    long_answer = "循环等待是死锁的必要条件之一。" * 1000 + "死锁[1]"
    def reply(request):
        body = json.loads(request.content)
        assert request.url == app.DEEPSEEK_URL and body["stream"]
        assert body["model"] == ("deepseek-flash" if effort == "low" else "deepseek-v4-pro")
        assert body["max_tokens"] == 393216
        assert body["thinking"]["type"] == "enabled" and body["reasoning_effort"] == effort
        assert "450 字内" not in body["messages"][0]["content"]
        messages[:] = body["messages"]
        if status == "timeout":
            raise httpx.ReadTimeout("upstream details hidden")
        if status == "truncated":
            return httpx.Response(200,text='data: {"choices":[{"delta":{"content":"片段"}}]}\n\n')
        if status != 200:
            return httpx.Response(status, text="upstream details hidden")
        return httpx.Response(200, text=(
            app.event(choices=[{"delta":{"reasoning_content":"hidden-test-marker"}}]) * (2 if effort=="low" else 0) +
            app.event(choices=[{"delta":{"content":long_answer}}]) + "data: [DONE]\n\n"))

    async with app.lifespan(app.app), httpx.AsyncClient(transport=httpx.MockTransport(reply)) as mock:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app.app), base_url="http://test") as c:
            await c.post("/api/register",json=dict(name="offline",password=secrets.token_urlsafe(18)))
            with patch.multiple(app, ONLINE=True, MODEL=app.DEEPSEEK_MODEL, URL=app.DEEPSEEK_URL, client=mock):
                history = [{"question":"解释死锁","answer":"循环等待"}]
                for status, expected in [(200,"死锁[1]"),(401,"认证失败"),(402,"余额不足"),(429,"繁忙"),(500,"暂时"),
                                         ("timeout","超时"),("truncated","暂时")]:
                    r = await c.post("/api/chat",json={"question":"为什么？","history":history})
                    assert messages[2]["role"] == "assistant"
                    assert expected in r.text and "[DONE:1]" in r.text and "upstream details hidden" not in r.text
                    assert "第 8 章" in r.text
                    final = json.loads(next(line[6:] for line in r.text.splitlines() if line.startswith('data: {"result"')))["result"]
                    if status == 200:
                        assert r.text.count('"stage": "thinking"') == 1
                        saved = await c.get("/api/sessions/" + str(final["session_id"]))
                        assert "hidden-test-marker" not in r.text + saved.text
                        assert saved.json()["turns"][0]["answer"]["answer"] == final["answer"] == long_answer
                    else:
                        assert not final["generated"] and "课程知识点讲解" in final["answer"]
                status = 402
                with patch.object(app.os_lab, "CODEX", False):
                    lab = await c.post("/api/chat", json={"question":"解释启动过程",
                                       "project":{"version":0,"file":"main.c"}})
                    assert "DeepSeek" in lab.text and "余额不足" in lab.text and "提问与代码已保存" in lab.text
                    assert "upstream details hidden" not in lab.text and '"incomplete": true' in lab.text
                status, effort = 200, "high"
                request = dict(question="为什么？",history=history,reasoning_effort=effort)
                direct = await c.post("/api/chat",json=request)
                assert long_answer in direct.text and '"stage"' not in direct.text
                assert (await c.post("/api/chat",json=dict(request,reasoning_effort="none"))).status_code == 422
                assert (await c.post("/api/chat",json={"question":"为什么？","history":history*21})).status_code == 422
                sid = None
                for i in range(22):
                    request = dict(question=f"死锁条件-{i:02}",session_id=sid,reasoning_effort=effort)
                    r = await c.post("/api/chat",json=request)
                    final = json.loads(next(line[6:] for line in r.text.splitlines() if line.startswith('data: {"result"')))["result"]
                    sid = final["session_id"]
                    if i == 20:
                        assert len(messages) == 42 and messages[1]["content"]=="死锁条件-00"
                assert len(messages) == 43 and "死锁条件-00" in messages[1]["content"]
                assert "死锁条件-01" not in messages[1]["content"] and messages[2]["content"]=="死锁条件-01"
                assert messages[-2]["content"] == long_answer
                assert "中间内容因上下文预算省略" in messages[3]["content"]
                assert sum(len(m["content"]) for m in messages[2:-1]) <= 96000
                assert "hidden-test-marker" not in str(messages)
                await c.post("/api/chat",json=dict(request,before_turn_id=final["turn_id"],history=history))
                assert messages[-3]["content"]=="死锁条件-20" and "解释死锁" not in str(messages)
                await c.post("/api/chat",json=dict(request,category="课件"))
                assert len(messages)==2
    print("DeepSeek stream, context and error fallback PASS")

asyncio.run(main())
