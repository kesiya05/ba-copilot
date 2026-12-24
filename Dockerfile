FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt requirements-audio.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-audio.txt
COPY . .
RUN useradd -m app && mkdir -p var && chown app var
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
