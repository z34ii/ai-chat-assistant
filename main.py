"""AI 对话助手后端：FastAPI 服务，管理多轮会话并调用 DeepSeek。

启动：python -m uvicorn main:app --reload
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

# 用绝对路径定位同目录下的 index.html，避免受启动目录影响
BASE_DIR = Path(__file__).resolve().parent

if not KEY or KEY.startswith("<"):
    print("错误：.env 里还没填 DEEPSEEK_API_KEY")
    raise SystemExit(1)

client = OpenAI(api_key=KEY, base_url="https://api.deepseek.com")

app = FastAPI(title="AI 对话后端")

# 本地开发放开跨域；上线前需改为指定域名
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    question: str
    session_id: str = "default"


class ResetRequest(BaseModel):
    """清空会话只需 session_id，不要求 question"""

    session_id: str = "default"


# 会话上下文：key 为 session_id，value 为该会话的完整 messages 列表。
# 仅存内存，服务重启即丢失；生产环境应换成 Redis 或数据库。
SESSIONS = {}

SYSTEM_PROMPT = {"role": "system", "content": "你是一个简洁的编程助手，回答尽量简短。"}

# 历史上限（不含 system）：过大则费用和延迟上涨，过小则模型遗忘较早内容
MAX_HISTORY = 20


def get_history(session_id):
    """取出指定会话的历史，不存在则初始化"""
    if session_id not in SESSIONS:
        SESSIONS[session_id] = [SYSTEM_PROMPT]
    return SESSIONS[session_id]


@app.get("/")
def index():
    """返回前端页面"""
    return FileResponse(BASE_DIR / "index.html")


@app.get("/health")
def health():
    """健康检查"""
    return {"status": "ok", "message": "后端已启动，接口在 /chat", "version": "v3"}


@app.get("/info")
def info():
    """返回服务版本、当前会话数与历史上限"""
    return {
        "service": "ai-chat-assistant",
        "version": "v3",
        "sessions": len(SESSIONS),
        "max_history": MAX_HISTORY,
    }


@app.post("/chat")
def chat(req: ChatRequest):
    """提问：追加用户消息、调用模型、记录回复，返回 {answer, turns}"""
    history = get_history(req.session_id)
    history.append({"role": "user", "content": req.question})

    try:
        # 模型无状态，必须每次发送完整历史才能保留上下文
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=history,
            timeout=60,
        )
    except Exception as e:
        history.pop()  # 调用失败则撤回本轮提问，避免污染上下文
        # 仍返回 200，把错误放进 error 字段便于前端展示
        return {"error": type(e).__name__ + ": " + str(e)}

    answer = resp.choices[0].message.content
    history.append({"role": "assistant", "content": answer})

    # 超出上限则丢弃最早的消息，system 始终保留
    if len(history) > MAX_HISTORY + 1:
        SESSIONS[req.session_id] = [SYSTEM_PROMPT] + history[-MAX_HISTORY:]

    return {"answer": answer, "turns": len(SESSIONS[req.session_id]) - 1}


@app.post("/reset")
def reset(req: ResetRequest):
    """清空指定会话的历史"""
    SESSIONS[req.session_id] = [SYSTEM_PROMPT]
    return {"status": "cleared", "session_id": req.session_id}
