FROM python:3.14.3-slim
WORKDIR /app
COPY src src
COPY tests tests
COPY data data
COPY demo.py .
CMD ["python", "demo.py"]
