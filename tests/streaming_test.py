#!/usr/bin/env python3
"""Streaming test for 3-node LLM cluster."""

import requests
import time
import json

LB_URL = "http://127.0.0.1:8888"
MODEL = "Qwen/Qwen2.5-72B-Instruct-AWQ"


def test_streaming(request_num: int) -> dict:
    """Test streaming and measure time-to-first-token and total time."""
    start = time.perf_counter()
    first_token_time = None
    tokens = []
    model_name = "unknown"

    resp = requests.post(
        f"{LB_URL}/v1/chat/completions",
        headers={"Content-Type": "application/json"},
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": f"Count from 1 to 3. Request {request_num}"}],
            "max_tokens": 30,
            "stream": True
        },
        stream=True,
        timeout=60
    )

    for line in resp.iter_lines():
        if line:
            line = line.decode('utf-8')
            if line.startswith('data: ') and '[DONE]' not in line:
                try:
                    data = json.loads(line[6:])
                    model_name = data.get('model', 'unknown')
                    content = data.get('choices', [{}])[0].get('delta', {}).get('content', '')
                    if content:
                        if first_token_time is None:
                            first_token_time = time.perf_counter() - start
                        tokens.append(content)
                except json.JSONDecodeError:
                    pass

    total_time = time.perf_counter() - start
    backend = "MLX" if "mlx" in model_name.lower() else "vLLM"
    text = ''.join(tokens).replace('\n', ' ')[:40]

    return {
        "request": request_num,
        "backend": backend,
        "ttft_ms": round(first_token_time * 1000, 0) if first_token_time else 0,
        "total_ms": round(total_time * 1000, 0),
        "tokens": len(tokens),
        "text": text
    }


def main():
    print("=" * 70)
    print("  Streaming Test - 3-Node nginx Load Balancer")
    print("=" * 70)
    print()

    results = []
    for i in range(1, 7):
        r = test_streaming(i)
        results.append(r)
        print(f"  [{r['backend']:4}] TTFT: {r['ttft_ms']:5.0f}ms | "
              f"Total: {r['total_ms']:5.0f}ms | {r['tokens']:2} chunks | {r['text']}")

    print()
    print("-" * 70)
    mlx_count = sum(1 for r in results if r['backend'] == 'MLX')
    vllm_count = len(results) - mlx_count
    avg_ttft = sum(r['ttft_ms'] for r in results) / len(results)
    avg_total = sum(r['total_ms'] for r in results) / len(results)

    print(f"  Distribution: MLX={mlx_count}, vLLM={vllm_count}")
    print(f"  Avg TTFT: {avg_ttft:.0f}ms")
    print(f"  Avg Total: {avg_total:.0f}ms")
    print("=" * 70)


if __name__ == "__main__":
    main()
