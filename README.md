# AI 对话助手

一个 AI 对话 Web 应用：FastAPI 后端调用 DeepSeek 大模型并托管前端页面，原生 HTML/CSS/JS 界面，支持多轮上下文记忆，已容器化。

## 功能

- 多轮对话，后端按 `session_id` 记住每个会话的上下文
- 历史自动截断（最多保留 20 条），避免上下文无限增长
- 一键清空对话（前后端同时清空）
- 前端请求期间禁用输入，防止重复提交
- 模型输出用 `textContent` 渲染，避免 XSS 注入
- 健康检查接口，前端可显示后端连接状态
- 后端直接托管前端页面，单个地址即可访问完整应用

## 技术栈

| 层 | 用什么 |
|---|---|
| 前端 | 原生 HTML / CSS / JavaScript（无框架、无构建） |
| 后端 | Python 3.14、FastAPI、Uvicorn |
| 大模型 | DeepSeek API（通过 OpenAI SDK 调用） |
| 部署 | Docker（镜像内含前后端，`-p` 映射端口，`--env-file` 注入密钥） |

## 目录结构

```
main.py             后端：FastAPI 服务 + 会话管理 + 调用大模型
index.html          前端：聊天界面
requirements.txt    依赖清单（固定版本）
Dockerfile          容器镜像构建配置
.dockerignore       不进镜像的文件（含 .env）
chat.py             学习用：requests 版单次问答
chat_loop.py        学习用：requests 版多轮对话（终端）
chat_loop_sdk.py    学习用：OpenAI SDK 版多轮对话（终端）
.env.example        环境变量示例
```

## 快速开始

**1. 安装依赖**

```bash
pip install -r requirements.txt
```

**2. 配置 API Key**

复制 `.env.example` 为 `.env`，填入你的 DeepSeek API Key（[申请地址](https://platform.deepseek.com)）：

```
DEEPSEEK_API_KEY=sk-你的key
```

**3. 启动服务**

```bash
python -m uvicorn main:app --reload
```

**4. 打开浏览器**

访问 `http://127.0.0.1:8000` 即可使用。右上角显示「后端：已连接」即成功。

> 后端窗口需保持运行。若 uvicorn 命令不在 PATH，用 `python -m uvicorn` 调用。

## 用 Docker 运行

```bash
# 构建镜像
docker build -t ai-chat-assistant .

# 启动容器：Key 从 .env 外部注入，不进镜像
docker run -d --name ai-chat -p 8010:8000 --env-file .env ai-chat-assistant
```

启动后访问 `http://localhost:8010` 即可使用，镜像内已包含前端页面，无需另外打开文件。

```bash
docker stop ai-chat     # 停止
docker start ai-chat    # 再次启动
```

**代码改动后如何更新镜像**：容器一旦创建就绑定了当时的镜像，`restart` 不会换新镜像。必须重新构建并重建容器：

```bash
docker build -t ai-chat-assistant .      # ① 重新构建
docker rm -f ai-chat                     # ② 删掉旧容器
docker run -d --name ai-chat -p 8010:8000 --env-file .env ai-chat-assistant   # ③ 用新镜像起新容器
```

## 接口说明

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 返回前端页面 `index.html` |
| GET | `/health` | 健康检查 |
| GET | `/info` | 服务信息：版本、当前会话数、历史上限 |
| POST | `/chat` | 提问，返回 `{answer, turns}` |
| POST | `/reset` | 清空指定会话的历史，只需传 `session_id` |

请求体示例（`/chat`）：

```json
{
  "question": "你好",
  "session_id": "u1a2b3c"
}
```

## 实现要点

**多轮对话原理**：大模型本身无状态，不记得上一轮。后端为每个 `session_id` 维护一个 `messages` 列表，每轮把用户提问和模型回复都追加进去，再把完整历史一起发给模型，所以模型"看起来"记住了上下文。

**为什么要做后端**：API Key 不能放在前端（浏览器 F12 即可看到），后端把 Key 藏在服务端，前端只调用自己的 `/chat` 接口。

**容器里怎么访问界面**：容器没有桌面环境，无法弹窗。前端 `index.html` 由后端通过 `FileResponse` 一并提供，浏览器访问映射出的端口即可拿到完整页面，因此 Docker 运行时不再需要单独打开文件。前端 `API` 常量留空，意思是"沿用当前页面所在的地址和端口"，换端口或换服务器都无需改代码。

**会话存储在内存**：`SESSIONS` 是普通字典，后端重启后会话丢失。生产环境应改用 Redis 或数据库。

**历史截断**：每轮都发送完整历史，轮次越多数据量越大、费用越高、延迟越长。超过 20 条时丢弃最早的消息，`system` 提示词始终保留。

## 安全注意

- `.env` 含真实 API Key，已加入 `.gitignore`，切勿手动上传
- `CORSMiddleware` 当前为 `allow_origins=["*"]`，仅供本地开发；上线前需改为指定域名
- 当前无身份认证，`session_id` 可被猜测；生产环境需加登录鉴权

## 已知限制

- 无用户登录，不同浏览器各自分配随机 `session_id`
- 会话不持久化，重启后端即清空
- 仅支持纯文本对话，不支持图片、文件上传
