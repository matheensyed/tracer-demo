
import requests
import time
import json
from concurrent.futures import ThreadPoolExecutor

BASE_URL = "http://localhost:8000"
MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
PROMPT = "Explain Kubernetes architecture in detail."
MAX_TOKENS = 128


def check_health():
    response = requests.get(f"{BASE_URL}/health", timeout=10)
    response.raise_for_status()
    print(f"vLLM Health Status: {response.status_code}")


def run_inference(request_id, prompt, max_tokens):
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "stream": True,
        "stream_options": {"include_usage": True},
    }

    start_time = time.perf_counter()
    first_token_time = None
    output_tokens = 0

    with requests.post(
        f"{BASE_URL}/v1/chat/completions",
        json=payload,
        timeout=300,
        stream=True,
    ) as response:

        response.raise_for_status()

        for line in response.iter_lines():
            if not line.startswith(b"data: "):
                continue

            data = line[6:]

            if data == b"[DONE]":
                break

            chunk = json.loads(data)

            if chunk.get("usage"):
                output_tokens = chunk["usage"]["completion_tokens"]

            if not chunk.get("choices"):
                continue

            content = chunk["choices"][0]["delta"].get("content")

            if content and first_token_time is None:
                first_token_time = time.perf_counter()

    elapsed = time.perf_counter() - start_time

    if first_token_time is None or output_tokens == 0:
        raise RuntimeError(f"Request {request_id}: incomplete response")

    return {
        "request_id": request_id,
        "tokens": output_tokens,
        "ttft_ms": (first_token_time - start_time) * 1000,
        "latency": elapsed,
        "tps": output_tokens / elapsed,
    }


def run_benchmark(concurrency, num_requests=2):
    print(f"\nRunning benchmark: concurrency={concurrency}", flush=True)

    start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [
            executor.submit(
                run_inference, i + 1, PROMPT, MAX_TOKENS
            )
            for i in range(num_requests)
        ]

        results = [future.result() for future in futures]

    wall_time = time.perf_counter() - start
    total_tokens = sum(r["tokens"] for r in results)
    aggregate_tps = total_tokens / wall_time

    print("-" * 65)
    print(
        f"{'Request':<10}{'Tokens':<10}"
        f"{'TTFT(ms)':<15}{'Latency(s)':<15}{'TPS':<10}"
    )
    print("-" * 65)

    for r in results:
        print(
            f"{r['request_id']:<10}"
            f"{r['tokens']:<10}"
            f"{r['ttft_ms']:<15.2f}"
            f"{r['latency']:<15.3f}"
            f"{r['tps']:<10.2f}"
        )

    print("-" * 65)
    print(f"Total output tokens : {total_tokens}")
    print(f"Total wall time     : {wall_time:.3f} sec")
    print(f"Aggregate throughput: {aggregate_tps:.2f} tokens/sec")

    return {
        "wall_time": wall_time,
        "aggregate_tps": aggregate_tps,
        "avg_ttft": sum(r["ttft_ms"] for r in results) / len(results),
        "avg_latency": sum(r["latency"] for r in results) / len(results),
    }


if __name__ == "__main__":
    check_health()

    sequential = run_benchmark(concurrency=1)
    concurrent = run_benchmark(concurrency=2)

    speedup = sequential["wall_time"] / concurrent["wall_time"]

    improvement = (
        concurrent["aggregate_tps"] / sequential["aggregate_tps"] - 1
    ) * 100

    print("\nFINAL COMPARISON")
    print("-" * 55)
    print(f"{'Metric':<25}{'Sequential':>15}{'Concurrent':>15}")

    for label, key in [
        ("Wall time (sec)", "wall_time"),
        ("Aggregate TPS", "aggregate_tps"),
        ("Avg TTFT (ms)", "avg_ttft"),
        ("Avg latency (sec)", "avg_latency"),
    ]:
        print(
            f"{label:<25}"
            f"{sequential[key]:>15.2f}"
            f"{concurrent[key]:>15.2f}"
        )

    print("-" * 55)
    print(f"Speedup               : {speedup:.2f}x")
    print(f"Throughput improvement: {improvement:.2f}%")
