#!/bin/bash
# Start 3-Node LLM Cluster
# Mac (MLX) + 2x DGX (vLLM)

set -e

echo "=== Starting 3-Node LLM Cluster ==="

# Configuration
MLX_MODEL="mlx-community/Qwen2.5-72B-Instruct-4bit"
VLLM_MODEL="Qwen/Qwen2.5-72B-Instruct-AWQ"
DGX1_IP="10.10.10.1"
DGX2_IP="10.10.10.2"

# 1. Start MLX server on Mac (port 8001)
echo "[1/4] Starting MLX server on Mac..."
nohup python3 -m mlx_lm.server \
    --model "$MLX_MODEL" \
    --host 127.0.0.1 \
    --port 8001 \
    > /tmp/mlx_server.log 2>&1 &
echo "  MLX server PID: $!"

# 2. Start MLX proxy (port 8000 -> 8001)
echo "[2/4] Starting MLX proxy..."
nohup python3 "$(dirname "$0")/mlx_proxy.py" \
    > /tmp/mlx_proxy.log 2>&1 &
echo "  MLX proxy PID: $!"

# 3. Start vLLM on DGX nodes (via SSH)
echo "[3/4] Starting vLLM on DGX nodes..."

ssh dgx1 "docker run -d --gpus all --name vllm-72b --rm \
    -p 8000:8000 \
    -v ~/.cache/huggingface:/root/.cache/huggingface \
    vllm/vllm-openai:latest \
    --model $VLLM_MODEL \
    --enforce-eager \
    --gpu-memory-utilization 0.85 \
    --max-model-len 4096 \
    --quantization awq" && echo "  DGX1 started"

ssh dgx2 "docker run -d --gpus all --name vllm-72b --rm \
    -p 8000:8000 \
    -v ~/.cache/huggingface:/root/.cache/huggingface \
    vllm/vllm-openai:latest \
    --model $VLLM_MODEL \
    --enforce-eager \
    --gpu-memory-utilization 0.85 \
    --max-model-len 4096 \
    --quantization awq" && echo "  DGX2 started"

# 4. Start/reload nginx
echo "[4/4] Starting nginx..."
if pgrep -x nginx > /dev/null; then
    nginx -s reload
    echo "  nginx reloaded"
else
    nginx
    echo "  nginx started"
fi

echo ""
echo "=== Cluster Started ==="
echo "Endpoint: http://127.0.0.1:8888/v1/chat/completions"
echo "Model: $VLLM_MODEL"
echo ""
echo "Waiting for models to load (this may take a few minutes)..."
echo "Check status: curl http://127.0.0.1:8888/cluster/info"
