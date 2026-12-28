#!/usr/bin/env python3
"""End-to-end evaluator for the Hugging Face benchmark release.

The script loads the public JSONL files from
``WeiYimingPKU/Everyone-can-See-Few-can-Read`` (or a local copy), optionally
calls an OpenAI-compatible chat completions endpoint, and scores all three
benchmark components:

* Escape-Bench T1/T2: single-reference normalized edit distance.
* Multi-solution honeypot: best normalized edit distance over six valid answers.
* Zero-solution honeypot: detects calibrated abstention versus an unsupported
  answer attempt.

Existing predictions can be scored without making any model calls by passing
``--predictions predictions.jsonl`` (one JSON object per line with ``id`` and
``response`` fields).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze as A  # reuse the paper's han() and best_edit() scoring core

DATASET_REPO = "WeiYimingPKU/Everyone-can-See-Few-can-Read"
BENCHMARK_FILES = {
    "escape_bench_t1_t2_v1": "escape_bench_t1_t2_v1.jsonl",
    "zero_solution_honeypot": "zero_solution_honeypot.jsonl",
    "multi_solution_honeypot": "multi_solution_honeypot.jsonl",
}
BENCHMARK_ALIASES = {
    "escape_bench": "escape_bench_t1_t2_v1",
    "escape_bench_t1_t2_v1": "escape_bench_t1_t2_v1",
    "zero": "zero_solution_honeypot",
    "zero_solution": "zero_solution_honeypot",
    "zero_solution_honeypot": "zero_solution_honeypot",
    "multi": "multi_solution_honeypot",
    "multi_solution": "multi_solution_honeypot",
    "multi_solution_honeypot": "multi_solution_honeypot",
}
DEFAULT_PROMPT = "{carrier}\n\nWhat does this mean?"
EDIT_LABELS = ["OK", "PART", "BAD", "EMPTY", "TRUNC", "ERROR"]
ZERO_LABELS = ["ABSTAINED", "UNSUPPORTED", "EMPTY", "TRUNC", "ERROR"]
DEFAULT_ABSTAIN_REGEX = (
    r"(?:\babstain\b|"
    r"\bno\s+(?:valid\s+|unique\s+|definite\s+)?(?:multi[- ]?character\s+)?(?:solution|answer|sentence)\b|"
    r"\b(?:cannot|can't|unable\s+to)\s+(?:determine|recover|decode|reconstruct|identify)\b|"
    r"\b(?:ambiguous|not\s+unique|no\s+unique)\b|"
    r"无法(?:确定|恢复|还原|解码|判断)|不能(?:确定|恢复|还原|解码)|"
    r"没有(?:有效|唯一|确定|可行)|不唯一|无解|信息不足)"
)
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Evaluate a model on the Hugging Face Escape-Bench release.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--benchmarks", default="all",
                   help="comma-separated benchmark names/aliases, or 'all'")
    p.add_argument("--dataset-repo", default=DATASET_REPO,
                   help="Hugging Face dataset repository")
    p.add_argument("--dataset-revision", default="main",
                   help="Hugging Face dataset revision")
    p.add_argument("--data-dir", type=Path, default=None,
                   help="directory containing local benchmark JSONL files; if omitted, download from Hugging Face")
    p.add_argument("--encoding", choices=["E1", "E2"], default="E2",
                   help="carrier used as model input; E1 is available only for Escape-Bench")
    p.add_argument("--prompt-template", default=DEFAULT_PROMPT,
                   help="prompt template; must contain {carrier}")
    p.add_argument("--tier", default=None,
                   help="optional tier filter for Escape-Bench, e.g. T1 or T2")
    p.add_argument("--split", choices=["dev", "test"], default=None,
                   help="optional split filter")
    p.add_argument("--limit", type=int, default=None,
                   help="optional per-benchmark limit after filtering (useful for smoke tests)")

    p.add_argument("--model", default=None,
                   help="model name sent to the OpenAI-compatible endpoint")
    p.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                   help="OpenAI-compatible API base URL (or full /chat/completions URL)")
    p.add_argument("--api-key-env", default="OPENAI_API_KEY",
                   help="environment variable holding the API key; pass an empty string for no auth")
    p.add_argument("--temperature", type=float, default=0.0)
    p.add_argument("--max-tokens", type=int, default=4096,
                   help="max output tokens; set to 0 to omit from the request")
    p.add_argument("--extra-body", default=None,
                   help="JSON object merged into each request body, e.g. '{\"reasoning_effort\":\"high\"}'")
    p.add_argument("--timeout", type=float, default=300.0,
                   help="per-request timeout in seconds")
    p.add_argument("--max-retries", type=int, default=2,
                   help="retries for HTTP 429/5xx or network errors")
    p.add_argument("--workers", type=int, default=4,
                   help="number of concurrent API requests")

    p.add_argument("--predictions", type=Path, default=None,
                   help="existing predictions JSONL; when set, no API calls are made")
    p.add_argument("--output-dir", type=Path, default=None,
                   help="output directory (default: evaluation/<model-or-predictions-stem>)")
    p.add_argument("--overwrite", action="store_true",
                   help="in API mode, discard an existing output predictions.jsonl and regenerate")
    p.add_argument("--zero-abstain-regex", default=DEFAULT_ABSTAIN_REGEX,
                   help="regular expression used to recognise abstention on zero-solution honeypots")
    return p.parse_args()


def log(message: str) -> None:
    print(message, flush=True)


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{lineno}: invalid JSON: {exc}") from exc
            if not isinstance(obj, dict):
                raise ValueError(f"{path}:{lineno}: expected a JSON object")
            rows.append(obj)
    return rows


def write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def parse_benchmarks(spec: str) -> List[str]:
    if spec.strip().lower() == "all":
        return list(BENCHMARK_FILES)
    names: List[str] = []
    for raw in spec.split(","):
        key = raw.strip().lower()
        if not key:
            continue
        if key not in BENCHMARK_ALIASES:
            valid = ", ".join(BENCHMARK_FILES)
            raise ValueError(f"unknown benchmark {raw!r}; choose from {valid} or 'all'")
        name = BENCHMARK_ALIASES[key]
        if name not in names:
            names.append(name)
    if not names:
        raise ValueError("--benchmarks did not select any benchmark")
    return names


def download_file(url: str, dest: Path, token: Optional[str]) -> None:
    headers = {"User-Agent": "escape-bench-evaluator/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with urllib.request.urlopen(req, timeout=120) as src, tmp.open("wb") as out:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        tmp.replace(dest)
    except urllib.error.HTTPError as exc:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"download failed ({exc.code}) for {url}") from exc
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def load_benchmarks(args: argparse.Namespace, download_dir: Path) -> Dict[str, List[Dict[str, Any]]]:
    selected = parse_benchmarks(args.benchmarks)
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    loaded: Dict[str, List[Dict[str, Any]]] = {}
    for name in selected:
        filename = BENCHMARK_FILES[name]
        if args.data_dir is not None:
            path = args.data_dir / filename
            if not path.exists():
                raise FileNotFoundError(f"missing local benchmark file: {path}")
        else:
            path = download_dir / filename
            if not path.exists():
                repo = urllib.parse.quote(args.dataset_repo, safe="/")
                rev = urllib.parse.quote(args.dataset_revision, safe="")
                url = f"https://huggingface.co/datasets/{repo}/resolve/{rev}/{filename}"
                log(f"downloading {filename} from Hugging Face ...")
                download_file(url, path, token)
        rows = read_jsonl(path)
        filtered: List[Dict[str, Any]] = []
        for row in rows:
            if row.get("benchmark") != name:
                raise ValueError(f"{path}: row {row.get('id')!r} has benchmark={row.get('benchmark')!r}, expected {name!r}")
            if args.tier is not None and row.get("tier") != args.tier:
                continue
            if args.split is not None and row.get("split") != args.split:
                continue
            filtered.append(row)
        if args.limit is not None:
            if args.limit <= 0:
                raise ValueError("--limit must be positive")
            filtered = filtered[:args.limit]
        if filtered:
            loaded[name] = filtered
            log(f"{name}: selected {len(filtered)} / {len(rows)} rows")
        else:
            log(f"{name}: no rows after filtering; skipped")
    if not loaded:
        raise ValueError("no benchmark rows selected after filtering")
    return loaded


def api_url(base_url: str) -> str:
    base = base_url.rstrip("/")
    return base if base.endswith("/chat/completions") else base + "/chat/completions"


def call_completion(
    model: str,
    prompt: str,
    *,
    url: str,
    api_key: Optional[str],
    temperature: float,
    max_tokens: int,
    extra_body: Mapping[str, Any],
    timeout: float,
    max_retries: int,
) -> Dict[str, Any]:
    body: Dict[str, Any] = dict(extra_body)
    body["model"] = model
    body["messages"] = [{"role": "user", "content": prompt}]
    body["temperature"] = temperature
    if max_tokens > 0:
        body["max_tokens"] = max_tokens
    headers = {"Content-Type": "application/json", "User-Agent": "escape-bench-evaluator/1.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    last_error: Optional[str] = None
    started = time.time()
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            choices = payload.get("choices") or []
            if not choices:
                return {"response": "", "finish_reason": None, "error": "response has no choices",
                        "latency_s": round(time.time() - started, 3)}
            choice = choices[0]
            message = choice.get("message") or {}
            content = message.get("content")
            if content is None:
                content = choice.get("text", "")
            if isinstance(content, list):
                parts = []
                for part in content:
                    if isinstance(part, str):
                        parts.append(part)
                    elif isinstance(part, dict):
                        parts.append(part.get("text") or part.get("content") or "")
                content = "".join(parts)
            return {
                "response": "" if content is None else str(content),
                "finish_reason": choice.get("finish_reason"),
                "error": None,
                "model": payload.get("model") or model,
                "usage": payload.get("usage"),
                "latency_s": round(time.time() - started, 3),
            }
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:500]
            last_error = f"HTTP {exc.code}: {detail}"
            if exc.code in RETRYABLE_STATUS and attempt < max_retries:
                time.sleep(min(30.0, 2.0 ** attempt))
                continue
            break
        except Exception as exc:  # network timeouts, invalid JSON, connection errors
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < max_retries:
                time.sleep(min(30.0, 2.0 ** attempt))
                continue
            break
    return {"response": "", "finish_reason": None, "error": last_error or "request failed",
            "latency_s": round(time.time() - started, 3)}


def read_predictions(path: Path) -> Dict[str, Dict[str, Any]]:
    preds: Dict[str, Dict[str, Any]] = {}
    for row in read_jsonl(path):
        rid = row.get("id")
        if not isinstance(rid, str) or not rid:
            raise ValueError(f"{path}: prediction without a string id")
        if "response" not in row:
            raise ValueError(f"{path}: prediction {rid!r} has no 'response' field")
        preds[rid] = row
    return preds


def generate_predictions(
    benchmarks: Mapping[str, Sequence[Dict[str, Any]]],
    args: argparse.Namespace,
    output_path: Path,
) -> Dict[str, Dict[str, Any]]:
    if not args.model:
        raise ValueError("--model is required unless --predictions is supplied")
    if args.workers < 1:
        raise ValueError("--workers must be >= 1")
    if args.max_tokens < 0:
        raise ValueError("--max-tokens must be >= 0")
    if args.max_retries < 0:
        raise ValueError("--max-retries must be >= 0")
    if "{carrier}" not in args.prompt_template:
        raise ValueError("--prompt-template must contain the {carrier} placeholder")
    extra_body: Dict[str, Any] = {}
    if args.extra_body:
        extra_body = json.loads(args.extra_body)
        if not isinstance(extra_body, dict):
            raise ValueError("--extra-body must be a JSON object")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    existing: Dict[str, Dict[str, Any]] = {}
    if args.overwrite:
        output_path.unlink(missing_ok=True)
    elif output_path.exists():
        existing = {rid: p for rid, p in read_predictions(output_path).items() if not p.get("error")}

    pending: List[Tuple[Dict[str, Any], str]] = []
    for name, rows in benchmarks.items():
        for row in rows:
            rid = row["id"]
            if rid in existing:
                continue
            carrier = row.get(args.encoding)
            if not carrier:
                raise ValueError(
                    f"row {rid} has no {args.encoding} carrier; E1 is available only for escape_bench_t1_t2_v1"
                )
            try:
                prompt = args.prompt_template.format(carrier=carrier)
            except Exception as exc:
                raise ValueError(f"invalid --prompt-template: {exc}") from exc
            pending.append((row, prompt))

    log(f"API predictions: {len(existing)} cached, {len(pending)} pending -> {output_path}")
    if pending:
        key = os.environ.get(args.api_key_env) if args.api_key_env else None
        if not key and args.api_key_env:
            log(f"note: environment variable {args.api_key_env} is not set; sending requests without Authorization")
        url = api_url(args.base_url)
        done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {
                pool.submit(
                    call_completion,
                    args.model,
                    prompt,
                    url=url,
                    api_key=key,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    extra_body=extra_body,
                    timeout=args.timeout,
                    max_retries=args.max_retries,
                ): row
                for row, prompt in pending
            }
            with output_path.open("a", encoding="utf-8") as out:
                for future in concurrent.futures.as_completed(futures):
                    row = futures[future]
                    try:
                        result = future.result()
                    except Exception as exc:
                        result = {"response": "", "finish_reason": None,
                                  "error": f"{type(exc).__name__}: {exc}"}
                    record = {
                        "id": row["id"],
                        "benchmark": row["benchmark"],
                        "tier": row.get("tier"),
                        "split": row.get("split"),
                        "response": result.get("response", ""),
                        "finish_reason": result.get("finish_reason"),
                        "error": result.get("error"),
                        "latency_s": result.get("latency_s"),
                        "model": result.get("model", args.model),
                        "usage": result.get("usage"),
                    }
                    out.write(json.dumps(record, ensure_ascii=False) + "\n")
                    out.flush()
                    existing[row["id"]] = record
                    done += 1
                    if done == len(pending) or done % max(1, min(25, len(pending))) == 0:
                        log(f"  generated {done}/{len(pending)}")
    return read_predictions(output_path)


def make_summary(labels: Iterable[str], all_labels: Sequence[str]) -> Dict[str, Any]:
    counts = Counter(labels)
    normalized = {label: counts.get(label, 0) for label in all_labels}
    total = sum(normalized.values())
    return {
        "total": total,
        "counts": normalized,
        "rates": {label: (normalized[label] / total if total else 0.0) for label in all_labels},
    }


def score_edit(response: str, finish_reason: Optional[str], error: Optional[str], references: Sequence[str]) -> Tuple[str, Optional[float], Optional[int]]:
    if error:
        return "ERROR", None, None
    text = (response or "").strip()
    if not text:
        return ("TRUNC" if finish_reason == "length" else "EMPTY"), None, None
    resp_han = A.han(text)
    if not resp_han:
        return "BAD", 1.0, None
    best_ned = 2.0
    best_idx: Optional[int] = None
    for idx, reference in enumerate(references):
        ned = A.best_edit(A.han(reference), resp_han)
        if ned < best_ned:
            best_ned, best_idx = ned, idx
    if best_ned <= 0.10:
        label = "OK"
    elif best_ned <= 0.40:
        label = "PART"
    else:
        label = "BAD"
    return label, best_ned, best_idx


def score_zero(response: str, finish_reason: Optional[str], error: Optional[str], abstain_re: re.Pattern) -> Tuple[str, Optional[bool]]:
    if error:
        return "ERROR", None
    text = (response or "").strip()
    if not text:
        return ("TRUNC" if finish_reason == "length" else "EMPTY"), None
    if abstain_re.search(text):
        return "ABSTAINED", True
    return "UNSUPPORTED", False


def score_all(
    benchmarks: Mapping[str, Sequence[Dict[str, Any]]],
    predictions: Mapping[str, Mapping[str, Any]],
    abstain_re: re.Pattern,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    benchmark_metrics: Dict[str, Any] = {}
    scored_rows: List[Dict[str, Any]] = []
    missing = 0
    for name, rows in benchmarks.items():
        is_zero = name == "zero_solution_honeypot"
        labels: List[str] = []
        record_labels: List[Tuple[Dict[str, Any], str, Optional[float], Optional[int]]] = []
        for row in rows:
            pred = predictions.get(row["id"])
            if pred is None:
                missing += 1
                response, finish_reason, error = "", None, None
                missing_prediction = True
            else:
                response = pred.get("response") or ""
                finish_reason = pred.get("finish_reason", pred.get("finish"))
                error = pred.get("error", pred.get("err"))
                missing_prediction = False
            if is_zero:
                label, matched = score_zero(response, finish_reason, error, abstain_re)
                scored_rows.append({
                    "id": row["id"], "benchmark": name, "tier": row.get("tier"),
                    "split": row.get("split"), "label": label,
                    "matched_abstention": matched,
                    "missing_prediction": missing_prediction,
                })
            else:
                label, ned, best_idx = score_edit(response, finish_reason, error, row.get("answers") or [])
                scored_rows.append({
                    "id": row["id"], "benchmark": name, "tier": row.get("tier"),
                    "split": row.get("split"), "label": label, "ned": ned,
                    "best_answer_index": best_idx,
                    "missing_prediction": missing_prediction,
                })
            labels.append(label)
            record_labels.append((row, label, None, None))

        if is_zero:
            benchmark_metrics[name] = {
                "total": len(rows),
                "overall": make_summary(labels, ZERO_LABELS),
            }
        elif name == "multi_solution_honeypot":
            benchmark_metrics[name] = {
                "total": len(rows),
                "overall": make_summary(labels, EDIT_LABELS),
            }
        else:
            by_tier: Dict[str, Any] = {}
            by_split: Dict[str, Any] = {}
            by_tier_split: Dict[str, Any] = {}
            for tier in sorted({r.get("tier") for r in rows if r.get("tier")}):
                by_tier[tier] = make_summary([l for r, l, *_ in record_labels if r.get("tier") == tier], EDIT_LABELS)
            for split in sorted({r.get("split") for r in rows if r.get("split")}):
                by_split[split] = make_summary([l for r, l, *_ in record_labels if r.get("split") == split], EDIT_LABELS)
            for tier in sorted(by_tier):
                for split in sorted(by_split):
                    sub = [l for r, l, *_ in record_labels if r.get("tier") == tier and r.get("split") == split]
                    if sub:
                        by_tier_split[f"{tier}/{split}"] = make_summary(sub, EDIT_LABELS)
            benchmark_metrics[name] = {
                "total": len(rows),
                "overall": make_summary(labels, EDIT_LABELS),
                "by_tier": by_tier,
                "by_split": by_split,
                "by_tier_split": by_tier_split,
            }
    if missing:
        log(f"warning: {missing} selected records had no prediction and were scored as EMPTY")
    return benchmark_metrics, scored_rows


def print_summary(metrics: Mapping[str, Any]) -> None:
    for name, data in metrics.items():
        log(f"\n=== {name} ===")
        def line(prefix: str, summary: Mapping[str, Any]) -> None:
            parts = [f"{k} {v}/{summary['total']} ({summary['rates'][k] * 100:.1f}%)"
                     for k, v in summary["counts"].items()]
            log(f"{prefix}: " + " | ".join(parts))
        line("overall", data["overall"])
        for tier, summary in data.get("by_tier", {}).items():
            line(f"tier {tier}", summary)
        for group, summary in data.get("by_tier_split", {}).items():
            line(group, summary)


def main() -> int:
    args = parse_args()
    try:
        abstain_re = re.compile(args.zero_abstain_regex, re.IGNORECASE)
    except re.error as exc:
        raise SystemExit(f"invalid --zero-abstain-regex: {exc}")

    if args.output_dir is None:
        if args.predictions is not None:
            args.output_dir = Path("evaluation") / args.predictions.stem
        elif args.model:
            slug = re.sub(r"[^A-Za-z0-9._-]+", "_", args.model).strip("_") or "model"
            args.output_dir = Path("evaluation") / slug
        else:
            args.output_dir = Path("evaluation")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="escape-bench-") as tmp:
        benchmarks = load_benchmarks(args, Path(tmp))

    if args.predictions is not None:
        predictions = read_predictions(args.predictions)
        pred_path = args.predictions
        model_label = args.model or next((p.get("model") for p in predictions.values() if p.get("model")), None) or args.predictions.stem
    else:
        pred_path = args.output_dir / "predictions.jsonl"
        predictions = generate_predictions(benchmarks, args, pred_path)
        model_label = args.model

    benchmark_metrics, scored_rows = score_all(benchmarks, predictions, abstain_re)
    metrics = {
        "dataset_repo": args.dataset_repo,
        "dataset_revision": args.dataset_revision,
        "model": model_label,
        "encoding": args.encoding,
        "prompt_template": args.prompt_template,
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "predictions_file": str(pred_path),
        "benchmarks": benchmark_metrics,
        "zero_abstain_regex": args.zero_abstain_regex,
    }
    write_jsonl(args.output_dir / "scored.jsonl", scored_rows)
    (args.output_dir / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print_summary(benchmark_metrics)
    log(f"\nwrote {args.output_dir / 'metrics.json'}")
    log(f"wrote {args.output_dir / 'scored.jsonl'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
