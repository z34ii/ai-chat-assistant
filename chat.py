import os
import requests
from dotenv import load_dotenv

load_dotenv()
KEY = os.getenv("DEEPSEEK_API_KEY")

if not KEY or KEY.startswith("<"):
    print("错误：.env 里还没填 DEEPSEEK_API_KEY")
    raise SystemExit(1)

url = "https://api.deepseek.com/chat/completions"
headers = {
    "Authorization": "Bearer " + KEY,
    "Content-Type": "application/json",
}
data = {
    "model": "deepseek-flash",
    "messages": [{"role": "user", "content": "你好，请用一句话介绍你自己"}],
}

resp = requests.post(url, headers=headers, json=data, timeout=60)

if resp.status_code != 200:
    print("请求失败，状态码：", resp.status_code)
    print("返回内容：", resp.text)
    raise SystemExit(1)

result = resp.json()
print(result["choices"][0]["message"]["content"])
