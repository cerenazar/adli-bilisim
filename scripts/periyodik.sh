#!/bin/zsh
# Toplayıcı + sayfa yakalayıcı. launchd her 2 saatte bir çalıştırır.
# Oltalama sayfaları saatler içinde kapanabildiği için günde bir yerine 2 saatte bir çalışıyor.
set -u
PROJE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJE" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
mkdir -p data/logs
LOG="data/logs/$(date -u +%Y-%m-%d).log"
{
  echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) başladı ==="
  uv run python -m collector.sgb --gun 3
  uv run python -m analyzers.alan_yasi --limit 100   # yeni alan adlarının kayıt tarihi (RDAP)
  if docker info >/dev/null 2>&1; then
    uv run python -m crawler.run --saat 72 --limit 150
  else
    echo "UYARI: Docker çalışmıyor, sayfa yakalama atlandı"
  fi
  echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) bitti ==="
} >> "$LOG" 2>&1
