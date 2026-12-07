"""第 4 项：FastAPI 后端

和 chat_loop_sdk.py 的区别：
  命令行版  → 只有你能在终端里聊
  后端版    → 变成一个 HTTP 接口，浏览器、App、其他程序都能调

启动方式：
  uvicorn main:app --reload
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from openai import OpenAI

load_dotenv()
KEY = os.getenv("DEEPSEEK_API_KEY")

# index.html 就放在 main.py 旁边，用绝对路径找它，
# 这样不管你在哪个目录启动服务都能找到文件
BASE_DIR = Path(__file__).resolve().parent

if not KEY or KEY.startswith("<"):
    print("错误：.env 里还没填 DEEPSEEK_API_KEY")
    raise SystemExit(1)

client = OpenAI(api_key=KEY, base_url="https://api.deepseek.com")

# app 就是这个后端服务本身，下面用装饰器往上挂接口
app = FastAPI(title="AI 对话后端")

# 允许浏览器跨域访问（本地开发先全放开，正式上线要改成指定域名）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    """规定请求体格式：必须带 question 字段，且是字符串"""
    question: str
    session_id: str = "default"      # 不传就用默认会话


class ResetRequest(BaseModel):
    """清空会话只需要 session_id，不该强制传 question"""
    session_id: str = "default"


# ============ 会话存储：让后端记住上下文 ============
# key = 会话编号，value = 这个会话的完整 messages 列表
# 注意：存在内存里，后端一重启就全丢（生产环境要用数据库或 Redis）
SESSIONS = {}

SYSTEM_PROMPT = {"role": "system", "content": "你是一个简洁的编程助手，回答尽量简短。"}

# 最多保留最近多少条消息（不含 system）。太大 → 费用涨、变慢；太小 → AI 忘得快
MAX_HISTORY = 20


def get_history(session_id):
    """拿到某个会话的历史；第一次来就新建一个"""
    if session_id not in SESSIONS:
        SESSIONS[session_id] = [SYSTEM_PROMPT]
    return SESSIONS[session_id]


@app.get("/")
def index():
    """首页：直接把 index.html 这个网页文件返回给浏览器。

    以前你是「双击 index.html」打开网页；现在容器里没有桌面，
    所以由后端把这个文件发给浏览器，你只要访问网址就行。
    """
    return FileResponse(BASE_DIR / "index.html")


@app.get("/health")
def health():
    """健康检查：返回 JSON，说明服务活着"""
    return {"status": "ok", "message": "后端已启动，接口在 /chat", "version": "v3"}


@app.get("/info")
def info():
    """服务信息：返回当前版本和已存在的会话数"""
    return {
        "service": "ai-chat-assistant",
        "version": "v3",
        "sessions": len(SESSIONS),
        "max_history": MAX_HISTORY,
    }


@app.post("/chat")
def chat(req: ChatRequest):
    """核心接口：收一个 question，调 DeepSeek，返回 answer（带上下文记忆）"""
    history = get_history(req.session_id)

    # ① 把用户这句话先记进历史
    history.append({"role": "user", "content": req.question})

    try:
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=history,          # ② 关键：发的是「完整历史」而不是单条
            timeout=60,
        )
    except Exception as e:
        history.pop()                 # 失败就把这轮弹出去，别污染上下文
        # 出错也返回 200，把错误信息放进 error 字段，方便前端展示
        return {"error": type(e).__name__ + ": " + str(e)}

    answer = resp.choices[0].message.content

    # ③ 把 AI 的回答也记进历史，下一轮它就能看到了
    history.append({"role": "assistant", "content": answer})

    # ④ 历史太长就砍掉最早的（system 永远保留）
    if len(history) > MAX_HISTORY + 1:
        keep = history[-MAX_HISTORY:]
        SESSIONS[req.session_id] = [SYSTEM_PROMPT] + keep

    return {"answer": answer, "turns": len(SESSIONS[req.session_id]) - 1}


@app.post("/reset")
def reset(req: ResetRequest):
    """清空某个会话的历史，相当于「开始新对话」"""
    SESSIONS[req.session_id] = [SYSTEM_PROMPT]
    return {"status": "cleared", "session_id": req.session_id}

