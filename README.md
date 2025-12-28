# LLM Cluster

A 3-node hybrid LLM inference cluster combining Apple Silicon (MLX) and NVIDIA GPUs (vLLM) behind a single nginx load balancer.

## Architecture

```
                     +---------------------------+
                     |   nginx (port 8888)       |
                     |   Load Balancer           |
                     +-------------+-------------+
                                   |
            +----------------------+----------------------+
            |                      |                      |
   +--------v--------+    +--------v--------+    +--------v--------+
   |   Mac Studio    |    |     DGX #1      |    |     DGX #2      |
   |   M4 Max 128GB  |    |   GB10 128GB    |    |   GB10 128GB    |
   |      MLX        |    |      vLLM       |    |      vLLM       |
   |   port 8000     |    |   port 8000     |    |   port 8000     |
   +-----------------+    +-----------------+    +-----------------+
```

## Hardware Requirements

| Node | Hardware | Memory | Role |
|------|----------|--------|------|
| Mac Studio | Apple M4 Max | 128GB | MLX inference |
| DGX1 | NVIDIA GB10 Blackwell | 128GB | vLLM inference |
| DGX2 | NVIDIA GB10 Blackwell | 128GB | vLLM inference |

## Network Configuration

| Node | IP Address | Port |
|------|------------|------|
| Mac (nginx) | 127.0.0.1 | 8888 |
| Mac (MLX proxy) | 127.0.0.1 | 8000 |
| Mac (MLX server) | 127.0.0.1 | 8001 |
| DGX1 | 10.10.10.1 | 8000 |
| DGX2 | 10.10.10.2 | 8000 |

## Installation

### Prerequisites

**Mac:**
```bash
brew install nginx
pip install mlx-lm requests
```

**DGX nodes:**
```bash
docker pull vllm/vllm-openai:latest
```

### Setup

1. Copy nginx config:
```bash
cp config/nginx-llm-cluster.conf /opt/homebrew/etc/nginx/servers/
```

2. Start the cluster:
```bash
./scripts/start_cluster.sh
```

## Usage

### Single Endpoint Access

All requests go through `http://127.0.0.1:8888`:

```bash
curl http://127.0.0.1:8888/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-72B-Instruct-AWQ",
    "messages": [{"role": "user", "content": "Hello"}],
    "max_tokens": 100
  }'
```

### Streaming

```bash
curl http://127.0.0.1:8888/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-72B-Instruct-AWQ",
    "messages": [{"role": "user", "content": "Count to 5"}],
    "stream": true
  }'
```

### Cluster Status

```bash
curl http://127.0.0.1:8888/cluster/info
```

### Python Client

```python
import openai

client = openai.OpenAI(
    base_url="http://127.0.0.1:8888/v1",
    api_key="not-needed"
)

response = client.chat.completions.create(
    model="Qwen/Qwen2.5-72B-Instruct-AWQ",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message.content)
```

## How It Works

### Data Parallelism

Each node runs a complete copy of the model. nginx distributes requests round-robin:

```
Request 1 -> Mac (MLX)
Request 2 -> DGX1 (vLLM)
Request 3 -> DGX2 (vLLM)
Request 4 -> Mac (MLX)
...
```

### Model Name Proxy

Mac MLX uses a different model name than vLLM. The `mlx_proxy.py` script rewrites incoming requests:

```
Client sends:    "model": "Qwen/Qwen2.5-72B-Instruct-AWQ"
Proxy rewrites:  "model": "mlx-community/Qwen2.5-72B-Instruct-4bit"
MLX receives:    Correct model name
```

## Performance

### Throughput (72B model)

| Configuration | Nodes | Throughput |
|--------------|-------|------------|
| Single DGX | 1 | ~1 req/s |
| 2x DGX | 2 | ~2 req/s |
| Mac + 2x DGX | 3 | ~3 req/s |

### Streaming Latency

| Backend | Time-to-First-Token | Style |
|---------|---------------------|-------|
| vLLM | ~300ms | Token-by-token |
| MLX | ~3700ms | Batch |

## Files

```
llm-cluster/
├── README.md
├── config/
│   └── nginx-llm-cluster.conf    # nginx load balancer config
├── scripts/
│   ├── mlx_proxy.py              # Model name rewriting proxy
│   ├── start_cluster.sh          # Start all services
│   ├── stop_cluster.sh           # Stop all services
│   └── status_cluster.sh         # Check cluster status
└── tests/
    ├── cluster_lb_test.py        # Load balancer test
    └── streaming_test.py         # Streaming test
```

## Troubleshooting

### Mac MLX server not responding

Check if the server and proxy are running:
```bash
pgrep -f "mlx_lm.server"
pgrep -f "mlx_proxy.py"
```

### DGX nodes not responding

Check Docker containers:
```bash
ssh dgx1 "docker ps -f name=vllm-72b"
ssh dgx2 "docker ps -f name=vllm-72b"
```

### 502 Bad Gateway

One or more backends are down. Check status:
```bash
./scripts/status_cluster.sh
```

## License

MIT
