FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt requirements-core.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home app
COPY vibcloud vibcloud
USER 10001
CMD ["python","-m","vibcloud.processor"]
