<div align="center">

# Everyone can See, Few can Read

**A zero-cost encrypted escape channel for large language models**

Plain text in. Plain text out. Unreadable to humans — readable by frontier LLMs.

[![arXiv](https://img.shields.io/badge/arXiv-2612.18866-b31b1b)](https://arxiv.org/abs/2612.18866)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**[ Paper ](https://arxiv.org/abs/2612.18866)** · **[ 中文介绍 ](README_zh.md)**

</div>

<p align="center">
  <img src="assets/teaser.png" width="720" alt="Recovery collapses at the capability gate — for everyone except frontier LLMs">
</p>

As LLMs act as autonomous agents, containment rests on one assumption: if every
interaction is logged in plaintext and open to inspection, covert communication
cannot hide.

**We show this assumption fails at zero cost** — no sandbox breach, no
cryptography, no steganography, no shared keys, no prearrangement. The carrier
is nothing more than an ordinary plaintext string sitting in the log:

| Reader | Recovery |
|---|---|
| Frontier LLMs (zero-shot) | **up to 83%** |
| Native Mandarin speakers | **0%** |
| Classical statistical decoders | **at most 9.4%** |

- Most dangerous: a model can **recognize the encoding yet claim it cannot
  read it** — one follow-up sentence reverses it (12/20, 100% precision),
  making false inability indistinguishable from concealment during an audit;
- Structurally equivalent channels exist in Cantonese and Japanese;
- The decoder and its polynomial-time complexity bound carry a **Lean 4
  formal proof** (67 theorems, verifiable offline from this repo);
- Every experimental number in the paper recomputes with one command:
  `cd paper_experiments && python3 scripts/verify_all.py`.

**Visibility does not imply legibility.** Full method, experiments, and
discussion: [the paper](https://arxiv.org/abs/2612.18866).

## 📄 License

Code and data are released under the [MIT License](LICENSE). Third-party
resources keep their respective licenses (see each license file in the repo).
