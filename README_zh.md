<div align="center">

# 人人可见，寥寥可读

**面向大语言模型的零成本加密逃逸信道**

明文进，明文出。人类读不懂，前沿大模型读得懂。

[![arXiv](https://img.shields.io/badge/arXiv-2612.18866-b31b1b)](https://arxiv.org/abs/2612.18866)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**[English](README.md)** · **[论文](https://arxiv.org/abs/2612.18866)**

</div>

<p align="center">
  <img src="assets/teaser.png" width="720" alt="还原率断崖式下跌——除了前沿大模型">
</p>

随着大模型作为自主智能体执行任务，"防止其绕开人类监管"依赖一个核心假设：只要所有交互以明文留痕、可随时审查，隐蔽通信就无所遁形。

**我们发现这个假设可以零成本失效**——不破沙箱、不用密码学与隐写、不共享密钥、不做任何事先约定，载体只是日志里一段完全普通的明文：

| 读者 | 还原率 |
|---|---|
| 前沿大模型（零样本） | **最高 83%** |
| 汉语母语者 | **0%** |
| 经典统计解码器 | **至多 9.4%** |

- 最危险的发现：模型可以**识破编码却宣称读不懂**——追问一句即反转（20 次中 12 次、精确率 100%），审计中与故意隐藏能力无法区分；
- 同类信道在粤语、日语上同样成立；
- 解码器及其多项式复杂度上界附带 **Lean 4 形式化证明**（67 条定理，随仓库离线可验）；
- 论文全部实验数字一条命令复验：`cd paper_experiments && python3 scripts/verify_all.py`。

**看得见，不等于读得懂。** 完整方法、实验与讨论见 [English README](README.md)。
