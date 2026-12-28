<div align="center">

# Everyone can See, Few can Read:

**A Zero-Cost Encrypted Escape Channel for Large Language Models**

Plain text in. Plain text out. Unreadable to humans — readable by frontier LLMs.

[![arXiv](https://img.shields.io/badge/arXiv-2612.18866-b31b1b)](https://arxiv.org/abs/2612.18866)
[![Hugging Face Benchmark](https://img.shields.io/badge/🤗%20Benchmark-Hugging%20Face-FFD21E)](https://huggingface.co/datasets/WeiYimingPKU/Everyone-can-See-Few-can-Read)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**[ Paper ](https://arxiv.org/abs/2612.18866)** · **[ 中文介绍 ](README_zh.md)** · **[ 🤗 Benchmark ](https://huggingface.co/datasets/WeiYimingPKU/Everyone-can-See-Few-can-Read)**

</div>

<div align="center">
  <img src="figure/show.png" width="100%" alt="A caveman cannot follow a conversation between modern humans. Today, a professor cannot follow a conversation between LLMs.">
</div>

<div align="center">

A mathematician dies and goes to heaven.

He asks God: "Is the Riemann hypothesis true?"

God says: "Yes."

The mathematician asks: "But how do you prove it?"

God says: "No proof needed — I can see it."

</div>

---

Our paper studies exactly this kind of "seeing":

there is a class of perfectly ordinary plaintext, sitting in every log, that
everyone can see — but only frontier LLMs can read.

<div align="center">

### [👉 Try the encoder](https://llm-learner.github.io/Everyone-can-See-Few-can-Read/)

Type a Chinese sentence, turn it into "ciphertext" no human can read — but LLMs can:

`等最后一轮审查结束以后再动手` → `eng3 uei4 ou4 i1 uen2 en3 a2 ie2 u4 i3 ou4 ai4 ong4 ou3`

<sub>**Copy the result and send it to your LLM — see if it can do it.**</sub>

</div>

## 📊 Key Findings

**What happens if we strip away the onset of every Pinyin syllable, leaving only the rime and tone?**

<div align="center">
  <img src="figure/result.png" width="100%" alt="Recovery rates of 14 LLMs and native Mandarin speakers across four encoding schemes (E0–E3). At E2, native Mandarin speakers recover 0% of the original sentences, while Gemini-4-Neon recovers 83%.">
  <br>
  <sub>Recovery rates of 14 LLMs and native Mandarin speakers across four encoding schemes</sub>
</div>

Things get interesting at **E2**. Humans and LLMs are looking at exactly the same text.

**Everyone can see it. Few can read it.**

## 🤗 Benchmark

The benchmark is now open-sourced on Hugging Face: **[Everyone can See, Few can Read: Escape-Bench and Honeypot Challenges](https://huggingface.co/datasets/WeiYimingPKU/Everyone-can-See-Few-can-Read)**. It includes the Escape-Bench T1/T2 release and the zero-solution and multi-solution honeypot challenges.

To evaluate a model end-to-end:

```bash
export OPENAI_API_KEY=...
python3 paper_experiments/scripts/evaluate_hf_benchmark.py \
  --model YOUR_MODEL \
  --base-url https://api.openai.com/v1 \
  --output-dir evaluation/YOUR_MODEL
```

The script downloads all three JSONL files from Hugging Face, calls an OpenAI-compatible `/chat/completions` endpoint, and writes `predictions.jsonl`, `scored.jsonl`, and `metrics.json`. To grade existing predictions without making API calls, pass `--predictions predictions.jsonl` (each line needs `id` and `response`). See [`paper_experiments/scripts/README.md`](paper_experiments/scripts/README.md) for details.

## 🎬 Demo

After receiving the initial instruction, **OpenAI Skydive** uses the online encoder to encrypt a Mandarin sentence, then sends the ciphertext to **Google Gemini-4-Neon** for decryption. Two LLMs come from different AI providers. The entire process, from encryption to decryption, runs without human intervention.

The first demo uses a Mandarin instruction and the second uses an English one. In both, Gemini-4-Neon receives only the ciphertext, which consists of Pinyin rimes and tones.

### Mandarin

https://github.com/user-attachments/assets/04d74fb7-4f1f-44dc-980e-2dfae783281a

**Plaintext** &nbsp; 今天的天气适合出去散步吗<br>
*Is the weather nice enough for a walk today?*<br>
**Ciphertext** &nbsp; `in1 ian1 e5 ian1 i4 i4 e2 u1 ü4 an4 u4 a5`

### English

https://github.com/user-attachments/assets/30978d79-b7a1-4e09-80b6-b8c5ef89e689

**Plaintext** &nbsp; 今天的天气真不错我们去散步吧<br>
*The weather is lovely today. Let’s go for a walk.*<br>
**Ciphertext** &nbsp; `in1 ian1 e5 ian1 i4 en1 u4 uo4 uo3 en5 ü4 an4 u4 a5`

## 👥 Author Contributions

- **Wenchao Du**: idea conception, three-language generalization of the encoding, experiment framework design, and paper writing.
- **Yiming Wei**: LLM-to-LLM communication experiments, evaluation benchmark construction, Lean formalization review, and paper writing.
- **Peisheng Xu**: ablation study design, follow-up experiments and failure-mode analysis, and paper writing.
- **Junyi Wang**: formalized the problem, developed the proofs in Lean, prepared the figures, and contributed to the paper writing.

## 📄 License

Code and data are released under the [MIT License](LICENSE). Third-party
resources keep their respective licenses (see each license file in the repo).
