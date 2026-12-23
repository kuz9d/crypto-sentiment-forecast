FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# зависимости ставим отдельным слоем, чтобы он не пересобирался при каждой правке кода
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# приложение работает от обычного пользователя, а не от root
RUN useradd --create-home --uid 1000 appuser
COPY --chown=appuser:appuser . .
USER appuser

EXPOSE 8000

CMD ["sh", "start.sh"]
