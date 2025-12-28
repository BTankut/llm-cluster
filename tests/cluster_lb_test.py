#!/usr/bin/env python3
"""3-Node Cluster Load Balancer Test - Mac + 2x DGX"""

import requests
import time
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

# All 3 nodes
NODES = {
    "Mac-MLX": {
        "url": "http://127.0.0.1:8001",
        "model": "mlx-community/Qwen2.5-72B-Instruct-4bit"
    },
    "DGX1-vLLM": {
        "url": "http://10.10.10.1:8000",
        "model": "Qwen/Qwen2.5-72B-Instruct-AWQ"
    },
    "DGX2-vLLM": {
        "url": "http://10.10.10.2:8000",
        "model": "Qwen/Qwen2.5-72B-Instruct-AWQ"
    }
}

def send_request(node_name: str, question: str) -> dict:
    """Send a chat completion request to a node."""
    node = NODES[node_name]
    start = time.perf_counter()
    try:
        response = requests.post(
            f"{node['url']}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json={
                "model": node["model"],
                "messages": [{"role": "user", "content": question}],
                "max_tokens": 50,
                "temperature": 0
            },
            timeout=60
        )
        elapsed = time.perf_counter() - start
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {}).get("completion_tokens", 0)
        return {
            "node": node_name,
            "question": question[:30],
            "answer": content[:50],
            "latency_ms": round(elapsed * 1000, 2),
            "tokens": tokens,
            "status": "OK"
        }
    except Exception as e:
        return {
            "node": node_name,
            "question": question[:30],
            "answer": str(e)[:50],
            "latency_ms": 0,
            "tokens": 0,
            "status": "ERROR"
        }

def test_individual_nodes():
    """Test each node individually."""
    print("=" * 70)
    print("TEST 1: Individual Node Tests")
    print("=" * 70)

    questions = {
        "Mac-MLX": "What is the capital of Japan? Answer in one word.",
        "DGX1-vLLM": "What is the capital of Germany? Answer in one word.",
        "DGX2-vLLM": "What is the capital of Italy? Answer in one word.",
    }

    for node_name, question in questions.items():
        result = send_request(node_name, question)
        status_icon = "✓" if result["status"] == "OK" else "✗"
        print(f"  [{status_icon}] {node_name}: {result['answer'][:40]}... ({result['latency_ms']}ms)")

def test_parallel_3node():
    """Test parallel requests to all 3 nodes."""
    print("\n" + "=" * 70)
    print("TEST 2: Parallel 3-Node Requests")
    print("=" * 70)

    tasks = [
        ("Mac-MLX", "What is 100 + 200? Reply with just the number."),
        ("DGX1-vLLM", "What is 200 + 300? Reply with just the number."),
        ("DGX2-vLLM", "What is 300 + 400? Reply with just the number."),
    ]

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(send_request, n, q): (n, q) for n, q in tasks}
        results = []
        for future in as_completed(futures):
            results.append(future.result())

    total_time = time.perf_counter() - start

    for r in results:
        status_icon = "✓" if r["status"] == "OK" else "✗"
        print(f"  [{status_icon}] {r['node']}: {r['answer'][:30]}... ({r['latency_ms']}ms)")

    print(f"\n  Total time for 3 parallel requests: {round(total_time * 1000, 2)}ms")

def test_round_robin_throughput():
    """Test round-robin throughput across all 3 nodes."""
    print("\n" + "=" * 70)
    print("TEST 3: Round-Robin Throughput (9 requests)")
    print("=" * 70)

    node_names = list(NODES.keys())
    questions = [
        (node_names[i % 3], f"What is {i+1} * {i+1}? Reply with just the number.")
        for i in range(9)
    ]

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=9) as executor:
        futures = [executor.submit(send_request, n, q) for n, q in questions]
        results = [f.result() for f in futures]

    total_time = time.perf_counter() - start

    # Count per node
    node_counts = {}
    for r in results:
        node_counts[r["node"]] = node_counts.get(r["node"], 0) + 1

    for r in sorted(results, key=lambda x: x["question"]):
        status_icon = "✓" if r["status"] == "OK" else "✗"
        print(f"  [{status_icon}] {r['node']}: {r['question']}... -> {r['answer'][:20]}")

    print(f"\n  Distribution: {node_counts}")
    print(f"  Total time: {round(total_time, 2)}s")
    print(f"  Throughput: {round(9 / total_time, 2)} req/s")

if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("    3-Node Hybrid Cluster Test")
    print("    Mac (MLX) + DGX1 (vLLM) + DGX2 (vLLM)")
    print("    Model: Qwen2.5-72B-Instruct (4bit/AWQ)")
    print("=" * 70 + "\n")

    test_individual_nodes()
    test_parallel_3node()
    test_round_robin_throughput()

    print("\n" + "=" * 70)
    print("All tests completed!")
    print("=" * 70)
