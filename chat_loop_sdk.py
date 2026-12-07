"""多轮对话 —— OpenAI SDK 版本

和 chat_loop.py 功能完全一样，区别只在调用方式：
  chat_loop.py   → requests.post()，手动拼 URL、请求头、JSON
  本文件         → client.chat.completions.create()，SDK 内部替你做这些

底层发出的 HTTP 请求是同一个：POST https://api.deepseek.com/chat/completions
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
KEY = os.getenv("DEEPSEEK_API_KEY")

if not KEY or KEY.startswith("<"):
    print("错误：.env 里还没填 DEEPSEEK_API_KEY")
    raise SystemExit(1)

# base_url 只写域名，SDK 会自动补上 /chat/completions
client = OpenAI(
    api_key=KEY,
    base_url="https://api.deepseek.com",
)

# 上下文列表，和 chat_loop.py 完全一样
messages = [
    {"role": "system", "content": "你是一个简洁的编程助手，回答尽量简短。"}
]

print("多轮对话已启动（SDK 版），输入 q 退出。\n")

while True:
    try:
        question = input("你：").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n已退出。")
        break

    if not question:
        continue
    if question.lower() in ("q", "quit", "exit"):
        print("已退出。")
        break

    messages.append({"role": "user", "content": question})

    try:
        # SDK 内部会：拼 URL、加认证头、序列化 JSON、发 POST、超时控制
        resp = client.chat.completions.create(
            model="deepseek-flash",
            messages=messages,
            timeout=60,
            stream=False,
            reasoning_effort="high",
            extra_body={"thinking": {"type": "enabled"}},
        )
    except Exception as e:
        # SDK 抛的是它自己封装好的异常类型，这里统一兜住
        print("请求失败：", type(e).__name__, "-", e, "\n")
        messages.pop()  # 失败的这轮不留进历史
        continue

    # 用点号取值：SDK 已把 JSON 转成了 Python 对象
    answer = resp.choices[0].message.content
    messages.append({"role": "assistant", "content": answer})
    print("AI：", answer, "\n")
