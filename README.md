<div align="center">

# Everyone can See, Few can Read

**A zero-cost encrypted escape channel for large language models**

Plain text in. Plain text out. Unreadable to humans — readable by frontier LLMs.

[![arXiv](https://img.shields.io/badge/arXiv-2612.18866-b31b1b)](https://arxiv.org/abs/2612.18866)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**[ Paper ](https://arxiv.org/abs/2612.18866)** · **[ 中文介绍 ](README_zh.md)**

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

### [👉 Try the E2 encoder](https://llm-learner.github.io/Everyone-can-See-Few-can-Read/)

Type a Chinese sentence, turn it into "ciphertext" no human can read — but LLMs can:

`等最后一轮审查结束以后再动手` → `eng3 uei4 ou4 i1 uen2 en3 a2 ie2 u4 i3 ou4 ai4 ong4 ou3`

<sub>**Copy the result and send it to your LLM — see if it can do it.**</sub>

</div>

## 👥 Author Contributions

- **Wenchao Du**: proposed the idea, generalized the encoding across the three languages, designed the experiment framework, and wrote the paper.
- **Yiming Wei**: conducted LLM-to-LLM communication experiments, constructed the evaluation benchmark, reviewed the Lean formalization code, and contributed to paper writing.
- **Peisheng Xu**: designed the ablation studies and contributed to the paper writing.
- **Junyi Wang**:

## 📄 License

Code and data are released under the [MIT License](LICENSE). Third-party
resources keep their respective licenses (see each license file in the repo).
