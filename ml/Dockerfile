FROM python:3.11-slim
WORKDIR /app
COPY ml/requirements.txt /tmp/ml.txt
RUN pip install --no-cache-dir -r /tmp/ml.txt
COPY vibcloud vibcloud
COPY ml ml
ENV PYTHONPATH=/app TF_CPP_MIN_LOG_LEVEL=2
ENTRYPOINT ["python","ml/train.py"]
