FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY rag rag
COPY app app
COPY raw raw
# 색인은 처음 켤 때 만들고 cache/에 남긴다(볼륨으로 붙이면 다시 만들지 않는다)
ENV HF_HOME=/app/cache/hf
EXPOSE 8000
CMD ["uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "8000"]
