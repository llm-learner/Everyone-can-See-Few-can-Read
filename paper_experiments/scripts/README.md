# 评测脚本

论文《Everyone can See, Few can Read》的全部评测脚本，共 24 个文件。

## 文件分类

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

1. **数据布局**：核对 / 判分脚本假定在 `paper_experiments/` 目录下运行（`stimuli/`、`results/` 相对路径）。
2. **API key**：跑数脚本从 `~/.llm_gateway/credentials.yaml` 读 `GATEWAY_ANTHROPIC_API_KEY`；网关地址在 `runner_core.py` 顶部。
3. **平台依赖**：`fold_t2s.py` 走 macOS Foundation 的繁简转换，换平台结果可能有个别差异——这是全包唯一依赖平台 API 的评分步骤。
