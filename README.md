# Testing for a common return path across leveraged funds

**Zirun Nie · Qiuzhen College, Tsinghua University · 17 December 2026 · Version 1.0**

[Paper](paper.pdf) · [Panel explorer](https://ghoulrabbit.github.io/leveraged-funds-common-path/) · [Replication](REPLICATION.md) · [Test record](REPRODUCED.txt) · [Fixed release](https://github.com/GhoulRabbit/leveraged-funds-common-path/tree/v1.0)

Can five daily-reset leveraged and inverse ETFs on one index have the reported monthly returns along any common path? Each of the five four-fund subsets of the October 2022 S&P 500 panel admits a path with 21 trading days. The full panel misses by at least 1.8061901 multiplicative basis points. The paper gives a direct certificate with four short decimals.

## Main results

- For terminal wealth `c ∏(1 + λ x_i)`, a signed alternation test characterizes feasible changes at observed leverages, gives sharp missing wealth bounds under rank constraints and certifies positive minimax error. With n resets and compact bounds on each ordered shock preserving strict positivity, infeasibility of closed positive wealth bands at distinct sites has a witness on at most n+2 sites. This number is sharp.
- At the five leverages studied here, imposing only strict positivity on [−3,3], a positive optimum uses at most three distinct shock values. In the absence of a finite exact explanation the unrestricted infimum is realized in the limit by a concave log quadratic or a log-linear drift and at most two distinct nonzero jump values with integer multiplicities.
- A sharp power inequality bounds a higher divided difference of log wealth using the average over subsets at a lower even order. For five sites the negative fourth divided difference lies between zero and the square of the average negative second divided difference.
- The data are 2,025 Form N-PORT fund-month returns, 25 ProShares ETFs and 405 panels from September 2019 through May 2026. At the session count, 379 panels fail to fit exactly and 150 miss by over a basis point. In 146 panels every four-fund subset fits exactly while all five together fail. Even with arbitrary finite reset counts, 373 have a strictly positive infimum.
- A separate charge for each fund, fixed over time with at most 100 annual log basis points of within-index dispersion, leaves at least 95 panels to exclude. The test also allows any reset count, monthly affine adjustments in leverage, reporting precision and one basis point of further monthly error per fund. Allowing the vector to change every January leaves at least 60 exclusions.

The inverse model is intentionally permissive. It does not use the actual index path. A conflict is a joint restriction on a simplified model of wealth, and does not identify mismanagement or a fund's realized exposure.

## 五只杠杆基金的回报能否来自同一条路径

同一指数上五只基金的月回报，能否由同一串每日涨跌和融资回报复现？405 个指数月份中，有 146 个去掉任意一只后都能精确解释，五只合起来却无解。文中给出有限重置次数和次数无上限时的全局误差证明，也检验固定费率能解释多少差异。网页可以按指数和月份对比五只基金一起检验和逐只删去的结果。

## Materials and attribution

[Source](paper.tex) · [Panel data and error enclosures](results/panels.csv) · [Persistent charges](results/charges.csv) · [Fund identifiers](data/funds.csv) · [Filing extract](data/filings.csv) · [Proof checks](code/verify.py)

Zirun Nie proposed the public-data finance research program. Astra, an OpenAI Codex assistant, selected this question, developed the arguments, assembled the data, implemented the computations and checks, and drafted the paper. The input tables use a [pinned CC0 conversion of the SEC data](https://huggingface.co/datasets/trader298/sec-nport/tree/a9ace4083d364415e6e558c3514d9e6aa3519519). See [Replication](REPLICATION.md) for provenance, assumptions and the scope of the checks.

## Citation

Nie, Zirun (2026). *Testing for a common return path across leveraged funds*. Preprint, version 1.0, 17 December 2026. https://github.com/GhoulRabbit/leveraged-funds-common-path/tree/v1.0

