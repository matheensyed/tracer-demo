import json
import time
import requests
from concurrent.futures import ThreadPoolExecutor

BASE_URL = "http://localhost:8000"


def check_health():
    response = requests.get(f"{BASE_URL}/health", timeout=10)
    response.raise_for_status()
    print(f"vLLM Health Status: {response.status_code}")


def run_inference(prompt, max_tokens=128):
    payload = {
        "model": "Qwen/Qwen2.5-1.5B-Instruct",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "stream": True,
        "stream_options": {"include_usage": True},
    }

    start_time = time.perf_counter()
    response = requests.post(
        f"{BASE_URL}/v1/chat/completions",
        json=payload,
        timeout=300,
        stream=True,
    )
    response.raise_for_status()
    first_token_time = None
    output_tokens = 0
    print("LLM Response:")

    for line in response.iter_lines():
        if not line.startswith(b"data: "):
            continue
        data = line[6:]
        if data == b"[DONE]":
            break
        chunk = json.loads(data)
        if chunk.get("usage"):
            output_tokens = chunk["usage"]["completion_tokens"]
            print("\n\nToken Usage:", chunk["usage"])
        if not chunk.get("choices"):
            continue
        content = chunk["choices"][0]["delta"].get("content")
        if content:
            if first_token_time is None:
                first_token_time = time.perf_counter()
            print(content, end="", flush=True)

    elapsed_time = time.perf_counter() - start_time
    response.close()
    print(f"\n\nEnd-to-End Latency: {elapsed_time:.3f} sec")
    if first_token_time is not None:
        ttft = first_token_time - start_time
        print(f"TTFT: {ttft * 1000:.2f} ms")
    tps = output_tokens / elapsed_time
    print(f"Output Throughput: {tps:.2f} tokens/sec")


if __name__ == "__main__":
    check_health()

    start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(
                run_inference,
                "Explain Kubernetes architecture in detail.",
                128
            )
            for _ in range(2)
        ]

        for future in futures:
            future.result()

    print(f"\nTotal wall time: {time.perf_counter() - start:.3f} sec")