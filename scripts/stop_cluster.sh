#!/bin/bash
# Stop 3-Node LLM Cluster

echo "=== Stopping 3-Node LLM Cluster ==="

# Stop MLX server and proxy
echo "[1/3] Stopping MLX server and proxy..."
pkill -f "mlx_lm.server" 2>/dev/null && echo "  MLX server stopped" || echo "  MLX server not running"
pkill -f "mlx_proxy.py" 2>/dev/null && echo "  MLX proxy stopped" || echo "  MLX proxy not running"

# Stop vLLM on DGX nodes
echo "[2/3] Stopping vLLM on DGX nodes..."
ssh dgx1 "docker stop vllm-72b 2>/dev/null" && echo "  DGX1 stopped" || echo "  DGX1 not running"
ssh dgx2 "docker stop vllm-72b 2>/dev/null" && echo "  DGX2 stopped" || echo "  DGX2 not running"

# Stop nginx (optional)
echo "[3/3] Stopping nginx..."
nginx -s stop 2>/dev/null && echo "  nginx stopped" || echo "  nginx not running"

echo ""
echo "=== Cluster Stopped ==="
