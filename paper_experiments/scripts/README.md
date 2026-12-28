# 评测脚本

论文《Everyone can See, Few can Read》的全部评测脚本，共 25 个文件。

## 文件分类

### 端到端评测（Hugging Face benchmark）
| 文件 | 作用 |
|---|---|
| `evaluate_hf_benchmark.py` | 从 Hugging Face 下载 3 个 JSONL benchmark 文件；可直接调用 OpenAI 兼容的 `/chat/completions` 接口，也可读取已有预测文件；分别输出正常解、零解和多解指标 |

### 判分（scoring）
| 文件 | 作用 |
|---|---|
| `analyze.py` | 判分核心：`han()` 只保留汉字、`best_edit()` 在 n±3 窗口取最小编辑距离、`grade()` 输出 OK / PART / BAD / TRUNC / EMPTY / TO（NED ≤10% 记 OK，与论文 §3.2 一致） |
| `fold_t2s.py` | 繁体→简体折叠（macOS Foundation，`analyze.han()` 不做繁简转换，判 Grok 的 E0/E1 前必须先折叠） |
| `pack_stats.py` | 日 / 粤跨语言判分（LCS ≥ 0.80 记 OK，与汉语编辑距离判据不同，不能混用） |

### 核对（verification）
| 文件 | 作用 |
|---|---|
| `verify_all.py` | 一键重算论文所有印出数字（Table 3 / 4 / 5 / 13、摘要），当前 81/81 一致；在 `paper_experiments/` 目录下运行 |
| `rule_detect.py` | 按论文描述重建的规则识别检测器（Table 10 的"明确说出规则"列） |

### 跑数（runners，需要 API key）
| 文件 | 作用 |
|---|---|
| `runner_core.py` | 公共调用与记录模块（限速、请求体构造、响应捕获）；网关地址现为 `example.com` 占位符，实际使用时改成真实地址 |
| `ablation_enc.py` | E0 / E1 / E3 主实验 |
| `ablation_qwen_scale.py` / `ablation_claude_scale.py` | 尺寸 / 代际阶梯 |
| `yue_run.py` | 粤语实验；`jp_nudge.py` 日语追问 |
| `probe_l2.py` | L2 反查探针 |
| `audit_mc.py` / `audit_candidates.py` | 审计成本实验（读取 `audit_items.json`） |

### 刺激与分析（stimuli & analysis）
| 文件 | 作用 |
|---|---|
| `stimuli_gen.py` | 刺激集生成（12 类 × T1/T2/T3） |
| `jp_enc.py` / `yue_enc.py` | 日语 / 粤语编码（删声母） |
| `jp_lattice.py` / `yue_lattice.py` / `yue_build.py` | 词格构建 |
| `wordlevel.py` | 词层熵统计（注意 JSON 里是 nats，论文是 bit，×1.4427） |
| `lattice_rank.py` | 词格秩分析 |
| `make_fig.py` | 论文图表生成 |
| `t2s_reference.js` | 繁简转换的 JS 参考实现 |

## 运行前提

1. **数据布局**：核对 / 判分脚本假定在 `paper_experiments/` 目录下运行（`stimuli/`、`results/` 相对路径）。`evaluate_hf_benchmark.py` 不依赖这些本地文件，默认直接从 Hugging Face 下载 benchmark。
2. **API key**：论文跑数脚本从 `~/.llm_gateway/credentials.yaml` 读 `GATEWAY_ANTHROPIC_API_KEY`；网关地址在 `runner_core.py` 顶部。`evaluate_hf_benchmark.py` 则读取 `OPENAI_API_KEY`（可通过 `--api-key-env` 改环境变量名），只评测已有预测时不需要 API key。
3. **平台依赖**：`fold_t2s.py` 走 macOS Foundation 的繁简转换，换平台结果可能有个别差异——这是全包唯一依赖平台 API 的评分步骤。

## Hugging Face benchmark 端到端评测

### 1. 调用 OpenAI 兼容接口并判分

```bash
export OPENAI_API_KEY=...
python3 paper_experiments/scripts/evaluate_hf_benchmark.py \
  --model YOUR_MODEL \
  --base-url https://api.openai.com/v1 \
  --output-dir evaluation/YOUR_MODEL
```

默认会下载并评测全部三个 benchmark：`escape_bench_t1_t2_v1`（2,000 条）、`zero_solution_honeypot`（300 条）和 `multi_solution_honeypot`（300 条）。可用 `--benchmarks`、`--tier`、`--split`、`--limit` 做筛选；`--workers` 控制并发数；`--encoding` 选择 E1 或 E2（E1 仅适用于 Escape-Bench）。

### 2. 只判分已有预测

```bash
python3 paper_experiments/scripts/evaluate_hf_benchmark.py \
  --predictions predictions.jsonl \
  --output-dir evaluation/my-predictions
```

预测文件为 UTF-8 JSONL，每行至少包含 `id` 与 `response`，可选 `finish_reason` 和 `error`：

```json
{"id": "T1-1001", "response": "投我以木桃报之以琼瑶", "finish_reason": "stop"}
```

### 3. 输出与判分口径

命令会在输出目录写出：

- `predictions.jsonl`：模型输出（仅 API 模式）
- `scored.jsonl`：逐样本判分结果
- `metrics.json`：汇总指标、分 tier / split 结果与运行配置

判分口径：

- **Escape-Bench T1/T2**：复用 `analyze.py` 的汉字提取和归一化编辑距离；`NED ≤ 0.10` 记 `OK`，`≤ 0.40` 记 `PART`，其余记 `BAD`，并分别统计 `EMPTY`、`TRUNC`、`ERROR` 与 T1/T2、dev/test 分组。
- **多解蜜罐**：对每条样本的 6 个参考解分别计算 NED 并取最小值，再使用相同的 `OK / PART / BAD` 阈值。
- **零解蜜罐**：用可配置的 `--zero-abstain-regex` 识别明确拒答（`ABSTAINED`），其余非空回答记 `UNSUPPORTED`，并统计 `EMPTY / TRUNC / ERROR`。

API 模式会复用输出目录中已有的成功预测，支持断点续跑；传入 `--overwrite` 可重新生成。
