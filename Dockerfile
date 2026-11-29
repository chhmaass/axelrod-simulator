FROM python:3.12-slim
WORKDIR /app
COPY src/ /app/src/
COPY web/ /app/web/
COPY THIRD_PARTY_LICENSE.txt /app/
RUN pip install --no-cache-dir gunicorn==23.0.0
ENV PYTHONPATH=/app/src
ENV PORT=8080
EXPOSE 8080
CMD ["sh", "-c", "exec gunicorn --chdir /app/web --bind 0.0.0.0:$PORT --workers 1 server:application"]
