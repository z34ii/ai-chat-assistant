import os
import requests
from dotenv import load_dotenv

load_dotenv()
KEY = os.getenv("DEEPSEEK_API_KEY")

if not KEY or KEY.startswith("<"):
    print("错误：.env 里还没填 DEEPSEEK_API_KEY")
    raise SystemExit(1)

URL = "https://api.deepseek.com/chat/completions"
HEADERS = {
    "Authorization": "Bearer " + KEY,
    "Content-Type": "application/json",
}

# 用列表保存上下文，每轮都把完整历史发过去
messages = [
    {"role": "system", "content": "你是一个简洁的编程助手，回答尽量简短。"}
]

print("多轮对话已启动，输入 q 退出。\n")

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
        resp = requests.post(
            URL,
            headers=HEADERS,
            json={"model": "deepseek-chat", "messages": messages},
            timeout=60,
        )
    except requests.exceptions.RequestException as e:
        print("网络异常：", e, "\n")
        messages.pop()  # 失败的这轮不要留在历史里
        continue

    if resp.status_code != 200:
        print("请求失败，状态码：", resp.status_code)
        print("返回内容：", resp.text, "\n")
        messages.pop()
        continue

    answer = resp.json()["choices"][0]["message"]["content"]
    messages.append({"role": "assistant", "content": answer})
    print("AI：", answer, "\n")
