FROM python:3.14.3-slim@sha256:5e59aae31ff0e87511226be8e2b94d78c58f05216efda3b07dbbed938ec8583b
WORKDIR /app
COPY src src
COPY tests tests
COPY data data
COPY demo.py .
CMD ["python", "demo.py"]
