# Python 3.14, not the app's 3.15: onnxruntime 1.32.0 has no wheel for Python 3.15 yet.
FROM python:3.14.11-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py .
# Download the default model at build time, so the service starts without the network.
RUN python server.py --download
CMD ["python", "server.py"]
