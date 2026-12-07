# 基础镜像：Python 官方精简版（走国内镜像源，否则 Docker Hub 拉不动）
FROM docker.m.daocloud.io/library/python:3.14-slim

# 容器内的工作目录
WORKDIR /app

# 先复制依赖清单并安装（利用 Docker 缓存：代码改了不用重装依赖）
COPY requirements.txt .
RUN pip install --no-cache-dir --retries 5 --timeout 60 \
    -i https://pypi.tuna.tsinghua.edu.cn/simple \
    -r requirements.txt

# 再复制代码（main.py 是后端，index.html 是前端网页，两个都要带上）
COPY main.py index.html .

# 声明容器对外暴露的端口（只是说明，真正映射靠 docker run -p）
EXPOSE 8000

# 容器启动命令
# --host 0.0.0.0 表示监听所有网卡，否则容器外面访问不到
# 注意：容器内不要用 --reload，那是开发模式
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
