# 基础镜像：Python 官方精简版，走国内镜像源（Docker Hub 直连易超时）
FROM docker.m.daocloud.io/library/python:3.14-slim

WORKDIR /app

# 依赖单独一层：代码改动不会触发重新安装
COPY requirements.txt .
RUN pip install --no-cache-dir --retries 5 --timeout 60 \
    -i https://pypi.tuna.tsinghua.edu.cn/simple \
    -r requirements.txt

# 前后端一起打包，容器自包含完整应用
COPY main.py index.html .

# 仅声明端口，实际映射由 docker run -p 决定
EXPOSE 8000

# --host 0.0.0.0：监听容器内所有网卡，否则宿主机访问不到
# 容器内不使用 --reload
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
