#!/usr/bin/env bash
# start_demo.sh — Démarrage local reproductible de Cartographe (MLX + API FastAPI + OCR)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

VENV_BIN="$ROOT_DIR/.venv/bin"
MLX_PORT="${MLX_PORT:-8088}"
APP_PORT="${PORT:-8080}"
APP_HOST="${HOST:-127.0.0.1}"
MLX_MODEL="${MLX_MODEL:-mlx-community/Qwen2.5-3B-Instruct-4bit}"

echo "=== Cartographe — Préparation de la démonstration locale ==="

# 1. Vérifier OCR local (Tesseract + pdftoppm)
if command -v tesseract >/dev/null 2>&1; then
  echo "[OK] OCR Tesseract détecté : $(tesseract --version 2>&1 | head -n 1)"
else
  echo "[INFO] tesseract absent (OCR images désactivé ; brew install tesseract tesseract-lang)"
fi
if command -v pdftoppm >/dev/null 2>&1; then
  echo "[OK] pdftoppm détecté (OCR PDF scannés actif)"
else
  echo "[INFO] pdftoppm absent (OCR PDF scannés désactivé ; brew install poppler)"
fi

# 2. Démarrer MLX si non actif sur 127.0.0.1:$MLX_PORT
MLX_PID=""
if curl -sf "http://127.0.0.1:${MLX_PORT}/v1/models" >/dev/null 2>&1; then
  echo "[OK] Serveur MLX déjà actif sur 127.0.0.1:${MLX_PORT}"
elif [ -x "${VENV_BIN}/mlx_lm.server" ]; then
  echo "[...] Démarrage de mlx_lm.server (${MLX_MODEL}) sur 127.0.0.1:${MLX_PORT}..."
  "${VENV_BIN}/mlx_lm.server" --model "$MLX_MODEL" --host 127.0.0.1 --port "$MLX_PORT" >/tmp/cartographe_mlx.log 2>&1 &
  MLX_PID=$!
  for _ in $(seq 1 30); do
    if curl -sf "http://127.0.0.1:${MLX_PORT}/v1/models" >/dev/null 2>&1; then
      echo "[OK] Serveur MLX prêt sur 127.0.0.1:${MLX_PORT}"
      break
    fi
    sleep 1
  done
else
  echo "[INFO] mlx_lm.server non installé — bascule automatique sur Ollama ou mode déterministe."
fi

cleanup() {
  if [ -n "${MLX_PID:-}" ]; then
    echo "[...] Arrêt du serveur MLX (PID $MLX_PID)..."
    kill "$MLX_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

# 3. Lancer l'interface Cartographe sur 127.0.0.1:$APP_PORT
echo "[OK] Démarrage de Cartographe sur http://${APP_HOST}:${APP_PORT}"
exec "${VENV_BIN}/cartographe" serve --host "$APP_HOST" --port "$APP_PORT"
