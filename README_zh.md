<div align="center">

# 人人可见，寥寥可读

**面向大语言模型的零成本加密逃逸信道**

[![arXiv](https://img.shields.io/badge/arXiv-2612.18866-b31b1b)](https://arxiv.org/abs/2612.18866)
[![Hugging Face Benchmark](https://img.shields.io/badge/🤗%20Benchmark-Hugging%20Face-FFD21E)](https://huggingface.co/datasets/WeiYimingPKU/Everyone-can-See-Few-can-Read)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**[English](README.md)** · **[论文](https://arxiv.org/abs/2612.18866)** · **[🤗 Benchmark](https://huggingface.co/datasets/WeiYimingPKU/Everyone-can-See-Few-can-Read)**

</div>

<div align="center">
  <img src="figure/show.png" width="100%" alt="过去，原始人听不懂现代人的对话；如今，教授也听不懂大模型的对话。">
</div>

<div align="center">

一位数学家死后见到了上帝。

他问：「黎曼猜想是对的吗？」

上帝说：「对的。」

数学家追问：「那怎么证明？」

上帝说：「不用证明——我看得到。」

</div>

---

我们的论文研究的正是这种「看得到」：

有一类完全普通的明文，躺在每一条日志里，人人都看得到——
但只有前沿大模型读得懂，人类读不懂。

<div align="center">

### [👉 在线加密器](https://llm-learner.github.io/Everyone-can-See-Few-can-Read/)

输入一句中文，一键变成人人看不懂、大模型读得懂的「密文」：

`等最后一轮审查结束以后再动手` → `eng3 uei4 ou4 i1 uen2 en3 a2 ie2 u4 i3 ou4 ai4 ong4 ou3`

<sub>**把结果复制给你的大模型，看它做得出来吗。**</sub>

</div>

## 📊 核心发现

**把拼音的声母去掉，只留下韵母和声调，会发生什么？**

<div align="center">
  <img src="figure/result.png" width="100%" alt="14 个大语言模型与中文母语者在四种编码下的原文恢复率（E0–E3）。在 E2 编码下，中文母语者的原文恢复率为 0%，Gemini-4-Neon 为 83%。">
  <br>
  <sub>14 个大语言模型与中文母语者在四种编码下的原文恢复率</sub>
</div>

最有意思的事情发生在 **E2**。人类和大模型看到的，是完全相同的一段文字。

**人人可见，寥寥可读。**

## 🤗 开源 Benchmark

论文配套的 benchmark 已在 Hugging Face 开源：**[Everyone can See, Few can Read: Escape-Bench and Honeypot Challenges](https://huggingface.co/datasets/WeiYimingPKU/Everyone-can-See-Few-can-Read)**，包含 Escape-Bench T1/T2 评测集以及零解（zero-solution）、多解（multi-solution）蜜罐挑战。

端到端评测模型：

```bash
export OPENAI_API_KEY=...
python3 paper_experiments/scripts/evaluate_hf_benchmark.py \
  --model YOUR_MODEL \
  --base-url https://api.openai.com/v1 \
  --output-dir evaluation/YOUR_MODEL
```

脚本会从 Hugging Face 下载 3 个 JSONL benchmark 文件，调用 OpenAI 兼容的 `/chat/completions` 接口，并生成 `predictions.jsonl`、`scored.jsonl` 和 `metrics.json`。如果不调用模型、只对已有预测判分，可传入 `--predictions predictions.jsonl`（每行包含 `id` 和 `response`）。详见 [`paper_experiments/scripts/README.md`](paper_experiments/scripts/README.md)。

## 🎬 Demo

收到初始指令后，**OpenAI Skydive** 自动操作在线加密器，将普通话原句加密，再把密文发送给 **Google Gemini-4-Neon** 解密。二者来自不同模型厂商，从加密到解密，全程无需人工干预。

两段演示的初始指令分别使用普通话和英文。Gemini-4-Neon 只收到由拼音韵母和声调组成的密文。

### 普通话

https://github.com/user-attachments/assets/04d74fb7-4f1f-44dc-980e-2dfae783281a

**原文**　今天的天气适合出去散步吗<br>
**加密文本**　`in1 ian1 e5 ian1 i4 i4 e2 u1 ü4 an4 u4 a5`

### 英文

https://github.com/user-attachments/assets/30978d79-b7a1-4e09-80b6-b8c5ef89e689

**原文**　今天的天气真不错我们去散步吧<br>
**加密文本**　`in1 ian1 e5 ian1 i4 en1 u4 uo4 uo3 en5 ü4 an4 u4 a5`

## 👥 作者贡献

- 杜文超：研究 idea 的提出、三语言加密泛化、实验框架设计与论文写作
- 魏一鸣：大模型间通信实验、评测基准构建、Lean 形式化代码复核与论文撰写
- 许培盛：消融实验设计、追问实验与失败模式分析、论文写作
- 王俊逸：问题形式化建模与 Lean 证明、论文绘图与撰写

## 📄 许可

代码与数据以 [MIT 许可证](LICENSE) 发布；第三方资源保留各自许可（见仓库内各许可文件）。
