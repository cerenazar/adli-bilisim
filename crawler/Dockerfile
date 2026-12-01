# Sayfa yakalama imajı: resmî Playwright imajı (tarayıcılar hazır) + aynı sürüm Python paketi.
# Derleme: docker build -t adli-oltalama-crawler:1.65.2 crawler/
FROM mcr.microsoft.com/playwright/python:v1.65.2-noble
RUN pip install --no-cache-dir --break-system-packages playwright==1.65.2
USER pwuser
WORKDIR /app
