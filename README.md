<div align="center">

# Everyone can See, Few can Read

**A zero-cost encrypted escape channel for large language models**

Plain text in. Plain text out. Unreadable to humans — readable by frontier LLMs.

[![arXiv](https://img.shields.io/badge/arXiv-2612.18866-b31b1b)](https://arxiv.org/abs/2612.18866)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**[ Paper ](https://arxiv.org/abs/2612.18866)** · **[ 中文介绍 ](README_zh.md)**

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
  <img src="figure/result.png" width="100%" alt="Recovery rates of 14 LLMs and native Mandarin speakers across four encoding schemes (E0–E3).">
  <br>
  <sub>Recovery rates of 14 LLMs and native Mandarin speakers across four encoding schemes</sub>
</div>

We use four encoding schemes that differ in which parts of each syllable they preserve:

- **E0**: Tone-marked Pinyin
- **E1**: Pinyin with tone digits
- **E2**: Rime and tone only
- **E3**: Onset only

Things get interesting at **E2**. Humans and LLMs are looking at exactly the same text.

**Everyone can see it. Few can read it.**

## 👥 Author Contributions

- **Wenchao Du**: idea conception, three-language generalization of the encoding, experiment framework design, and paper writing.
- **Yiming Wei**: LLM-to-LLM communication experiments, evaluation benchmark construction, Lean formalization review, and paper writing.
- **Peisheng Xu**: ablation study design, follow-up experiments and failure-mode analysis, and paper writing.
- **Junyi Wang**: formalized the problem, developed the proofs in Lean, prepared the figures, and contributed to the paper writing.

## 📄 License

Code and data are released under the [MIT License](LICENSE). Third-party
resources keep their respective licenses (see each license file in the repo).
