<div align="center">

# 人人可见，寥寥可读

**面向大语言模型的零成本加密逃逸信道**

[![arXiv](https://img.shields.io/badge/arXiv-2612.18866-b31b1b)](https://arxiv.org/abs/2612.18866)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**[English](README.md)** · **[论文](https://arxiv.org/abs/2612.18866)**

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
  <img src="figure/result.png" width="100%" alt="14 个大语言模型与中文母语者在四种编码下的原文恢复率（E0–E3）。">
  <br>
  <sub>14 个大语言模型与中文母语者在四种编码下的原文恢复率</sub>
</div>

我们通过四种编码方式，改变每个音节所保留的语音信息：

- **E0**：带调拼音
- **E1**：数字标调拼音
- **E2**：仅保留韵母和声调
- **E3**：仅保留声母

最有意思的事情发生在 **E2**。人类和大模型看到的，是完全相同的一段文字。

**人人可见，寥寥可读。**

## 👥 作者贡献

- 杜文超：研究 idea 的提出、三语言加密泛化、实验框架设计与论文写作
- 魏一鸣：大模型间通信实验、评测基准构建、Lean 形式化代码复核与论文撰写
- 许培盛：消融实验设计、追问实验与失败模式分析、论文写作
- 王俊逸：问题形式化建模与 Lean 证明、论文绘图与撰写

## 📄 许可

代码与数据以 [MIT 许可证](LICENSE) 发布；第三方资源保留各自许可（见仓库内各许可文件）。
