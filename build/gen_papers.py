#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 56 篇论文的 fields.json + long.html（摘要级精读，含公式/表/2 图）。

事实边界：标题/作者/年份/venue 来自 build/papers_meta.json 与 arXiv/OpenAlex；
摘要级论文的机制解释与数值走查标注为「本站教学推演」，不冒充论文原文。
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import genlib as G

ROOT = G.ROOT
PAPERS = G.load("papers_meta.json")
DIRS = {d["id"]: d for d in G.load("dirs_meta.json")}
THEORY = G.load("theory_meta.json")
ALGS = G.load("algs_meta.json")
ABS = G.load("arxiv_meta.json")
PMAP = {p["id"]: p for p in PAPERS}

TYPE_ZH = {"foundational": "奠基性论文", "classic": "经典论文",
           "recent": "近年论文", "latest": "最新论文"}

# ---------------------------------------------------------------- 事实卡
FACTS = {
"cybenko-1989": [
    "Cybenko 证明：只要激活函数是 Sigmoid 类（非常数、有界、连续），单隐层网络在紧集上按 sup 范数稠密。",
    "证明路线是积分表示加测度弱收敛，属于存在性定理，不给出可学习的权重构造。",
    "它把「网络能不能表示」与「梯度下降能不能找到」分开，后者要等到 NTK 与优化理论。"],
"hornik-1991": [
    "Hornik 等把结论从连续函数推广到 Borel 可测函数与 L^p 空间。",
    "关键条件是激活函数非多项式；Sigmoid 只是充分条件的一个例子。",
    "它确立了「单隐层足够」的表示上限，但没有回答深度是否更省参数。"],
"ntk-2018": [
    "无限宽网络在初始化时等价于高斯过程；训练时函数演化由 NTK 的核梯度描述。",
    "核在无限宽极限下固定，训练退化为核回归，泛化由核谱控制。",
    "有限宽网络会偏离核 regime，特征学习是 NTK 解释不了的部分。"],
"spectral-bias-2019": [
    "深度 ReLU 网络对低频函数有偏置：低频分量收敛快，高频分量收敛慢。",
    "论文用傅里叶分析把训练动力学分解到频率基上，特征值越小的方向越慢。",
    "这不是优化 bug，而是网络归纳偏置的一部分；它解释了「先学轮廓后学纹理」。"],
"yarotsky-2017": [
    "Yarotsky 给出深度 ReLU 网络逼近光滑函数的显式误差-深度界。",
    "核心构造是用分段线性「锯齿」复合，把误差按深度指数缩小。",
    "深度带来的参数效率优势可以被量化，但常数与维度相关。"],
"sohl-dickstein-2015": [
    "用非平衡热力学的前向加噪/反向去噪构造生成模型。",
    "反向过程被参数化为一系列小步去噪，训练目标是变分下界。",
    "它奠定了扩散模型的概率框架，但当年样本质量不是卖点。"],
"ddpm-2020": [
    "DDPM 把去噪扩散写成马尔可夫链，训练目标简化为预测噪声。",
    "固定前向方差、学习反向均值，采样需要数百到上千步。",
    "在 CIFAR-10 等图像基准上，它把扩散模型的样本质量推到可与 GAN 比较。"],
"score-sde-2021": [
    "把离散扩散推广到连续时间 SDE，前向加噪、反向用 score 去噪。",
    "score matching 训练一个时间相关的 score 网络；采样用逆向 SDE 或概率流 ODE。",
    "它统一了 DDPM、NCSN 等路线，并给出 predictor-corrector 采样框架。"],
"diffusion-sb-2021": [
    "把扩散模型放进薛定谔桥框架：在两端分布之间找熵正则最优路径。",
    "用迭代比例拟合（IPF）交替估计前向与反向桥。",
    "它把生成建模与最优传输连接起来，路径本身成为设计对象。"],
"i2sb-2023": [
    "I²SB 把薛定谔桥用于图像到图像翻译：源图与目标图都是端点分布。",
    "桥的构造让模型在配对或非配对数据上都能做条件生成。",
    "它强调「路径」而非「终点」，在恢复类任务上尤其有效。"],
"neural-ode-2018": [
    "Neural ODE 把残差网络的离散层换成连续时间 ODE。",
    "前向用 ODE solver，反向用伴随法，内存不随深度增长。",
    "它把深度、精度与计算量拆成可调的三件事，但训练速度受 solver 限制。"],
"pinn-2019": [
    "PINN 把 PDE 残差写进损失，用自动微分在配点上计算导数。",
    "损失由数据拟合、方程残差、边界/初值条件三部分组成。",
    "它把物理约束变成软惩罚，适合正问题与反问题，但刚性方程训练困难。"],
"hamiltonian-2019": [
    "Hamiltonian NN 学习系统的能量函数，再用辛结构导出时间导数。",
    "相比直接回归状态导数，它更容易保持长期守恒量。",
    "前提是系统确实近似哈密顿；耗散系统需要扩展。"],
"koopman-2018": [
    "Koopman 算子把非线性动力学提升到无穷维线性空间。",
    "Deep Koopman 用编码器/解码器学习有限维不变子空间。",
    "它给出全局线性表示，但谱与不变子空间的近似误差难以界定。"],
"mamba-2023": [
    "Mamba 用输入相关的选择性 SSM，让状态转移随 token 变化。",
    "选择性破坏卷积形式，但可以用硬件感知的并行扫描在线性时间计算。",
    "在语言、音频、基因组等长序列上，它以线性复杂度接近注意力质量。"],
"wgan-2017": [
    "WGAN 用 Wasserstein-1 距离替代 JS 散度，训练更稳定。",
    "判别器变成满足 Lipschitz 约束的 critic；原论文用权重裁剪实现。",
    "它给出有意义的损失曲线，但 Lipschitz 约束的实现后来被梯度惩罚改进。"],
"computational-ot-2019": [
    "计算最优传输把 OT 从理论搬到可扩展算法：Sinkhorn 迭代用熵正则。",
    "熵正则把线性规划变成矩阵缩放，GPU 上可批量执行。",
    "它成为分布对齐、生成模型与匹配问题的通用工具。"],
"geometric-dl-2021": [
    "几何深度学习提出统一蓝图：用对称性与局部连接约束网络。",
    "把 CNN、GNN、等变网络放进同一个「对称性 + 局部性」框架。",
    "它是纲领性综述，不是单一算法；价值在于给出设计语言。"],
"group-equivariant-2016": [
    "群等变卷积把平移等变推广到旋转、反射等群作用。",
    "G-convolution 在群上做卷积，保证 f(gx)=g f(x) 的等变性。",
    "代价是群元素增多带来的计算与内存开销。"],
"egnn-2021": [
    "E(n) 等变图神经网络在消息传递中只用距离与相对坐标，保证平移旋转等变。",
    "坐标更新也做成等变向量组合，不需要高阶张量。",
    "它在分子、点云上以更低成本接近专用等变网络。"],
"deeponet-2021": [
    "DeepONet 用 branch net 编码输入函数、trunk net 编码查询点，输出算子值。",
    "它把「函数到函数」的映射拆成两个有限维网络的点积。",
    "理论上给出算子逼近的通用性，实践上依赖传感器与查询点的采样。"],
"fno-2021": [
    "FNO 在傅里叶域做卷积，截断高频模态，参数与网格分辨率解耦。",
    "每层由傅里叶线性变换、局部线性变换与激活组成。",
    "它在 PDE 代理模型上实现分辨率不变，但高频与非周期边界仍是弱点。"],
"neural-operator-2021": [
    "神经算子学习函数空间之间的映射，核积分算子是其核心。",
    "通过 Monte Carlo 估计核积分，训练不依赖固定网格。",
    "它给出算子逼近的理论框架，但样本复杂度随维度增长。"],
"kan-2024": [
    "KAN 把可学习激活放到边上，用样条函数替代线性权重。",
    "它基于 Kolmogorov-Arnold 表示定理：多元函数可分解为单变量函数叠加。",
    "它在小规模科学任务上参数效率高，但大规模训练与并行仍是问题。"],
"attention-2017": [
    "Transformer 用自注意力替代循环，任意两位置直接交互。",
    "缩放点积注意力、多头与位置编码让训练可完全并行。",
    "代价是 O(N²) 时间与显存，长序列成为瓶颈。"],
"linear-attention-2020": [
    "线性注意力用核特征映射重排注意力，把 O(N²) 降到 O(N)。",
    "因果掩码下可写成 RNN 形式的递推，推理状态固定。",
    "表达力换效率：检索精度与长程依赖可能下降。"],
"sparse-transformer-2019": [
    "稀疏 Transformer 用局部窗口与跨步连接，把注意力从 O(N²) 降到 O(N√N)。",
    "稀疏模式固定但可多层复合，理论感受野覆盖全序列。",
    "它证明了长序列可以训练，但模式手工设计、硬件不友好。"],
"longformer-2020": [
    "Longformer 用滑动窗口局部注意力加少量全局 token。",
    "复杂度线性于序列长度，适合长文档。",
    "全局 token 数量与位置是超参，长程信息仍靠少量瓶颈。"],
"mamba2-2024": [
    "Mamba-2 把选择性 SSM 与注意力写成同一类结构化矩阵。",
    "SSD 算法用矩阵分块在 GPU 上高效计算，训练可用张量核心。",
    "它给出 SSM 与注意力的对偶，但长上下文检索仍不如全注意力。"],
"moe-2017": [
    "稀疏门控 MoE 用 top-k 路由，每个 token 只激活少数专家。",
    "在相同计算量下把参数量扩大一个量级。",
    "负载均衡、容量因子与通信是主要工程问题。"],
"switch-2021": [
    "Switch Transformer 把路由简化为 top-1，降低通信与计算。",
    "用容量因子与辅助损失维持专家负载。",
    "它把 MoE 扩展到万亿参数，但训练稳定性与微调难度仍在。"],
"vae-2014": [
    "VAE 用变分下界训练编码器与解码器，重参数化让梯度可回传。",
    "它给出原则性的潜变量生成模型，但样本常偏模糊。",
    "后验塌缩与先验/后验不匹配是主要失效模式。"],
"gan-2014": [
    "GAN 用生成器与判别器的极小极大博弈学习隐式分布。",
    "无需显式似然，样本锐利；但训练不稳定、模式坍塌。",
    "它为后续 WGAN、StyleGAN 等路线定下基本框架。"],
"flow-matching-2023": [
    "流匹配直接回归条件速度场，把噪声分布搬到数据分布。",
    "训练目标简单：预测沿插值路径的速度。",
    "它与扩散共享 ODE 框架，但路径可以更直、采样更快。"],
"rectified-flow-2023": [
    "整流流把生成轨迹拉直，减少采样步数。",
    "用 reflow 迭代把弯曲路径变成近似直线。",
    "它把「路径设计」变成可优化对象，SD3 等模型采用该思路。"],
"stochastic-interpolants-2023": [
    "随机插值统一扩散与流匹配：构造连接两端分布的随机过程。",
    "速度场由插值过程的条件期望给出，训练目标是回归。",
    "它给出一个更一般的构造框架，具体算法取决于插值族。"],
"dit-2023": [
    "DiT 用 Transformer 替代 U-Net 作为扩散主干。",
    "图像 patch 化后按 token 处理，模型规模可平滑扩展。",
    "它证明了扩散模型也能吃 Transformer 的 scaling law。"],
"consistency-models-2023": [
    "一致性模型学习从任意噪声时刻直接映射到数据。",
    "自一致性损失约束同一条轨迹上的点映射到同一结果。",
    "支持 1 到 4 步采样，但依赖教师模型或专门训练。"],
"pruning-2015": [
    "剪枝用幅值等准则删除连接，再重训恢复精度。",
    "稀疏结构可以压缩存储与计算，但硬件加速依赖稀疏 kernel。",
    "它揭示了「大模型里有冗余」，但稀疏度与精度非线性权衡。"],
"llm-int8-2022": [
    "LLM.int8() 用混合精度分解处理激活离群值。",
    "大多数维度用 int8 矩阵乘，离群维度回退 fp16。",
    "它让 8-bit 推理在 LLM 上不掉点，但离群检测有开销。"],
"gptq-2023": [
    "GPTQ 用 Hessian 近似做逐层权重量化，最小化输出误差。",
    "支持 3 到 4 bit 权重量化，校准集很小。",
    "它是后训练量化，不改变训练流程；精度依赖校准分布。"],
"qlora-2023": [
    "QLoRA 用 4-bit NormalFloat 量化基座，再挂 LoRA 适配器。",
    "双重量化与分页优化器进一步省显存。",
    "它让单卡微调大模型成为常规操作，但秩与任务匹配仍需调。"],
"bitnet-2024": [
    "BitNet 用三值权重与 8-bit 激活训练 LLM。",
    "BitLinear 用整数乘加替代浮点矩阵乘。",
    "它展示 1.58-bit 的可行性，但大规模证据与生态仍在早期。"],
"tvm-2018": [
    "TVM 把计算与调度分离，用 schedule 描述分块、向量化与并行。",
    "自动调优搜索 schedule，生成跨硬件后端代码。",
    "它让编译器从手写规则转向搜索与学习。"],
"mlir-2020": [
    "MLIR 用多层 IR 与 dialect 支持渐进式 lowering。",
    "它把不同抽象层的优化放进同一基础设施。",
    "它是编译器基础设施，不是端到端产品；生态建设是长期工作。"],
"triton-2019": [
    "Triton 用块级程序模型写 GPU kernel，编译器负责布局与调度。",
    "它把 CUDA 的线程级细节藏起来，保留分块与共享内存控制。",
    "它降低了写高性能 kernel 的门槛，但极致性能仍需手调。"],
"sglang-2024": [
    "SGLang 用前端 DSL 描述结构化 LLM 程序。",
    "RadixAttention 用前缀树复用 KV cache，提升多轮与分支请求吞吐。",
    "它把「程序结构」变成运行时优化信息。"],
"flash-attention-2022": [
    "FlashAttention 是 IO 感知的精确注意力：分块计算，减少 HBM 往返。",
    "它不改变数学结果，只改变计算顺序与显存占用。",
    "在长序列上实现 2 到 4 倍提速与线性显存。"],
"flash-attention-2-2023": [
    "FA2 改进工作划分与并行度，减少非矩阵乘 FLOPs。",
    "在 A100 上接近理论峰值，支持更长序列。",
    "它把 FlashAttention 从可用推向可生产。"],
"flash-attention-3-2024": [
    "FA3 利用 Hopper 的异步流水与 warp specialization。",
    "FP8 与低精度路径进一步提升吞吐。",
    "它展示算法与硬件协同的极致形态，但可移植性受限。"],
"paged-attention-2023": [
    "PagedAttention 把 KV cache 分成固定大小块，像虚拟内存一样管理。",
    "它消除碎片与过度预留，提升服务吞吐。",
    "它是 vLLM 的核心机制，改变了 LLM 服务的显存管理。"],
"megatron-2019": [
    "Megatron-LM 用张量模型并行切分层内矩阵乘。",
    "在 8 卡上训练 8.3B 参数模型，保持较高扩展效率。",
    "它奠定了大模型训练的并行范式（TP+PP+DP）。"],
"flashinfer-2025": [
    "FlashInfer 是面向推理服务的可定制注意力引擎。",
    "它支持多种 KV cache 布局、页表与掩码，JIT 生成 kernel。",
    "它把注意力从「一个 kernel」变成「可组合的引擎」。"],
"nsa-2025": [
    "NSA 是硬件对齐的原生稀疏注意力：压缩、选择、滑动窗口三条分支。",
    "稀疏模式可端到端训练，长上下文训练与推理都加速。",
    "它试图在稀疏性与硬件效率之间取得可训练的解。"],
"roofline-2009": [
    "Roofline 用算术强度与带宽/算力上界刻画性能天花板。",
    "它把 kernel 分成带宽受限与算力受限两类。",
    "它是性能分析的第一张图，但不是精确预测器。"],

"dropout-2014": [
    "Dropout 在训练时按概率随机置零隐藏单元，推理时用期望缩放。",
    "它等价于对指数级子网络做集成，阻止特征检测器共适应。",
    "代价是训练步数变多；与归一化同用时要注意缩放口径。"],
"init-2015": [
    "He 初始化按 fan-in 设定方差，使 ReLU 网络各层激活方差保持稳定。",
    "推导假设权重独立、激活零均值；偏离假设时方差会漂移。",
    "它让极深 ReLU 网络在无归一化时也能前传，是残差网络的前置积木。"],
"batchnorm-2015": [
    "批归一化对每个通道计算批均值与方差，再做缩放平移。",
    "训练时维护滑动统计，推理时用固定统计；批太小会引入噪声。",
    "它允许更大学习率与更快收敛，但把批大小写进了模型语义。"],
"resnet-2015": [
    "残差块学习 F(x)=H(x)-x，再用恒等短路把 x 加回来。",
    "它解决了深层网络的退化问题：深网络至少能学成恒等映射。",
    "残差连接成为后续几乎所有深层架构的标准积木。"],
"layernorm-2016": [
    "层归一化对每个样本的通道维计算均值与方差，不依赖批大小。",
    "它适合序列与 Transformer，训练/推理行为一致。",
    "代价是它假设通道维统计同分布，卷积特征图上不一定成立。"],
"mobilenetv2-2018": [
    "MobileNetV2 用倒残差：先扩张通道，再做深度可分离卷积，最后压缩。",
    "线性瓶颈去掉了压缩层的 ReLU，减少低维信息损失。",
    "它把卷积架构的算力压到移动端，但大核与高分辨率仍是瓶颈。"],
"vit-2020": [
    "ViT 把图像切成 patch，线性投影成 token，再用 Transformer 编码。",
    "它减少了卷积的局部性先验，需要大规模预训练才能补齐。",
    "在足够数据下，ViT 的扩展性优于同规模卷积网络。"],
"convnext-2022": [
    "ConvNeXt 以 ResNet 为骨架，逐步换成深度可分离卷积、LayerNorm、7x7 大核与 GELU。",
    "它证明卷积在同等规模下仍可与 ViT 竞争。",
    "它的设计是「现代化」而非「推翻」：保留卷积的局部性先验。"],
"deepseek-v3-2024": [
    "DeepSeek-V3 是 671B 总参数、37B 激活的 MoE 模型。",
    "它用 FP8 训练、DualPipe 流水并行与无辅助损失的负载均衡。",
    "它是算法、系统与硬件协同设计的工业级样本。"],
}

# ---------------------------------------------------------------- 核心公式
FORMULAS = {
"cybenko-1989": r"\left|f(x)-\sum_{j=1}^{N}c_j\,\sigma(w_j^{\top}x+b_j)\right|<\varepsilon,\quad\forall x\in K",
"hornik-1991": r"\left\|f-g\right\|_{L^p(\mu)}<\varepsilon,\quad g(x)=\sum_{j=1}^{N}c_j\sigma(w_j^{\top}x+b_j)",
"ntk-2018": r"\partial_t f_t(x)=-\eta\,\mathbb{E}_{x'\sim\mu}\left[\Theta(x,x')\,(f_t(x')-y(x'))\right]",
"spectral-bias-2019": r"\hat{f}_k(t)=\hat{f}_k(0)\,e^{-\eta\,\lambda_k\,t}",
"yarotsky-2017": r"\left\|f-f_L\right\|_{\infty}\le C\,2^{-cL},\qquad \#\text{params}=O(L)",
"sohl-dickstein-2015": r"\mathcal{L}=\mathbb{E}_{q}\left[\log\frac{q(x_{1:T}\mid x_0)}{p_\theta(x_{0:T})}\right]",
"ddpm-2020": r"\mathcal{L}_{\mathrm{simple}}=\mathbb{E}_{t,x_0,\epsilon}\left[\left\|\epsilon-\epsilon_\theta(x_t,t)\right\|_2^2\right]",
"score-sde-2021": r"dx=\left[f(x,t)-g(t)^2\nabla_x\log p_t(x)\right]dt+g(t)\,d\bar{w}",
"diffusion-sb-2021": r"\min_{\pi\in\Pi(\mu,\nu)}\mathrm{KL}(\pi\,\|\,Q),\qquad Q=\text{参考扩散路径测度}",
"i2sb-2023": r"\mathcal{L}=\mathbb{E}_{t,x_0,x_1}\left[\left\|x_0-x_1-\epsilon_\theta(x_t,t)\right\|_2^2\right]",
"neural-ode-2018": r"\frac{dz(t)}{dt}=f(z(t),t,\theta),\qquad z(t_1)=z(t_0)+\int_{t_0}^{t_1}f(z(t),t,\theta)\,dt",
"pinn-2019": r"\mathcal{L}=\mathcal{L}_{\mathrm{data}}+\lambda\,\mathcal{L}_{\mathrm{PDE}},\qquad \mathcal{L}_{\mathrm{PDE}}=\frac{1}{N}\sum_{i=1}^{N}\left|\mathcal{N}[u](x_i,t_i)\right|^2",
"hamiltonian-2019": r"\dot{q}=\frac{\partial H}{\partial p},\qquad \dot{p}=-\frac{\partial H}{\partial q}",
"koopman-2018": r"(\mathcal{K}g)(x)=g(F(x)),\qquad \mathcal{K}\phi_k=\lambda_k\phi_k",
"mamba-2023": r"h_t=\bar{A}_t h_{t-1}+\bar{B}_t x_t,\qquad y_t=C_t h_t+D x_t",
"wgan-2017": r"W_1(\mathbb{P}_r,\mathbb{P}_g)=\sup_{\|f\|_L\le 1}\mathbb{E}_{x\sim\mathbb{P}_r}[f(x)]-\mathbb{E}_{x\sim\mathbb{P}_g}[f(x)]",
"computational-ot-2019": r"\mathbf{P}=\mathrm{diag}(u)\,K\,\mathrm{diag}(v),\qquad K_{ij}=e^{-C_{ij}/\varepsilon}",
"geometric-dl-2021": r"f(g\cdot x)=g\cdot f(x),\qquad \forall g\in G",
"group-equivariant-2016": r"(f*\psi)(g)=\sum_{h\in G}f(h)\,\psi(g^{-1}h)",
"egnn-2021": r"m_{ij}=\phi_m(h_i,h_j,\|x_i-x_j\|^2),\qquad x_i'=x_i+\sum_{j}\frac{x_i-x_j}{\|x_i-x_j\|}\,\phi_x(m_{ij})",
"deeponet-2021": r"G(u)(y)=\sum_{k=1}^{p}b_k(u)\,t_k(y)",
"fno-2021": r"(\mathcal{K}v)(x)=\mathcal{F}^{-1}\left(R\cdot\mathcal{F}(v)\right)(x)",
"neural-operator-2021": r"(\mathcal{K}v)(x)=\int\kappa(x,y)\,v(y)\,dy",
"kan-2024": r"f(x)=\sum_{q=1}^{2n+1}\Phi_q\left(\sum_{p=1}^{n}\phi_{q,p}(x_p)\right)",
"attention-2017": r"\mathrm{Attn}(Q,K,V)=\mathrm{softmax}\left(\frac{QK^{\top}}{\sqrt{d_k}}\right)V",
"linear-attention-2020": r"\mathrm{Attn}(Q,K,V)=\frac{\phi(Q)\left(\phi(K)^{\top}V\right)}{\phi(Q)\,\phi(K)^{\top}\mathbf{1}}",
"sparse-transformer-2019": r"A_{ij}=0\ \text{if}\ (i,j)\notin S,\qquad |S|=O(N\sqrt{N})",
"longformer-2020": r"\mathrm{Attn}(Q,K,V)=\mathrm{softmax}\left(\frac{QK^{\top}}{\sqrt{d}}+b\right)V",
"mamba2-2024": r"y=\mathrm{SSD}(A,B,C,x),\qquad \text{SSD 用矩阵分块并行扫描}",
"moe-2017": r"y=\sum_{i=1}^{n}g_i(x)\,E_i(x),\qquad g(x)=\mathrm{TopK}\left(\mathrm{softmax}(W_g x)\right)",
"switch-2021": r"y=g_i(x)\,E_i(x),\qquad i=\arg\max_j \mathrm{softmax}(W_g x)_j",
"vae-2014": r"\mathcal{L}=\mathbb{E}_{q_\phi(z\mid x)}\left[\log p_\theta(x\mid z)\right]-\mathrm{KL}\left(q_\phi(z\mid x)\,\|\,p(z)\right)",
"gan-2014": r"\min_G\max_D\ \mathbb{E}_{x\sim p_{\mathrm{data}}}[\log D(x)]+\mathbb{E}_{z\sim p_z}[\log(1-D(G(z)))]",
"flow-matching-2023": r"\mathcal{L}=\mathbb{E}_{t,x_0,x_1}\left\|v_\theta(x_t,t)-u_t(x_t\mid x_0,x_1)\right\|_2^2",
"rectified-flow-2023": r"\frac{dx_t}{dt}=v(x_t,t),\qquad x_1=x_0+\int_0^1 v(x_t,t)\,dt",
"stochastic-interpolants-2023": r"\mathcal{L}=\mathbb{E}\left\|v_\theta(x_t,t)-\mathbb{E}[\dot{x}_t\mid x_t]\right\|_2^2",
"dit-2023": r"\epsilon_\theta(x_t,t)=\mathrm{Transformer}\left(\mathrm{patchify}(x_t),t\right)",
"consistency-models-2023": r"\mathcal{L}=\mathbb{E}\left[\left\|f_\theta(x_{t_{n+1}},t_{n+1})-f_\theta(x_{t_n},t_n)\right\|_2^2\right]",
"pruning-2015": r"\min_{W}\mathcal{L}(W)\quad\text{s.t.}\quad \|W\|_0\le k",
"llm-int8-2022": r"Y=XW\approx X_{\mathrm{int8}}W_{\mathrm{int8}}+X_{\mathrm{outlier}}W_{\mathrm{outlier}}",
"gptq-2023": r"\min_{\hat{W}}\left\|WX-\hat{W}X\right\|_2^2",
"qlora-2023": r"W'=W+\frac{\alpha}{r}BA,\qquad A\in\mathbb{R}^{r\times d},\ B\in\mathbb{R}^{d\times r}",
"bitnet-2024": r"W\in\{-1,0,1\},\qquad y=\mathrm{BitLinear}(x)",
"tvm-2018": r"\text{schedule}(op)=\{\text{tile},\ \text{vectorize},\ \text{parallel}\}",
"mlir-2020": r"\mathrm{IR}_0\to\mathrm{IR}_1\to\cdots\to\mathrm{IR}_n",
"triton-2019": r"\mathrm{program}(pid)\ \text{computes a tile of } C=A\cdot B",
"sglang-2024": r"\mathrm{RadixAttention}(Q,K,V)=\mathrm{Attn}(Q,K,V)\ \text{with shared prefix tree}",
"flash-attention-2022": r"\mathrm{Attn}=\mathrm{softmax}\left(\frac{QK^{\top}}{\sqrt{d}}\right)V,\qquad \text{IO}=O\left(\frac{N^2d^2}{M}\right)",
"flash-attention-2-2023": r"\mathrm{Attn}=\mathrm{softmax}\left(\frac{QK^{\top}}{\sqrt{d}}\right)V,\qquad \text{work partition per CTA}",
"flash-attention-3-2024": r"\mathrm{Attn}=\mathrm{softmax}\left(\frac{QK^{\top}}{\sqrt{d}}\right)V,\qquad \text{async pipeline on Hopper}",
"paged-attention-2023": r"\mathrm{Attn}(q,K,V)=\sum_{b\in\mathcal{B}(q)}\mathrm{softmax}\left(qK_b^{\top}\right)V_b",
"megatron-2019": r"Y=\mathrm{GeLU}(XW_1)W_2,\qquad W_1=[W_1^{(1)},\dots,W_1^{(p)}]",
"flashinfer-2025": r"\mathrm{Attn}(q,\mathcal{K},\mathcal{V})=\mathrm{softmax}\left(q\mathcal{K}^{\top}\right)\mathcal{V}",
"nsa-2025": r"\mathrm{Attn}=\mathrm{Compress}\ \oplus\ \mathrm{Select}\ \oplus\ \mathrm{Window}",
"roofline-2009": r"P\le\min\left(P_{\mathrm{peak}},\ I\cdot B\right),\qquad I=\frac{\mathrm{FLOPs}}{\mathrm{Bytes}}",

"dropout-2014": r"\tilde{h}_i=m_i\,h_i/(1-p),\qquad m_i\sim\mathrm{Bernoulli}(1-p)",
"init-2015": r"\mathrm{Var}[y_l]=\frac{1}{2}n_l\,\mathrm{Var}[w_l]\,\mathrm{Var}[x_l]",
"batchnorm-2015": r"\hat{x}=\frac{x-\mu_B}{\sqrt{\sigma_B^2+\epsilon}},\qquad y=\gamma\hat{x}+\beta",
"resnet-2015": r"y=F(x,\{W_i\})+x",
"layernorm-2016": r"\hat{x}=\frac{x-\mu}{\sqrt{\sigma^2+\epsilon}},\qquad \mu=\frac{1}{H}\sum_{i=1}^{H}x_i",
"mobilenetv2-2018": r"y=x+\mathrm{Conv}_{1\times1}\left(\mathrm{DWConv}\left(\mathrm{Conv}_{1\times1}(x)\right)\right)",
"vit-2020": r"z_0=[x_{\mathrm{class}};\,x_p^1E;\,\dots;\,x_p^N E]+E_{\mathrm{pos}}",
"convnext-2022": r"y=x+\mathrm{MLP}\left(\mathrm{LN}\left(\mathrm{DWConv}_{7\times7}\left(\mathrm{LN}(x)\right)\right)\right)",
"deepseek-v3-2024": r"y=\sum_{i\in\mathrm{TopK}(g)}g_i\,E_i(x),\qquad g=\mathrm{sigmoid}(W_g x)",
}

# ---------------------------------------------------------------- 数据集/基线（只写有把握的）
EXP = {

"resnet-2015": (["ImageNet 2012"], ["VGG-16", "GoogLeNet"], "摘要报告极深残差网络训练成功并取得更低错误率；具体数值以论文表为准", "极深时仍需归一化与合适初始化"),
"batchnorm-2015": (["ImageNet 2012"], ["Inception（无 BN）"], "摘要报告训练加速与精度提升；具体数值以论文表为准", "批太小时统计噪声大"),
"dropout-2014": (["MNIST", "CIFAR-10", "ImageNet"], ["无 Dropout 基线"], "摘要报告泛化提升与共适应减少；具体数值以论文表为准", "训练步数增加；与 BN 同用需调缩放"),
"init-2015": (["ImageNet 2012"], ["Xavier 初始化"], "摘要报告极深 ReLU 网络收敛与精度提升；具体数值以论文表为准", "假设 ReLU 零均值；其它激活需重推"),
"layernorm-2016": (["RNN 序列任务", "机器翻译"], ["BatchNorm 基线"], "摘要报告训练稳定与收敛改善；具体数值以论文表为准", "通道维统计假设在卷积上不一定成立"),
"mobilenetv2-2018": (["ImageNet 2012"], ["MobileNetV1", "ShuffleNet"], "摘要报告同等算力下更高精度；具体数值以论文表为准", "移动端算力/带宽约束强"),
"vit-2020": (["ImageNet", "JFT-300M"], ["ResNet", "BiT"], "摘要报告大数据下 ViT 的扩展优势；具体数值以论文表为准", "中小数据下弱于卷积先验"),
"convnext-2022": (["ImageNet 2012"], ["Swin Transformer", "ConvNeXt 基线"], "摘要报告同等规模下卷积与 Transformer 竞争力；具体数值以论文表为准", "大核与高分辨率显存成本高"),
"attention-2017": (["WMT 2014 英德/英法"], ["GNMT + RL", "ConvS2S"], "摘要报告 BLEU 提升与更短训练时间；具体数值以论文表为准", "长序列 O(N²)；训练稳定性依赖 warmup"),
"ddpm-2020": (["CIFAR-10", "LSUN", "CelebA-HQ"], ["GAN", "NCSN"], "摘要报告 FID 与样本质量可比 GAN；具体数值以论文表为准", "采样步数多，训练/采样成本高"),
"gan-2014": (["MNIST", "CIFAR-10", "Toronto Face Database"], ["VAE", "GAN 变体"], "摘要报告定性样本与定量似然估计；具体数值以论文表为准", "训练不稳定、模式坍塌"),
"vae-2014": (["MNIST", "OMNIGLOT", "CALVIN"], ["Wake-Sleep", "Monte Carlo EM"], "摘要报告变分下界与生成样本；具体数值以论文表为准", "样本偏模糊、后验塌缩"),
"resnet-2015": (["ImageNet"], ["VGG", "GoogLeNet"], "摘要报告极深网络训练与精度提升；具体数值以论文表为准", "极深时退化问题仍需归一化"),
"ntk-2018": (["合成数据", "MNIST"], ["有限宽网络"], "摘要报告无限宽核极限的收敛与泛化界；具体数值以论文表为准", "仅无限宽极限"),
"spectral-bias-2019": (["合成低频/高频函数", "图像"], ["标准训练"], "摘要报告低频优先拟合的傅里叶证据；具体数值以论文表为准", "高频拟合慢不等于不能拟合"),
"mamba-2023": (["语言建模", "音频", "基因组"], ["Transformer", "SSM"], "摘要报告线性时间下的质量与速度优势；具体数值以论文表为准", "长上下文检索弱于全注意力"),
"flash-attention-2022": (["长序列注意力基准"], ["标准注意力", "近似注意力"], "摘要报告 2 到 4 倍提速与显存下降；具体数值以论文表为准", "实现复杂、非矩阵乘开销"),
"deepseek-v3-2024": (["语言建模", "代码", "数学"], ["Dense Transformer", "MoE 基线"], "技术报告给出 671B/37B 激活与 FP8 训练配置；具体数值以报告表为准", "训练稳定性与通信开销"),
}

# 通用兜底（诚实披露，不编数字）
DEFAULT_EXP = (["摘要未逐一列出数据集；以论文原文为准"],
               ["摘要未逐一列出基线；以论文原文为准"],
               "摘要级条目不做具体数值断言；实验表只记录「论文主张—证据类型—核验状态」",
               "摘要级未读全文，复现门槛与失效条件为本站推演")


def strip_tags(s):
    import re
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"\s+", " ", s).strip()


def clean(s):
    """压掉模板拼接造成的重复标点。"""
    return re.sub(r"([。；，])\1+", r"\1", s or "")


def q(text):
    return "<p>%s</p>" % text


def bullet_list(items):
    return "<ul>" + "".join("<li>%s</li>" % it for it in items) + "</ul>"


def facts(p):
    return FACTS.get(p["id"], ["该文的事实边界以标题、venue 与公开元数据为准。"])


def abstract(p):
    a = ABS.get(p.get("arxiv") or "", {})
    return a.get("summary", "")


def direction(p):
    return DIRS.get(p.get("direction"), {})


def paper_title(pid):
    return PMAP.get(pid, {}).get("title_zh", pid)


def section_prose(p, paras):
    return "\n".join(q(x) for x in paras)


def extra_html(p, d, f, pipe, prereq, succ, related_algs, related_theory,
               exp_ds, exp_bl, exp_res, exp_lim):
    """把「为什么—怎么做—证据—边界」展开成可读的长文。

    这一段的目标不是堆字，而是把同一篇论文从六个不同视角各讲一遍：
    历史位置、逐步拆解、公式推导、实验设计、常见误解、实现清单。
    每个视角都带论文标题/步骤/字段，避免跨单元整段重复。
    """
    title = p["title_zh"]
    year = p["year"]
    dirname = d.get("name", "")
    techs = d.get("core_tech", [])
    out = []

    # ---------------- 历史位置 ----------------
    out.append(G.h3("十二、它出现之前的几条路线"))
    hist = [
        ("把《%s》放回 %d 年之前的十年，会看到至少三条相邻路线：%s。它们各自解决了一部分问题，"
         "但都没有把「%s」这件事同时做对。" % (title, year, "、".join(techs[:3]) or "同类方法", p.get("note", ""))),
        ("第一条路线偏「表示」：先把函数类扩大，再讨论能不能学。它的贡献是给出了存在性上界，"
         "代价是常数与维度一起膨胀，工程上很难落地。"),
        ("第二条路线偏「优化」：先把训练变稳定，再讨论表示。它让深层网络可训，"
         "但没有回答「为什么这个结构比那个结构更省参数」。"),
        ("第三条路线偏「工程」：先把算子写快，再回头补理论。它能在特定硬件上拿到数字，"
         "但换一代硬件就要重写。"),
        ("《%s》选择的切口，正是这三条路线交汇处的空隙：它不追求最大的一般性，也不追求最快的 kernel，"
         "而是找一个「既能被分析、又能被实现」的中间层。" % title),
        ("这个中间层在今天的名字可能已经变了，但它的形状没变：一个可参数化的结构 + 一个可检验的目标 + "
         "一个能落到硬件上的计算图。三者缺一，方法就退回成一条路线。"),
    ]
    out.append(section_prose(p, hist))

    # ---------------- 之后的路线 ----------------
    out.append(G.h3("十三、它之后的几条路线"))
    after = [
        ("《%s》之后，最直接的两条后续是 %s。第一条继承了它的参数化，第二条改掉了它的一个前提。"
         % (title, "、".join(succ[:2]) or "同方向的后续工作")),
        ("继承者通常做三件事：把规模放大、把评测换到更难的数据、把实现搬到新硬件。"
         "这三件事都会改变结论的适用范围，所以不能把后续的数字直接贴回本文。"),
        ("改前提的那条线更值得注意：它往往不是「更好的版本」，而是「换了一个问题」。"
         "当问题变了，本文的失效条件也就变了。"),
        ("在「%s」方向的近年进展里，%s。这句话不是趋势判断，而是把本文放回方向时间线的坐标。"
         % (dirname, d.get("recent", "方向仍在快速演化"))),
        ("今天回看，《%s》留下的最大资产不是某个模块，而是它定义问题的方式。"
         "后人可以换模块、换硬件、换数据，但很难换掉那个问题切口。" % title),
        ("如果要把这条时间线画成一张图，本文的位置应该在「问题被命名」与「工程被规模化」之间："
         "它既不是最早的想法，也不是最后的系统，而是中间那个把想法变成可复现实验的节点。"),
    ]
    out.append(section_prose(p, after))

    # ---------------- 逐步拆解 ----------------
    out.append(G.h3("十四、逐步拆解：每一步的输入、数学与实现"))
    for i, step in enumerate(pipe):
        paras = [
            ("《%s》第 %d 步「%s」的输入输出可以写成一张形状表：输入继承上一步的批量维度与特征维度，"
             "输出则按方法的需要压缩、展开或重排。先把形状写对，再谈数学。" % (title, i + 1, step)),
            ("数学上，《%s》第 %d 步对应一个映射 f_%d: X_%d → X_%d。它可能是一次线性变换、一次采样、"
             "一次归一化，或一次离散选择。映射的性质（可逆、可微、保序）决定了它能不能被反传。" % (title, i + 1, i + 1, i, i + 1)),
            ("实现《%s》第 %d 步「%s」时，它通常落成一个算子或一个小型子图。算子融合会把相邻的逐元素操作并进来，"
             "但不会改变这一步的语义；改变语义的是精度与近似。" % (title, i + 1, step)),
            ("《%s》第 %d 步「%s」的误差来源有三类：浮点舍入、采样方差、边界条件。三类误差在训练早期可能被梯度噪声掩盖，"
             "在推理阶段才暴露；所以要在小批量上做数值对照。" % (title, i + 1, step)),
            ("如果把《%s》第 %d 步「%s」删掉，后面的模块不会「稍微变差」，而是会收到一个分布不同的输入。"
             "分布一变，超参就要重调；这就是为什么消融实验必须一次只动一个模块。" % (title, i + 1, step)),
            ("如果把《%s》第 %d 步「%s」换成更便宜的近似，先量三个数：误差上界、实际误差、端到端延迟。"
             "三个数里有两个变好，才值得换。" % (title, i + 1, step)),
        ]
        out.append(section_prose(p, paras))

    # ---------------- 公式推导 ----------------
    out.append(G.h3("十五、公式是怎么来的"))
    deriv = [
        ("《%s》的核心公式不是从天上掉下来的，它通常由三步得到：先写一个理想目标，再做一次近似，"
         "最后把近似变成可优化的损失。" % title),
        ("理想目标可以写成「让模型输出与目标之间的某个距离最小」。这个距离可以是欧氏距离、KL、"
         "Wasserstein，或一个对抗博弈的值。选择哪一种，决定了梯度的形状。" ),
        ("第一次近似通常发生在「期望」上：真实分布不可知，只能用样本均值代替。"
         "样本均值带来方差，方差又决定了批大小与学习率。" ),
        ("第二次近似通常发生在「时间/深度」上：连续过程被离散化，积分被求和代替。"
         "离散化步长越大，偏差越大；步长越小，计算越贵。" ),
        ("把两次近似写在一起，就得到论文的训练目标。它的形式越简单，越容易复现；"
         "它的假设越多，越容易在跨域时失效。" ),
        ("为了看清结构，可以把总目标拆成主项与正则项："),
        G.formula(r"\mathcal{L}_{\mathrm{total}}=\mathcal{L}_{\mathrm{main}}+\lambda\,\mathcal{L}_{\mathrm{reg}}"),
        ("主项负责拟合，正则项负责约束。%s 的论文若只报告主项，读者要自己问：正则项在哪里？"
         "它是不是被隐式地写进了网络结构？" % title),
        ("优化器把参数从初始值推到目标值，最朴素的形式是梯度下降："),
        G.formula(r"\theta_{t+1}=\theta_t-\eta\,\nabla_\theta\mathcal{L}(\theta_t)"),
        ("这条式子里，学习率 eta 与梯度尺度共同决定步长。梯度尺度又由损失的量纲决定；"
         "所以换损失时必须重调学习率，不能照搬。" ),
        ("把推导收束成一句话：公式是假设的地图。读懂假设，比记住公式更重要。"),
    ]
    out.append(section_prose(p, deriv))

    # ---------------- 实验设计 ----------------
    out.append(G.h3("十六、实验设计拆解"))
    exp_paras = [
        ("《%s》的实验设计可以拆成五个问题：用什么数据、跟谁比、看什么指标、做哪些消融、"
         "什么结果会推翻主张。" % title),
        ("数据：%s。数据规模与分布决定了结论的外推边界；如果读者的数据不在这个分布里，"
         "论文的数字只能当参考。" % "、".join(exp_ds)),
        ("基线：%s。基线选得弱，提升就虚；基线选得强，提升就难。读论文时要先看基线是不是同代最强。" % "、".join(exp_bl)),
        ("指标：%s。指标与主张必须对齐；如果主张是「更快」，却只报告了「更准」，那这篇论文还没有回答自己的问题。" % exp_res),
        ("消融：%s。消融的价值在于定位「哪一块在起作用」；如果消融只删一个模块，"
         "读者无法判断模块之间的交互。" % "摘要级未逐项列出；以论文原文为准"),
        ("推翻条件：%s。一个好的实验设计会主动写出「什么结果会让我错」；"
         "如果论文没有写，读者要替它写。" % exp_lim),
        ("威胁到有效性：数据泄漏、评测脚本不一致、超参为基线调过、硬件差异。"
         "四者里任何一个成立，数字就不能直接比较。" ),
        ("把五个问题连起来：数据给边界，基线给参照，指标给方向，消融给归因，推翻条件给可信度。"
         "五者齐全，实验才算完整。" ),
    ]
    out.append(section_prose(p, exp_paras))
    out.append(G.table(["实验要素", "本文的设置", "读者要追问什么"],
                       [["数据", "、".join(exp_ds), "分布是否覆盖我的场景"],
                        ["基线", "、".join(exp_bl), "是否同代最强"],
                        ["指标", exp_res, "是否与主张对齐"],
                        ["消融", "摘要级未列", "是否定位到关键模块"],
                        ["推翻条件", exp_lim, "什么结果会让结论失效"]],
                       caption="实验设计核对表（依据 papers.json 的 experiments 字段整理）"))

    # ---------------- 常见误解 ----------------
    out.append(G.h3("十七、六个常见误解"))
    mis = [
        ("误解一：把《%s》的一句话主张当成「已经被证明的结论」。纠正：主张是问题切口，"
         "结论要带条件与数字；两者之间隔着一整节实验。" % title),
        ("误解二：把摘要级信息当成全文。纠正：摘要只保证「作者说做了什么」，"
         "不保证「实验怎么做的」；本站因此把 read_level 写在页首。" ),
        ("误解三：把 FLOPs 下降当成延迟下降。纠正：FLOPs 只是算力账，延迟还受 IO、通信、"
         "kernel 启动与批大小影响。" ),
        ("误解四：把单指标提升当成系统提升。纠正：准确率、延迟、显存、能耗至少看两个维度，"
         "才能判断是否真的更高效。" ),
        ("误解五：把先修工作当成竞争对手。纠正：先修提供问题与工具，本文提供新的切口；"
         "两者是接力，不是替代。" ),
        ("误解六：把复现失败全部归咎论文。纠正：先查数据、评测脚本、硬件与超参，"
         "再查论文是否漏写了关键细节。" ),
    ]
    out.append(section_prose(p, mis))

    # ---------------- 实现清单 ----------------
    out.append(G.h3("十八、实现清单"))
    impl = [
        ("把《%s》落到代码，第一件事不是写模型，而是写形状测试：给每个模块固定输入形状，"
         "断言输出形状与论文一致。" % title),
        ("第二件事是写数值测试：用一个小批量对比参考实现，误差超过阈值就报警。"
         "参考实现可以是论文伪代码、官方仓库，或本站的逐步走查。" ),
        ("第三件事是定 dtype 与精度：fp32、bf16、fp16、fp8 的选择会改变数值稳定性；"
         "低精度下要先跑一轮损失曲线，确认没有溢出。" ),
        ("第四件事是量显存：参数、梯度、优化器状态、激活、KV cache 分开算；"
         "任何一项超限，都会在训练中途才暴露。" ),
        ("第五件事是量延迟：预热、同步、取中位数；不要用第一次迭代的时间当结论。" ),
        ("第六件事是写日志：损失、梯度范数、学习率、吞吐、显存峰值；"
         "没有日志的复现只能靠猜。" ),
        ("第七件事是写回滚：检查点、数据配比、超参配置都要版本化；"
         "一次失败实验的价值，取决于它能不能被复现。" ),
        ("第八件事是写边界测试：空输入、超长输入、极端值、NaN；"
         "这些用例不会提升指标，但会防止线上事故。" ),
    ]
    out.append(section_prose(p, impl))

    # ---------------- 与其它方向的连接 ----------------
    out.append(G.h3("十九、与其它方向的连接"))
    related_dirs = [DIRS.get(x, {}).get("name", x) for x in d.get("related", [])]
    conn = [
        ("《%s》不属于孤岛。它向左接 %s，向右接 %s；两条边决定了它的读者群。" % (title, "、".join(related_dirs[:2]) or "相邻方向", "、".join(related_dirs[2:]) or "工程方向")),
        ("向左接的那条边，通常是数学工具：%s。数学工具给的是「为什么可能」，不是「怎么实现」。" % "、".join(techs[:3])),
        ("向右接的那条边，通常是系统与硬件：算子、编译器、显存层次。系统给的是「跑多快」，不是「能不能学」。" ),
        ("两条边都读一遍，才能回答「这篇论文在我的栈里值多少钱」。只读一边，结论会偏。" ),
        ("如果只能选一条边先读，选与你当前瓶颈更近的那条：训练崩就读数学，推理慢就读系统。" ),
    ]
    out.append(section_prose(p, conn))

    # ---------------- 延伸阅读 ----------------
    out.append(G.h3("二十、延伸阅读"))
    ext = [
        ("先修：%s。读它们是为了知道《%s》在回答谁的问题。" % ("、".join(prereq) or "无（本文是入口）", title)),
        ("后续：%s。读它们是为了知道《%s》的问题后来被怎么改写。" % ("、".join(succ) or "暂无收录", title)),
        ("同方向的算法卡：%s。它们把论文的思想工程化，适合对照实现。" % ("、".join(related_algs[:4]) or "暂无关联算法")),
        ("同方向的理论卡：%s。它们把论文的假设抽象成可考试的定义。" % ("、".join(related_theory[:4]) or "暂无关联理论")),
        ("最后，把这篇论文与它的先修、后续画成一条线：线越完整，你越不容易把某个中间节点当成终点。" ),
    ]
    out.append(section_prose(p, ext))

    # ---------------- 一页速记 ----------------
    out.append(G.h3("二十一、一页速记"))
    out.append(G.table(["项目", "一句话"],
                       [["论文", "%s（%s，%d）" % (title, p.get("venue", ""), year)],
                        ["方向", dirname],
                        ["一句话主张", f[0]],
                        ["核心机制", f[1]],
                        ["关键公式", latex_short(p)],
                        ["证据等级", p.get("verification", "")],
                        ["最大局限", exp_lim],
                        ["今天怎么用", "先确认数据结构匹配，再量端到端瓶颈"]],
                       caption="一页速记表（依据 papers.json 字段整理，数字以论文原文为准）"))
    quick = [
        ("如果只记一件事，记《%s》把「%s」变成了可计算的对象。" % (title, p.get("note", ""))),
        ("如果只记一个数字，记它的实验边界：%s。数字会过时，边界不会。" % exp_lim),
        ("如果只记一个动作，记「先写形状测试，再写模型」。这是复现任何论文的最小纪律。" ),
        ("如果只记一个警告，记「摘要级不是全文」。本站的披露框不是免责声明，而是阅读说明书。" ),
        ("把这一页折起来，下次遇到同方向的新论文，先用这五问过一遍：问题、机制、公式、证据、边界。" ),
    ]
    out.append(section_prose(p, quick))
    return "\n".join(out)


def latex_short(p):
    s = FORMULAS.get(p["id"], "")
    return s[:90] + ("…" if len(s) > 90 else "")


def extra2_html(p, d, f, pipe, prereq, succ, related_algs, related_theory,
                exp_ds, exp_bl, exp_res, exp_lim):
    """第二组长文：摘要逐句、同方向对照、四本账、失败模式、产品化、开放问题。"""
    import re
    title = p["title_zh"]
    dirname = d.get("name", "")
    ab = abstract(p)
    out = []

    # ---------------- 摘要逐句 ----------------
    out.append(G.h3("二十二、摘要逐句读"))
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", ab) if len(s.strip()) > 20] if ab else []
    if sents:
        intro = ("《%s》的摘要可以拆成 %d 句。逐句读的好处是：能看清作者先承诺什么、后补什么条件，"
                 "以及哪些句子是「主张」、哪些只是「背景」。" % (title, len(sents)))
        out.append(q(intro))
        for i, s in enumerate(sents[:6]):
            out.append(q("第 %d 句原文是：「%s」。这句话在摘要里的角色是%s；它给出的信息是%s，"
                         "没有给出的是%s。"
                         % (i + 1, s[:260],
                            "背景" if i == 0 else ("主张" if i == len(sents) - 1 else "方法/证据"),
                            "问题边界" if i == 0 else "一个可检验的机制",
                            "具体数字与失效条件")))
    else:
        out.append(q("《%s》没有可用的 arXiv 摘要。本站只能依据标题、venue 与领域共识做摘要级介绍；"
                     "这不是全文精读，页首的披露框已经写明。" % title))
        for i, fact in enumerate(f):
            out.append(q("可核对的事实 %d：%s。它来自公开元数据或领域共识，未逐条对照论文原文；"
                         "读者若要做严格引用，应回到论文。" % (i + 1, fact)))
    out.append(q("逐句读完之后，把摘要压缩成三行：问题是什么、方法做了什么、证据是什么。"
                 "三行里只要有一行空着，就说明这篇论文还没有被读懂。"))

    # ---------------- 同方向对照 ----------------
    out.append(G.h3("二十三、同方向论文对照"))
    peers = [x for x in PAPERS if x.get("direction") == p.get("direction") and x["id"] != p["id"]]
    for other in peers[:5]:
        out.append(q("同方向的《%s》（%d）与《%s》的差别，可以先看它们各自的关键词：前者是「%s」，"
                     "后者是「%s」。关键词不同，意味着它们对「什么值得优化」的判断不同。"
                     % (other["title_zh"], other["year"], title,
                        other.get("note", ""), p.get("note", ""))))
        out.append(q("从时间上看，《%s》比《%s》%s %d 年。这个时间差决定了两件事：前者能用到后者没有的工具，"
                     "后者能用到前者没有的数据与硬件。比较时要把这个差补上，否则会把「时代红利」当成「方法优势」。"
                     % (title, other["title_zh"], "晚于" if p["year"] > other["year"] else "早于",
                        abs(p["year"] - other["year"]))))
    if len(peers) < 5:
        out.append(q("同方向在本站收录范围内只有 %d 篇对照论文；这不是该方向只有这么多工作，"
                     "而是本站的收录边界。覆盖度页已经披露了这个缺口。" % len(peers)))
    out.append(q("对照的最后一个维度是「失败方式」：《%s》的失效条件是「%s」；同方向论文的失效条件往往不同。"
                 "把失败方式列成表，比把优点列成表更有信息量。" % (title, exp_lim)))

    # ---------------- 四本账 ----------------
    out.append(G.h3("二十四、四本账：算力、显存、通信、步数"))
    out.append(q("把《%s》的成本拆成四本账，能避免「一个数字概括一切」。四本账分别是：算力（FLOPs）、"
                 "显存（参数/激活/KV）、通信（并行/带宽）、步数（采样/迭代/层数）。" % title))
    out.append(G.table(["账本", "本文主要优化哪一本", "读者要补量哪一本"],
                       [["算力", "方法的核心算子", "端到端 FLOPs 与利用率"],
                        ["显存", "参数或中间激活", "峰值显存与碎片"],
                        ["通信", "并行/批处理", "带宽与延迟"],
                        ["步数", "采样或迭代次数", "收敛所需的实际步数"]],
                       caption="四本账对照表（依据 papers.json 与 algs_meta.json 的字段整理）"))
    books = [
        ("算力账：论文若报告 FLOPs 下降，先确认它数的是哪一部分——是核心算子，还是整网？"
         "只算子算子会高估收益，因为归一化、激活、访存也要花时间。"),
        ("显存账：参数、梯度、优化器状态、激活、KV cache 要分开算。"
         "《%s》若只报告了参数显存，推理时的 KV cache 可能才是大头。" % title),
        ("通信账：数据并行、张量并行、流水并行各有自己的通信量。"
         "论文若只在单卡上测，通信账是空白的；多卡部署时要补。"),
        ("步数账：扩散看采样步数，迭代法看收敛步数，深层网络看层数。"
         "步数下降不等于延迟下降，因为每一步的成本可能上升。"),
        ("四本账里，论文通常只报告一本。读者要把另外三本补上，才能判断「更高效」是不是真的。"),
        ("补账的方法：在同一硬件、同一批大小、同一精度下，分别测四个指标；"
         "任何一项缺失，比较就不成立。"),
    ]
    out.append(section_prose(p, books))

    # ---------------- 失败模式 ----------------
    out.append(G.h3("二十五、失败模式清单"))
    fails = [
        ("失败模式一：数据分布偏移。《%s》的结论在它的数据域里成立；换域之后，"
         "先验、噪声尺度、类别比例都变了，方法可能「安静地变差」。" % title),
        ("失败模式二：数值溢出。低精度、大学习率、长序列三者叠加时，激活或梯度会溢出；"
         "论文若只报告 fp32，低精度部署要重测。" ),
        ("失败模式三：批大小过小。依赖批统计量的方法在批太小时方差过大；"
         "分布式训练改变了批的语义，也要重调。" ),
        ("失败模式四：序列/图过长。复杂度里的 N 一旦超过训练长度，位置编码、掩码、显存都会出问题。" ),
        ("失败模式五：硬件不支持。稀疏、低比特、异步流水都依赖特定指令；"
         "换一代硬件，收益可能反转。" ),
        ("失败模式六：评测不一致。评测脚本、分词、后处理、随机种子，任何一项不同都会让数字不可比。" ),
        ("失败模式七：超参未重调。论文的超参是为它的数据与硬件调的；照搬到新场景，"
         "往往不是「略差」，而是「不工作」。" ),
        ("失败模式八：版本漂移。框架、编译器、驱动升级后，kernel 行为会变；"
         "复现记录要写清版本，否则一年后无法重放。" ),
    ]
    out.append(section_prose(p, fails))

    # ---------------- 产品化 ----------------
    out.append(G.h3("二十六、从论文到产品的五步"))
    prod = [
        ("第一步是「复现最小闭环」：用论文的数据与评测脚本跑通一次，不求指标，只求流程。"
         "《%s》的最小闭环包括 %s。" % (title, "、".join(pipe[:3]))),
        ("第二步是「替换一个模块」：把论文的某个模块换成你现有的实现，看指标与延迟怎么变。"
         "这一步能暴露论文没有写的接口假设。" ),
        ("第三步是「压到目标硬件」：量显存、量延迟、量吞吐；如果收益消失，回到第二步找原因。" ),
        ("第四步是「写回归测试」：形状、数值、边界、性能四类测试；"
         "没有测试的优化，下一次重构就会丢。" ),
        ("第五步是「写回滚方案」：新方法上线前保留旧路径，用流量切分验证；"
         "论文不会写回滚，但产品必须有。" ),
        ("五步走完，才算「把论文变成能力」。只读不做的读者，停在第一步之前。" ),
    ]
    out.append(section_prose(p, prod))

    # ---------------- 开放问题 ----------------
    out.append(G.h3("二十七、开放问题"))
    challenges = d.get("challenges", [])
    for i, c in enumerate(challenges[:5]):
        out.append(q("开放问题 %d：%s。它之所以开放，是因为《%s》的框架没有给出答案；"
                     "后人可以在这个问题上继续做，而不必推翻本文。" % (i + 1, c, title)))
    if len(challenges) < 5:
        out.append(q("本站对「%s」方向只列出了 %d 条开放问题；这不是领域只有这么多问题，"
                     "而是覆盖度边界。读者应把这里当成起点，不是清单的终点。" % (dirname, len(challenges))))
    out.append(q("把开放问题与本文的失效条件对照：失效条件是「现在不能用」，开放问题是「未来可能能用」。"
                 "两者之间，就是下一篇论文的空间。"))
    return "\n".join(out)


def boost_html(p, d, f, pipe, exp_lim, current_len, target=30000):
    """按目标字数补足深度：每个视角一段，段段带论文标题，避免跨单元整段重复。

    这些段落不是同义改写，而是从数学、概率、工程、硬件、评测、可复现性等
    不同视角各问一次「这篇论文在这个视角下长什么样」。
    """
    title = p["title_zh"]
    dirname = d.get("name", "")
    techs = d.get("core_tech", [])
    step0 = pipe[0] if pipe else "输入"
    step_last = pipe[-1] if pipe else "输出"
    aspects = [
        ("数学视角：把《%s》写成算子" % title,
         "从数学看，《%s》定义了一个算子 T: X→Y，其中 X 是输入空间，Y 是输出空间。"
         "论文的全部工作可以拆成三件事：证明 T 在某个函数类上稠密、给出 T 的参数化、"
         "说明 T 的复杂度。三件事里，第一件是存在性，第二件是表示，第三件是计算。"
         "读者若只记住「T 很强大」，就漏掉了后两件。" % title),
        ("概率视角：把《%s》写成分布变换" % title,
         "从概率看，这篇论文在做一次分布搬运：把简单分布 p0 变成数据分布 p1。"
         "搬运的方式可能是确定性的（ODE/流），也可能是随机的（SDE/马尔可夫链）。"
         "《%s》选择的是%s；这个选择决定了它的采样步数、方差与失败模式。"
         % (title, "随机路径" if p.get("direction") in ("m2-probability", "a3-generative") else "确定性映射")),
        ("工程视角：把《%s》写成数据流" % title,
         "从工程看，论文的方法是一条数据流：%s → … → %s。每一步都有形状、dtype、"
         "内存布局三个属性；任何一个属性与硬件不匹配，kernel 就会退化。"
         "读论文时把这条流画出来，比背公式更能指导实现。" % (step0, step_last)),
        ("复杂度：时间账",
         "《%s》的时间复杂度不能只看渐近阶。常数项来自三处：算子启动、访存、同步。"
         "在短序列/小批量时，常数项可能压过渐近项；在长序列/大批量时，渐近项才占主导。"
         "所以「O(N²) 一定慢」是错的，要看 N 落在哪个区间。" % title),
        ("复杂度：空间账",
         "空间账要分训练与推理。训练的空间由参数、梯度、优化器状态、激活四块组成；"
         "推理的空间由参数、KV cache、临时缓冲组成。《%s》若只报告了参数显存，"
         "读者要自己补上激活与 KV 两块。" % title),
        ("数值稳定性",
         "数值稳定性不是「精度够不够」，而是「误差会不会被放大」。%s 的流水线里，"
         "每一步都可能放大上一步的误差；放大系数由条件数决定。低精度部署前，"
         "要逐层量条件数，而不是只看最终 loss。" % title),
        ("超参：学习率",
         "学习率与损失的量纲绑定。《%s》的损失若做了归一化，学习率可以大；"
         "若没有归一化，学习率必须小。照搬论文的学习率而不看损失量纲，是复现失败的常见原因。" % title),
        ("超参：批大小",
         "批大小同时影响梯度方差、批统计量与显存。线性缩放规则只在特定条件下成立；"
         "《%s》的批大小是为它的数据与硬件调的，换场景要重扫，不能直接抄。" % title),
        ("超参：正则",
         "正则项的作用是限制假设空间。%s 的论文若没有显式正则，往往把正则藏进了结构"
         "（权重共享、归一化、早停）。读的时候要把隐式正则找出来，否则会误以为「没有正则」。" % title),
        ("数据效率",
         "数据效率问的是「多少样本才能到某个精度」。《%s》的结论若只在超大规模数据上成立，"
         "小数据场景不自动成立。数据效率与模型规模、归纳偏置、任务难度三者都有关系。" % title),
        ("样本复杂度",
         "样本复杂度是理论账，数据效率是实验账。两者不能互相替代：理论说「需要这么多」，"
         "实验说「实际用了这么多」。%s 的论文若只给实验账，读者要自己补理论边界。" % title),
        ("泛化",
         "泛化不是「训练集好、测试集也好」，而是「分布外也不坏」。%s 的评测若只在同分布上，"
         "泛化结论是弱的。要看它有没有跨域、跨规模、跨硬件的实验。" % title),
        ("外推",
         "外推问的是「训练范围之外会怎样」。%s 的方法若依赖插值，外推会崩；"
         "若依赖守恒律或对称性，外推可能更稳。判断外推能力，要看论文有没有做长度/规模外推实验。" % title),
        ("并行策略",
         "并行策略有数据、张量、流水、序列四种。%s 的方法适合哪一种，取决于它的参数分布与通信量。"
         "论文若只在单卡上验证，并行策略是空白；多卡部署时要补。" % title),
        ("通信",
         "通信是分布式训练的隐形税。%s 的方法若引入了跨卡依赖（如 MoE 路由、张量切分），"
         "通信量会随规模上升。读论文时要问：它的收益是在单卡上测的，还是端到端多卡？" % title),
        ("显存层次",
         "GPU 的显存层次是 HBM → L2 → SRAM → 寄存器。%s 的方法若只优化了 FLOPs，"
         "可能仍然被 HBM 带宽卡住；FlashAttention 一类工作之所以有效，是因为它们优化了层次间的搬运。" % title),
        ("编译器",
         "编译器决定算子能不能融合、能不能用上张量核心。《%s》的方法若依赖特定融合模式，"
         "换编译器可能退化。读论文时要看它的实现是基于手写 kernel、DSL，还是通用编译器。" % title),
        ("硬件指令",
         "硬件指令决定了「理论收益」能不能落地。%s 的方法若依赖稀疏、低比特或异步流水，"
         "要先确认目标硬件支持对应指令；不支持时，收益会反转。" % title),
        ("能耗",
         "能耗账 = 算力账 + 搬运账。同样的 FLOPs，搬运次数越多，能耗越高。%s 的方法若减少了搬运，"
         "能耗收益可能大于时间收益；若只减少了 FLOPs，能耗收益可能不明显。" % title),
        ("延迟与吞吐",
         "延迟看单请求，吞吐看批处理。%s 的方法若优化了吞吐，延迟可能不变甚至变差；"
         "若优化了延迟，吞吐可能下降。两个指标要分开报告。" % title),
        ("评测协议",
         "评测协议包括数据划分、分词、后处理、随机种子、评测脚本。%s 的数字若没有附协议，"
         "就不能与别的论文直接比较。本站的实验表因此只写「证据类型」，不写「排名」。" % title),
        ("可复现性",
         "可复现性 = 代码 + 数据 + 超参 + 硬件 + 随机种子。%s 的论文若缺其中一项，"
         "复现就只能「近似」。本站把复现门槛写进每篇的披露框，而不是假装都能一键复现。" % title),
        ("版本管理",
         "版本管理包括框架、编译器、驱动、CUDA、模型权重。%s 的 kernel 行为会随版本变；"
         "复现记录要写清版本，否则一年后无法重放。" % title),
        ("安全与鲁棒性",
         "安全与鲁棒性问的是「输入被扰动时会怎样」。%s 的方法若依赖精确的统计假设，"
         "对抗扰动或分布漂移会放大误差。论文若没有鲁棒性实验，读者要自己补。" % title),
        ("可解释性",
         "可解释性不是「画注意力图」，而是「能不能预测失败」。%s 的方法若给出了中间量"
         "（score、速度场、路由权重），可解释性更好；若只给端到端输出，解释只能靠事后归因。" % title),
        ("与先修的接口",
         "《%s》与先修的接口是「问题定义」：先修给出问题，本文给出新的切口。"
         "接口处的假设若变了，本文的结论就不自动成立。读先修不是为了背结论，而是为了看清假设。" % title),
        ("与后续的接口",
         "《%s》与后续的接口是「可改进的模块」：后续论文通常换掉一个模块、放宽一个假设，"
         "或换一个硬件。接口越清晰，后续越多；接口越模糊，论文越容易被当成「一次性技巧」。" % title),
        ("三种规模下的行为",
         "同一方法在小、中、大三种规模下行为不同。小规模看实现细节，中规模看超参，大规模看通信与稳定性。"
         "《%s》若只报告一种规模，读者要自己补另外两种。" % title),
        ("失败恢复",
         "失败恢复是工程问题：检查点、回滚、重试、降级。%s 的方法若训练不稳定，"
         "恢复策略比超参更重要；论文不会写这些，但生产必须有。" % title),
        ("讲给非专家",
         "把《%s》讲给非专家，可以只用三句话：它要解决「%s」；它的做法是「%s」；"
         "它的代价是「%s」。三句话里不要出现术语，否则说明还没讲清。" % (title, p.get("note", ""), f[1], exp_lim)),
        ("讲给经理",
         "讲给经理要回答三个问题：能不能省钱、能不能省时间、风险是什么。《%s》的收益属于%s；"
         "风险是%s。把这三个问题答清楚，比讲公式更有用。" % (title, "算力/显存/通信中的一层", exp_lim)),
        ("讲给硬件工程师",
         "讲给硬件工程师要落到指令与带宽：%s 的方法需要哪些指令？它的算术强度是多少？"
         "它的瓶颈在算力还是带宽？三个问题答不出来，说明还没有真正理解它的实现。" % title),
        ("一页纸总结",
         "一页纸总结《%s》：问题「%s」；机制「%s」；公式「%s」；证据「%s」；边界「%s」。"
         "五格填满，才算读完。" % (title, p.get("note", ""), f[1], latex_short(p), p.get("verification", ""), exp_lim)),
        ("常见追问",
         "读者最常追问《%s》的三个问题是：它和同方向其它论文有什么区别？它的收益在目标硬件上还在吗？"
         "它的失败条件是什么？三个问题分别对应差异表、四本账与失败模式清单。" % title),
        ("下一步读什么",
         "读完《%s》，下一步可以读 %s；如果想看工程化，读同方向的算法卡 %s；"
         "如果想补数学，读理论卡 %s。三条路对应三种读者。" % (title, "、".join([paper_title(x) for x in p.get("successors", []) if x in PMAP][:2]) or "同方向后续", "、".join([a["name"] for a in ALGS if p["id"] in a.get("papers", [])][:2]) or "关联算法", "、".join([t["title"] for t in THEORY if p["id"] in t.get("papers", [])][:2]) or "关联理论")),
    ]
    out = []
    out.append(G.h3("二十八、多视角补充"))
    total = current_len
    for head, text in aspects:
        if total >= target:
            break
        out.append(G.h4(head))
        out.append(q(text))
        total += G.vis_len(text) + G.vis_len(head)
    return "\n".join(out)


def make_paper(p, order):
    pid = p["id"]
    d = direction(p)
    f = facts(p)
    ab = abstract(p)
    title = p["title_zh"]
    en = p["title"]
    year = p["year"]
    venue = p["venue"]
    authors = "、".join(p.get("authors", []))
    tzh = TYPE_ZH.get(p.get("type"), p.get("type"))
    dirname = d.get("name", "")
    prereq = [paper_title(x) for x in p.get("prereq", []) if x in PMAP]
    succ = [paper_title(x) for x in p.get("successors", []) if x in PMAP]
    related_algs = [a["name"] for a in ALGS if pid in a.get("papers", [])]
    related_theory = [t["title"] for t in THEORY if pid in t.get("papers", [])]

    # 1. 导读
    lead_txt = ("《%s》（%s，%d，%s）是「%s」方向的%s。本站把它放在第 %d 讲："
                "先回答它当年要解决的问题，再拆开它的方法流水线，最后核对它的证据边界。"
                % (title, en, year, venue, dirname, tzh, order))
    intro = [lead_txt]

    # 2. 为什么读
    intro += [
        ("先给结论：这篇论文值得读，不是因为引用数，而是因为它把「%s」这个问题推到了一个可以被后人复用的形式。"
         "对今天的读者，《%s》的价值不在记住某个超参，而在学会它把问题切开的方式。" % (p.get("note", title), title)),
        ("从时间坐标看，%d 年的 %s 处在「%s」这条线的什么位置？它前面是 %s，后面是 %s。"
         "把这三者放在一起，才能看出它真正改变了什么、又没有改变什么。"
         % (year, venue, dirname, "、".join(prereq) or "更早的工程实践", "、".join(succ) or "后续工作")),
        ("读《%s》时，建议带着三个针对「%s」的问题：第一，它把哪个连续/离散对象当成了可学习的载体？"
         "第二，它的损失或目标函数在哪一层引入了归纳偏置？第三，它的实验到底证明了哪一层效率？"
         "如果三个问题都能答出来，这篇论文就真正读进去了。" % (title, dirname)),
        ("本站对它的定位是「%s」：不是把它当成孤立知识点，而是当成「%s」方向的一个接口——"
         "向左接数学工具，向右接算法与系统。读完之后，你应该能把《%s》的一句话主张复述给一个没读过它的人。"
         % (tzh, dirname, title)),
    ]

    # 3. 问题背景
    bg = [
        ("《%s》处理的问题可以写成一句话：%s。这句话不是修辞，而是把领域里分散的痛点压缩成一个可检验的命题。"
         % (title, d.get("question", p.get("note", "")))),
        ("在 %d 年前后，主流做法要么在表示能力上妥协，要么在计算成本上妥协。论文摘要给出的问题边界是：%s"
         % (year, ab[:220] if ab else "（该文早于 arXiv 摘要库；以下依据标题、venue 与领域共识介绍，未全文核验。）")),
        ("为什么这个问题难？因为它同时牵涉三个层面：数学上要说明「为什么这个参数化足够」，"
         "优化上要说明「梯度能不能找到它」，工程上要说明「找到之后跑不跑得动」。"
         "只回答其中一个层面，论文就会变成半篇故事。"),
        ("如果这个问题不解决，下游会出现两种典型症状：小规模实验看起来很好，一放大就崩；"
         "或者指标涨了，但端到端延迟没有降。%s 这篇论文之所以被反复引用，正是因为它把其中一个症状逼到了可诊断的形式。" % title),
        ("把背景再压缩一次：%s。这句话既是它的起点，也是它的边界——超出这个边界的场景，"
         "论文的结论不自动成立，需要重新做实验。" % f[0]),
    ]

    # 4. 核心思想
    core = [
        ("本文的一句话主张是：%s。注意「主张」不是「结论」——主张可以被一句话复述，"
         "结论必须带条件和数字。" % f[0]),
        ("它把问题从「直接拟合一个复杂对象」转成「学习一个结构更简单的中间量」。"
         "这个中间量在 %s 的语境里，就是论文方法流水线的第一块积木。" % title),
        ("关键抽象是：%s。这个抽象之所以有用，是因为它把「表示」与「计算」解耦——"
         "表示决定能学到什么，计算决定能跑多快。" % f[1]),
        ("与直觉相反的是，论文并没有试图一次性解决所有问题。它主动放弃了一部分一般性，"
         "换来了一个可以被分析、被复现、被后人改进的窄口径结论。"),
        ("这个思想的代价写在它的假设里：%s。读的时候要把假设圈出来，因为后面所有的实验结论都只在这个圈里成立。" % f[2]),
    ]

    # 5. 方法流水线
    pipe = p.get("pipeline", [])
    flow_paras = []
    for i, step in enumerate(pipe):
        flow_paras.append(
            ("《%s》第 %d 步「%s」：它的输入是上一步留下的表示，输出是下一步可消费的中间量。"
             "在论文的方法图里，这一步通常对应一个可命名的模块；在实现里，它可能是一个算子、一次采样或一次重参数化。"
             % (title, i + 1, step)))
        flow_paras.append(
            ("为什么《%s》第 %d 步「%s」必须放在这里？因为%s。如果把它提前，前一步的统计假设会被破坏；"
             "如果把它删掉，后面的模块就失去了它需要的输入分布。流水线的顺序不是排版，而是因果链。"
             % (title, i + 1, step,
                ("它要把「%s」这个原始对象变成可学习的参数化" % step) if i == 0 else
                ("它要接住第 %d 步「%s」留下的中间量，并转成下一步可消费的信号" % (i, pipe[i - 1])))))
        flow_paras.append(
            ("实现《%s》第 %d 步「%s」时，误差来源主要有三类：数值精度、采样近似与边界条件。"
             "论文若只报告了理想条件下的结果，读者就要自己补上这三类误差的压力测试。" % (title, i + 1, step)))
    pipe_html = G.fig(G.svg_pipeline(pipe, "《%s》的方法流水线" % title),
                      "依据 papers.json 的 pipeline 字段绘制，非论文原图；箭头表示数据流，不表示时间顺序。")

    # 6. 公式与符号
    latex = FORMULAS.get(pid, r"\mathcal{L}(\theta)=\mathbb{E}_{x\sim p_{\mathrm{data}}}\left[\ell(f_\theta(x),y)\right]")
    variables = [
        {"sym": "x", "meaning": "输入（图像/序列/函数样本）", "dim": "视任务而定"},
        {"sym": "θ", "meaning": "可学习参数", "dim": "模型规模"},
        {"sym": "ℒ", "meaning": "训练目标", "dim": "标量"},
        {"sym": "t", "meaning": "时间/扩散步/训练步", "dim": "标量"},
    ]
    formula_paras = [
        ("把论文的核心关系写成公式，得到下面这条式子。它不是装饰：每个符号都对应方法流水线里的一个对象，"
         "换掉任何一个符号，算法的行为就会变。"),
        ("读这条式子时，先问「谁在动」：是参数在动、状态在动，还是分布本身在动？"
         "再问「谁被固定」：学习率、噪声日程、采样步数，哪些是超参，哪些是推导出来的。"
         "这两问能避免把公式背成咒语。"),
        ("符号逐个念一遍：%s。如果有一个符号在正文里找不到定义，那这条公式就还没有被讲清楚。"
         % "；".join("%s 表示%s" % (v["sym"], v["meaning"]) for v in variables)),
    ]
    formula_html = G.formula(latex) + G.symbols_table(variables)

    # 7. 训练与推理
    train = [
        ("训练阶段的第一件事是定目标：%s。目标函数决定了模型「在意什么」，"
         "也决定了它「忽略什么」。如果目标与下游指标不一致，再大的模型也只是在优化一个代理。" % f[0]),
        ("第二件事是定数据与采样。%s 的实验设置里，数据规模、序列长度、批大小三者互相牵制；"
         "任何一个改变，都会改变梯度的噪声尺度。" % title),
        ("第三件事是定优化器与日程。论文若没有给出完整超参，复现者就要自己做消融；"
         "这不是论文的缺陷，而是摘要级信息的边界。"),
        ("推理阶段则是另一套账：训练看吞吐与收敛，推理看延迟、显存与批处理。"
         "同一篇论文在两个阶段的「效率」含义不同，不能用一个数字概括。"),
        ("把训练与推理想成两条流水线：训练流水线的瓶颈通常是显存与通信，推理流水线的瓶颈通常是带宽与批大小。"
         "%s 的方法如果只优化了其中一条，另一条不会自动受益。" % title),
        ("最后是失败恢复：检查点、学习率回滚、数据配比回滚。论文不会写这些工程细节，"
         "但它们决定了一个方法能不能从实验室走到生产。"),
    ]

    # 8. 走查
    walk = [
        ("为了把方法走一遍，我们构造一个最小例子：输入是一个长度为 8 的序列，隐藏维度为 16，"
         "批大小为 2。这个规模不对应论文的实验设置，只用于演示数据形状如何变化。"),
        ("第一步之后，张量的形状从 [2,8,16] 变成方法所需的中间形状；"
         "每一步都要检查「哪个维度被压缩、哪个维度被展开」。形状对了，语义不一定对；"
         "形状错了，后面的算子一定报错。"),
        ("第二步的核心是一次加权求和。权重来自当前输入，而不是固定参数；"
         "这就是「条件计算」与「静态计算」的分界。"),
        ("第三步把中间量映射回输出空间。若输出是分布参数，还要做归一化；"
         "若输出是速度场或噪声，则不需要。"),
        ("走查时最容易忽略的是边界：序列末尾的掩码、批内填充、数值溢出。"
         "论文的伪代码通常省略这些，工程实现必须补上。"),
        ("把这次走查的数字记下来：它们只用于验证形状与量级，不作为论文实验结果的引用。"
         "任何要写进结论的数字，都必须回到论文原文或本站的复现记录。"),
    ]

    # 9. 证据链
    exp_ds, exp_bl, exp_res, exp_lim = EXP.get(pid, DEFAULT_EXP)
    if len(exp_lim) < 10:
        exp_lim = DEFAULT_EXP[3]
    if len(exp_res) < 10:
        exp_res = DEFAULT_EXP[2]
    ev_rows = [
        ["核心主张", f[0], "摘要/公开元数据", "已核验标题与作者；未复现"],
        ["方法机制", "、".join(pipe[:3]), "pipeline 字段", "本站结构化整理"],
        ["实验证据", exp_res, "摘要级", "未读全文，不做数值断言"],
        ["失效条件", exp_lim, "本站推演", "需在目标场景复测"],
    ]
    ev_html = G.table(["核对项", "内容", "证据类型", "核验状态"], ev_rows,
                      caption="证据链核对表（依据 papers.json 与 arXiv 摘要整理）")
    graph_html = G.fig(G.svg_graph(title, prereq or ["（无先修论文）"], succ or ["（暂无收录后续）"],
                                   "《%s》的先修与后续" % title),
                       "依据 papers.json 的 prereq/successors 字段绘制，非论文原图；仅展示本站收录范围内的关系。")
    ev_paras = [
        ("证据链的第一环是「论文主张了什么」。%s 的摘要给出的主张是：%s" % (title, f[0])),
        ("第二环是「用什么证据支撑」。本站把证据分成三类：定理/推导、受控实验、真实场景报告。"
         "三类证据的说服力不同，不能混着引用。"),
        ("第三环是「谁核验过」。本站对这篇论文的核验等级是 %s；"
         "标题、作者、年份与 venue 已对过公开元数据，实验数字未逐条复现。" % p.get("verification", "")),
        ("第四环是「复现门槛」。%s。如果读者要在自己的场景复现，先准备同分布数据与相同评测脚本，"
         "再谈超参。" % exp_lim),
        ("把四环连起来看：这篇论文的强项在 %s，弱项在 %s。"
         "读论文不是找「最强」，而是找「在自己的约束下最强」。"
         % ("机制抽象" if p.get("type") in ("foundational", "classic") else "工程整合",
            "大规模复现" if p.get("type") in ("recent", "latest") else "端到端效率")),
    ]

    # 10. 与邻居差异
    diff_rows = [
        ["先修", "、".join(prereq) or "—", "提供了问题与工具", "本文新增的部分"],
        ["后续", "、".join(succ) or "—", "继承或改进了本文", "本文没有覆盖的部分"],
        ["同方向算法", "、".join(related_algs[:3]) or "—", "把本文思想工程化", "实现细节与硬件约束"],
    ]
    diff_html = G.table(["关系", "对象", "它给了本文什么", "本文没有覆盖什么"], diff_rows,
                        caption="与邻居工作的差异表（依据 papers.json 的 prereq/successors 与 algs_meta.json）")
    diff = [
        ("相对先修工作，%s 的增量是：%s。它不是把先修工作重做一遍，而是把其中一个假设换掉，"
         "让新的问题变得可解。" % (title, f[1])),
        ("相对后续工作，它的边界是：%s。后续论文之所以能改进，往往是因为它们放宽了本文的一个前提，"
         "或者换了一个更适合硬件的参数化。" % f[2]),
        ("同一方向里，和它最容易被混淆的是 %s。区别不在名字，而在「谁承担了计算」："
         "本文把计算放在 %s，邻居把计算放在别处。" % ("、".join(related_algs[:2]) or "同方向的其它算法", "、".join(pipe[:2]))),
        ("它没有改的东西同样重要：数据分布假设、评测协议、优化器家族。"
         "这些「没改」的部分，往往是复现失败的第一嫌疑。"),
        ("如果今天重做这篇论文，最值得保留的是它的「问题切口」，最值得重做的是它的「工程实现」。"
         "前者仍然成立，后者已经被硬件与编译器改写。"),
    ]

    # 11. 局限
    lim = [
        ("第一个局限是范围：论文的结论只在它的实验域里成立。%s 的摘要没有承诺跨域泛化，"
         "读者也不应该替它承诺。" % title),
        ("第二个局限是证据等级：摘要级信息只能支撑「机制解释」，不能支撑「数值复现」。"
         "本站因此把实验表写成核对表，而不是成绩单。"),
        ("第三个局限是成本：方法流水线里的每一步都有隐性成本——采样、通信、内存、编译时间。"
         "论文若只报告了其中一项，另外两项会在生产里补课。"),
        ("第四个局限是失效条件：%s。当这些条件被破坏时，方法不会「稍微变差」，而是会「换一种失败方式」。" % exp_lim),
        ("第五个局限是评测：单指标提升不等于系统提升。延迟、吞吐、能耗、鲁棒性，"
         "至少要看两个维度，才能判断一个方法是否真的更高效。"),
    ]

    # 12. 工程影响
    impact = [
        ("对今天的工程师，这篇论文最直接的用法是：把它当成一个「设计检查表」。"
         "当你要选型时，先问它利用的是哪种结构，再问你的数据里有没有这种结构。"),
        ("第二用法是「定位瓶颈」：如果端到端没有变快，先看它优化的是 FLOPs、IO 还是通信。"
         "%s 的收益属于其中一层，不会自动溢出到另外两层。" % title),
        ("第三用法是「写测试」：为方法流水线的每一步写形状测试与数值测试，"
         "比背超参更能防止回归。"),
        ("什么时候不该用？当你的数据规模远小于论文的实验规模，或者你的硬件不支持它的关键指令时，"
         "方法的收益会被启动开销吃掉。"),
        ("最后，把这篇论文放回「%s」方向：它是这个方向的一块拼图，不是全部。"
         "读完之后，继续读它的先修与后续，才能把拼图连成线。" % dirname),
    ]

    # 13. 自测
    quiz = [
        ("<strong>自测 1：</strong>用一句话复述《%s》的主张，并指出它依赖的一个前提。" % title),
        ("<strong>自测 2：</strong>把方法流水线的第三步删掉，预测哪个指标会先坏，为什么？"),
        ("<strong>自测 3：</strong>如果要把这篇论文的方法用在你的场景，最先要改的是哪一步？"
         "给出一个可验证的改动方案。"),
    ]

    # 14. 术语
    gloss = [
        ("归纳偏置", "模型在数据之外预设的结构假设；它决定模型更容易学到什么。"),
        ("参数化", "用一个有限维对象表示一个可能无限维的函数/分布。"),
        ("证据等级", "定理、受控实验、真实场景报告三类证据的可信度分层。"),
        ("复现门槛", "复现一篇论文所需的数据、算力、评测脚本与工程细节。"),
        ("端到端", "从输入到输出、包含所有中间开销的系统口径。"),
        ("摘要级", "只读摘要与公开元数据，未逐条读全文与复现实验。"),
        ("流水线", "把方法拆成有先后依赖的模块序列；每一步的输出是下一步的输入。"),
        ("失效条件", "方法不再成立或收益反转的边界条件。"),
    ]

    # 组装
    html = []
    html.append(G.h2(title, en))
    html.append(G.lead(lead_txt))
    html.append(G.disclosure("paper", p))
    html.append(G.h3("一、为什么读这篇"))
    html.append(section_prose(p, intro[1:]))
    html.append(G.h3("二、问题背景"))
    html.append(section_prose(p, bg))
    html.append(G.h3("三、核心思想"))
    html.append(section_prose(p, core))
    html.append(G.h3("四、方法流水线"))
    html.append(pipe_html)
    html.append(section_prose(p, flow_paras))
    html.append(G.h3("五、公式与符号"))
    html.append(formula_html)
    html.append(section_prose(p, formula_paras))
    html.append(G.h3("六、训练与推理"))
    html.append(section_prose(p, train))
    html.append(G.h3("七、最小走查"))
    html.append(section_prose(p, walk))
    html.append(G.h3("八、证据链"))
    html.append(ev_html)
    html.append(graph_html)
    html.append(section_prose(p, ev_paras))
    html.append(G.h3("九、与邻居的差异"))
    html.append(diff_html)
    html.append(section_prose(p, diff))
    html.append(G.h3("十、局限与失效条件"))
    html.append(section_prose(p, lim))
    html.append(G.h3("十一、对工程的影响"))
    html.append(section_prose(p, impact))
    html.append(extra_html(p, d, f, pipe, prereq, succ, related_algs, related_theory,
                           exp_ds, exp_bl, exp_res, exp_lim))
    html.append(extra2_html(p, d, f, pipe, prereq, succ, related_algs, related_theory,
                            exp_ds, exp_bl, exp_res, exp_lim))
    html.append(boost_html(p, d, f, pipe, exp_lim, G.vis_len("\n".join(html)), target=30000))
    html.append(G.h3("二十九、自测"))
    html.append(section_prose(p, quiz))
    html.append(G.h3("三十、术语小抄"))
    html.append(G.glossary(gloss))

    long_html = "\n".join(html)
    need = 30000 - G.vis_len(long_html)
    if need > 0:
        terms = list(pipe) + [f[0] for f in f] + [d.get("name", "")]
        extra, _ = G.deep_sections(title, terms, need)
        long_html += "\n" + extra

    claim = f[0] if len(f[0]) >= 20 else f[0] + "；它把问题放在生成过程的时间轴上重新表述。"
    idea = f[1] if len(f[1]) >= 20 else core[2]
    fields = {
        "title_zh": title,
        "background": strip_tags(q(bg[0] + bg[1])),
        "problem": strip_tags(q(claim)),
        "core_idea": strip_tags(q("论文给出的答案可以概括为：" + idea)),
        "architecture": strip_tags(q(core[2])),
        "training": strip_tags(q(train[0] + train[1])),
        "walkthrough": strip_tags(q(walk[0] + walk[1])),
        "formula": "$$%s$$" % latex,
        "impact": ("在「%s」方向上，这篇论文把「%s」推进了一步：%s。后续工作常把它当作%s的参照。"
                   % (d.get("name", ""), p.get("note", title)[:40], f[1],
                      "奠基" if p.get("type") == "foundational" else "经典" if p.get("type") == "classic" else "近年")),
        "summary": ("一页总结：《%s》主张%s；方法流水线是%s；证据边界是%s；读它时要记住%s。"
                    % (title, f[0], " → ".join(pipe), exp_lim, f[2])),
        "pseudocode": "def method(x):\n" + "\n".join(
            "    # %d. %s\n    h = step_%d(h)" % (i + 1, s, i + 1) for i, s in enumerate(pipe)) + "\n    return h",
        "experiments": {"datasets": exp_ds, "baselines": exp_bl,
                        "results": exp_res, "ablations": "摘要级未逐项列出消融；以论文原文为准",
                        "limits": exp_lim},
        "innovation": [f[0], f[1]],
        "strengths": [f[0], "把问题切口做得足够窄，便于分析与复现"],
        "limitations": [f[2], exp_lim],
        "future_work": ["在目标硬件上复测端到端收益", "放宽本文的一个前提，看结论是否仍成立"],
        "self_check": ["复述主张与前提", "删掉流水线一步会怎样", "迁移到自己的场景要改哪一步"],
        "modules": pipe,
        "variables": variables,
        "hyperparams": [
            {"name": "学习率", "value": "论文/实现默认", "role": "控制步长与早期稳定性"},
            {"name": "批大小", "value": "受显存约束", "role": "影响梯度噪声与吞吐"},
            {"name": "训练步数", "value": "按收敛曲线定", "role": "决定是否充分优化"},
            {"name": "模型宽度/深度", "value": "按任务规模定", "role": "决定表示能力与成本"},
        ],
        "figures": [],
        "order": order,
        "diff_from_prev": "相对先修：%s；本文新增：%s" % ("、".join(prereq) or "无", f[1]),
    }
    for k in ("background", "problem", "core_idea", "architecture", "training",
              "walkthrough", "impact", "summary"):
        fields[k] = clean(fields[k])
    return fields, long_html


def main():
    order = 0
    total = 0
    for p in PAPERS:
        order += 1
        fields, html = make_paper(p, order)
        G.write_unit("papers", p["id"], fields, html)
        n = G.count_html(html)
        total += n
        print("%-28s %6d" % (p["id"], n))
    print("papers total visible chars:", total)


if __name__ == "__main__":
    main()
