# Test Results

Date: 2025-12-28

## Cluster Configuration

- Mac Studio M4 Max 128GB (MLX)
- DGX1 GB10 Blackwell 128GB (vLLM)
- DGX2 GB10 Blackwell 128GB (vLLM)
- Model: Qwen2.5-72B-Instruct (4-bit quantized)

## Load Balancer Test

### Sequential Requests (6 requests)

```
Request 1: 2  (model: mlx-community/Qwen2.5-72B-Instruct-4bit)
Request 2: 4  (model: Qwen/Qwen2.5-72B-Instruct-AWQ)
Request 3: 6  (model: Qwen/Qwen2.5-72B-Instruct-AWQ)
Request 4: 8  (model: mlx-community/Qwen2.5-72B-Instruct-4bit)
Request 5: 10 (model: Qwen/Qwen2.5-72B-Instruct-AWQ)
Request 6: 12 (model: Qwen/Qwen2.5-72B-Instruct-AWQ)
```

Distribution: Mac=2, DGX=4 (round-robin)

### Parallel Requests (9 requests)

```
Results:
  1*2 = 2  [Mac] (1431ms)
  2*2 = 4  [DGX] (1130ms)
  3*2 = 6  [DGX] (1130ms)
  4*2 = 8  [Mac] (2197ms)
  5*2 = 10 [DGX] (1373ms)
  6*2 = 12 [DGX] (1362ms)
  7*2 = 14 [Mac] (3059ms)
  8*2 = 16 [DGX] (1362ms)
  9*2 = 18 [DGX] (1594ms)

Distribution: Mac=3, DGX=6
Total time: 3.06s
Throughput: 2.94 req/s
```

## Streaming Test

### Results (6 requests)

```
[vLLM] TTFT:   459ms | Total:  7268ms | 30 chunks
[MLX ] TTFT:  3850ms | Total:  3850ms | 30 chunks
[vLLM] TTFT:   413ms | Total:  6405ms | 26 chunks
[vLLM] TTFT:   253ms | Total:  6610ms | 27 chunks
[MLX ] TTFT:  3674ms | Total:  3674ms | 30 chunks
[vLLM] TTFT:   273ms | Total:  6936ms | 30 chunks

Distribution: MLX=2, vLLM=4
Avg TTFT: 1487ms
Avg Total: 5790ms
```

### Streaming Behavior Comparison

vLLM (DGX):
- Fast TTFT (~300ms)
- True token-by-token streaming
- Longer total time

MLX (Mac):
- Slow TTFT (~3700ms)
- Batch streaming (all tokens at once)
- Shorter total time

## Summary

| Metric | Value |
|--------|-------|
| Total nodes | 3 |
| Model size | 72B (4-bit) |
| Throughput | 2.94 req/s |
| Accuracy | 100% |
| Streaming | Working |
