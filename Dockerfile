FROM python:3.13-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 CBO_DATA=/data

# README.md é lido pelo pyproject.toml na instalação.
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

# Sem privilégios de administrador dentro do container.
USER 1000:1000
EXPOSE 8000

# A primeira partida calcula os vetores da tabela CBO, por isso o prazo maior.
HEALTHCHECK --interval=30s --timeout=5s --start-period=180s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/saude', timeout=4)"]

CMD ["uvicorn", "cbo.api:app", "--host", "0.0.0.0", "--port", "8000"]
