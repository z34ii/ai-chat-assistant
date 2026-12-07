"""多轮对话（命令行）：OpenAI SDK 调用方式。

与 chat_loop.py 的区别仅在调用方式：requests 需手动拼 URL、请求头和 JSON，
SDK 由内部处理；两者发出的 HTTP 请求相同。
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
KEY = os.getenv("DEEPSEEK_API_KEY")

if not KEY or KEY.startswith("<"):
    print("错误：.env 里还没填 DEEPSEEK_API_KEY")
    raise SystemExit(1)

# base_url 只需域名，SDK 自动补全 /chat/completions
client = OpenAI(
    api_key=KEY,
    base_url="https://api.deepseek.com",
)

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
        resp = client.chat.completions.create(
            model="deepseek-flash",
            messages=messages,
            timeout=60,
            stream=False,
            reasoning_effort="high",
            extra_body={"thinking": {"type": "enabled"}},
        )
    except Exception as e:
        print("请求失败：", type(e).__name__, "-", e, "\n")
        messages.pop()  # 失败的这轮不留进历史
        continue

    answer = resp.choices[0].message.content
    messages.append({"role": "assistant", "content": answer})
    print("AI：", answer, "\n")
