FROM python:3.12-slim
WORKDIR /app
COPY dist/*.whl /tmp/packages/
RUN pip install --no-cache-dir /tmp/packages/*.whl 'psycopg[binary]>=3.2,<4' 'boto3>=1.36,<2'
USER 65532:65532
EXPOSE 8765
CMD ["sdd", "team", "--host", "0.0.0.0", "--port", "8765"]
