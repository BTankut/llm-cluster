#!/bin/bash
# Check 3-Node LLM Cluster Status

echo "=== LLM Cluster Status ==="
echo ""

# Check nginx
echo "[nginx]"
if pgrep -x nginx > /dev/null; then
    echo "  Status: Running"
    curl -s http://127.0.0.1:8888/health 2>/dev/null || echo "  Health: Not responding"
else
    echo "  Status: Not running"
fi
echo ""

# Check MLX
echo "[Mac MLX]"
if pgrep -f "mlx_lm.server" > /dev/null; then
    echo "  Server: Running (port 8001)"
else
    echo "  Server: Not running"
fi
if pgrep -f "mlx_proxy.py" > /dev/null; then
    echo "  Proxy: Running (port 8000)"
else
    echo "  Proxy: Not running"
fi
echo ""

# Check DGX nodes
echo "[DGX1 - 10.10.10.1]"
if ssh -o ConnectTimeout=2 dgx1 "docker ps -q -f name=vllm-72b" 2>/dev/null | grep -q .; then
    echo "  Status: Running"
else
    echo "  Status: Not running"
fi

echo ""
echo "[DGX2 - 10.10.10.2]"
if ssh -o ConnectTimeout=2 dgx2 "docker ps -q -f name=vllm-72b" 2>/dev/null | grep -q .; then
    echo "  Status: Running"
else
    echo "  Status: Not running"
fi

echo ""
echo "[Cluster Info]"
curl -s http://127.0.0.1:8888/cluster/info 2>/dev/null | python3 -m json.tool 2>/dev/null || echo "  Not available"
