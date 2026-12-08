import argparse
import json
import time
import urllib.request
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--runs", type=int, default=3)
    args = p.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    key = Path(config["api_key_file"]).read_text(encoding="utf-8").strip()
    out = Path(args.output)
    if out.exists():
        raise SystemExit(f"refusing existing output directory: {out}")
    out.mkdir(parents=True)
    url = f'http://{config["host"]}:{config["port"]}/v1/chat/completions'
    prompt = "用三点简要说明本地大语言模型服务如何帮助软件开发，每点不超过二十个汉字。"
    results = []

    for run_no in range(1, args.runs + 1):
        run_dir = out / f"run-{run_no:02d}"
        run_dir.mkdir()
        body = {
            "model": "qwen2.5-0.5b-instruct-q4-k-m",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "max_tokens": 96,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        (run_dir / "request.json").write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        req = urllib.request.Request(
            url,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            method="POST",
        )
        start = time.perf_counter()
        first_token = None
        content_parts = []
        usage = None
        raw_lines = []
        status = None
        with urllib.request.urlopen(req, timeout=120) as resp:
            status = resp.status
            for raw in resp:
                text = raw.decode("utf-8", errors="replace").rstrip("\r\n")
                raw_lines.append(text)
                if not text.startswith("data: "):
                    continue
                payload = text[6:]
                if payload == "[DONE]":
                    continue
                event = json.loads(payload)
                if event.get("usage"):
                    usage = event["usage"]
                choices = event.get("choices") or []
                if choices:
                    delta = choices[0].get("delta") or {}
                    content = delta.get("content")
                    if content:
                        if first_token is None:
                            first_token = time.perf_counter()
                        content_parts.append(content)
        end = time.perf_counter()
        completion_tokens = (usage or {}).get("completion_tokens")
        generation_seconds = (end - first_token) if first_token else None
        tokens_per_second = (completion_tokens / generation_seconds) if completion_tokens and generation_seconds and generation_seconds > 0 else None
        result = {
            "run": run_no,
            "http_status": status,
            "ttft_ms": round((first_token - start) * 1000, 3) if first_token else None,
            "total_ms": round((end - start) * 1000, 3),
            "completion_tokens": completion_tokens,
            "tokens_per_second": round(tokens_per_second, 3) if tokens_per_second else None,
            "usage": usage,
            "content": "".join(content_parts),
        }
        (run_dir / "response.sse.txt").write_text("\n".join(raw_lines) + "\n", encoding="utf-8")
        (run_dir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        results.append(result)

    numeric = lambda key: [r[key] for r in results if r.get(key) is not None]
    summary = {
        "runs": results,
        "averages": {
            "ttft_ms": round(sum(numeric("ttft_ms")) / len(numeric("ttft_ms")), 3),
            "total_ms": round(sum(numeric("total_ms")) / len(numeric("total_ms")), 3),
            "tokens_per_second": round(sum(numeric("tokens_per_second")) / len(numeric("tokens_per_second")), 3),
        },
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
