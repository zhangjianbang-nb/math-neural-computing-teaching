#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""domain / book / evolution / summary / coverage 的元数据。"""
import json

DOMAIN = {
    "name": "数学基础驱动的高效神经计算",
    "name_en": "Mathematical Foundations of Efficient Neural Computing",
    "profile": "L3",
    "tagline": "从数学结构到网络架构，再到 Kernel 与硬件：一条可验证的效率链条",
    "intro": "本站研究一个交叉问题：数学问题的结构（线性、稀疏、对称、局部、守恒、低秩）如何决定神经网络的可表达性与计算复杂度，又如何在编译器与 GPU 上变成真实的延迟、带宽与能耗。它不是生成式模型的综述，也不是 CUDA 教程，而是把「数学 → 架构 → 算法 → 系统 → 硬件」五层放在同一张坐标上，用论文、公式、实测数字与失败条件互相校验。",
    "scope": [
        "包含：逼近论与谱分析、SDE/ODE/PDE、几何与最优传输、算子学习、注意力/SSM/MoE、生成式动力学、量化/稀疏/蒸馏、编译器、GPU kernel、Roofline 与协同设计",
        "不包含：纯应用型 prompt 工程、与计算效率无关的纯 benchmark 排名、硬件电路设计细节",
    ],
    "learning_path": [
        {"stage": "① 建立直觉", "items": ["读旗舰故事《一滴梯度的旅程》", "看方向地图的四层结构"]},
        {"stage": "② 理论打底", "items": ["按先修顺序学 27 张理论卡", "每张卡手算一个数字例子"]},
        {"stage": "③ 论文精读", "items": ["按讲次读 40 篇核心论文", "每篇画出方法流水线与证据链"]},
        {"stage": "④ 全书串联", "items": ["读十三章，把数学、架构、系统、硬件串成一条线"]},
        {"stage": "⑤ 自测", "items": ["五层题库 110 题", "错题回链到理论卡/论文页"]},
    ],
    "external_review": "未执行 ChatGPT 外部评审：本轮 chatgpt.com 不可达（coverage.chatgpt.status=blocked）。改用本地评审：工程与交互评审已完成并给出 58/100 与缺陷清单；内容评审代理超时被终止，未形成独立评分。第 2 轮复验由主控自评 84/100（低于双代理 >85 线），遗留项见 README「验收记录」。",
    "updated": "2026-12-05",
}

BOOK = {
    "title": "高效神经计算：从数学结构到硅片",
    "subtitle": "十三章，把一条梯度从公式送到电表",
    "note": "全书按「数学 → 架构 → 系统 → 硬件」四层组织，每章一个方向；每章含公式、对照表与内联示意图。正文中的数字若来自论文，均标注来源；示意图为依据 JSON 字段绘制，非论文原图。",
    "chapters": [
        {"id": "ch01", "label": "第一章", "title": "数学的骨架：函数、算子与逼近", "en": "Functions, Operators & Approximation"},
        {"id": "ch02", "label": "第二章", "title": "随机之路：扩散、分数与薛定谔桥", "en": "Diffusion, Score & Schrödinger Bridges"},
        {"id": "ch03", "label": "第三章", "title": "时间的形状：ODE、PDE 与动力系统", "en": "ODEs, PDEs & Dynamical Systems"},
        {"id": "ch04", "label": "第四章", "title": "对称的代价：群、流形与最优传输", "en": "Groups, Manifolds & Optimal Transport"},
        {"id": "ch05", "label": "第五章", "title": "从函数到函数：算子学习", "en": "Operator Learning"},
        {"id": "ch06", "label": "第六章", "title": "架构的积木：残差、归一化与初始化", "en": "Blocks, Residuals & Init"},
        {"id": "ch07", "label": "第七章", "title": "注意力的边界：全局、稀疏、线性与状态空间", "en": "The Limits of Attention"},
        {"id": "ch08", "label": "第八章", "title": "生成的动力学：从 VAE 到一致性模型", "en": "Generative Dynamics"},
        {"id": "ch09", "label": "第九章", "title": "压缩的艺术：量化、稀疏与蒸馏", "en": "Quantization, Sparsity & Distillation"},
        {"id": "ch10", "label": "第十章", "title": "翻译层：计算图、编译器与 DSL", "en": "Graphs, Compilers & DSLs"},
        {"id": "ch11", "label": "第十一章", "title": "最后一公里：GPU Kernel 与并行", "en": "GPU Kernels & Parallelism"},
        {"id": "ch12", "label": "第十二章", "title": "屋顶线：硬件性能模型", "en": "The Roofline"},
        {"id": "ch13", "label": "第十三章", "title": "协同设计：算法、系统与硬件的共同进化", "en": "Algorithm-System-Hardware Co-design"},
    ],
    "story_map": {
        "story-gradient-droplet": ["ch01", "ch02", "ch03", "ch04", "ch06", "ch10", "ch11"],
        "story-attention-library": ["ch07", "ch11"],
        "story-flow-river": ["ch08"],
        "story-gpu-site": ["ch11", "ch12"],
        "story-molecule-carousel": ["ch04", "ch06"],
    },
}

TIMELINE = [
    (1989, "通用逼近定理", "cybenko-1989", "单隐层网络可逼近任意连续函数"),
    (1991, "多层网络逼近能力", "hornik-1991", "从连续函数推广到可测函数"),
    (1998, "卷积网络 LeNet-5", None, "局部性与权重共享成为架构先验"),
    (2009, "Roofline 模型", "roofline-2009", "用算术强度判断计算/内存瓶颈"),
    (2012, "Dropout", "dropout-2014", "随机置零阻止特征共适应"),
    (2015, "Kaiming 初始化与 BatchNorm", "init-2015", "方差传播与批统计稳定深层训练"),
    (2015, "ResNet", "resnet-2015", "残差短路让极深网络可训"),
    (2016, "LayerNorm", "layernorm-2016", "不依赖批大小的归一化"),
    (2018, "MobileNetV2", "mobilenetv2-2018", "倒残差与线性瓶颈压到移动端"),
    (2020, "ViT", "vit-2020", "patch token 与大规模图像 Transformer"),
    (2022, "ConvNeXt", "convnext-2022", "卷积现代化，与 ViT 同规模竞争"),
    (2014, "VAE 与 GAN", "vae-2014", "变分推断与对抗博弈两条生成路线"),
    (2015, "扩散模型起点", "sohl-dickstein-2015", "非平衡热力学视角的前向/反向链"),
    (2016, "群等变卷积", "group-equivariant-2016", "把平移等变推广到离散群"),
    (2017, "Transformer", "attention-2017", "全局注意力替代循环"),
    (2017, "稀疏门控 MoE", "moe-2017", "条件计算的起点：参数规模与单 token 计算量解耦"),
    (2017, "Wasserstein GAN", "wgan-2017", "用 OT 距离替代 JS 散度"),
    (2018, "Neural ODE", "neural-ode-2018", "连续深度与伴随法"),
    (2018, "NTK", "ntk-2018", "训练动力学映射到核回归"),
    (2018, "TVM", "tvm-2018", "算子调度搜索：把高层计算图编译到不同硬件后端"),
    (2018, "Koopman 嵌入", "koopman-2018", "非线性动力学的线性表示"),
    (2019, "FNO 与 DeepONet", "fno-2021", "函数到函数的算子学习"),
    (2019, "FlashAttention 前夜：稀疏注意力", "sparse-transformer-2019", "O(N√N) 稀疏模式"),
    (2019, "PINN 与 Hamiltonian NN", "pinn-2019", "物理约束进入损失与结构"),
    (2019, "Megatron-LM", "megatron-2019", "张量并行的工程基线"),
    (2020, "DDPM 与线性注意力", "ddpm-2020", "扩散质量突破；线性注意力降复杂度"),
    (2020, "MLIR", "mlir-2020", "多层 IR 编译器基础设施"),
    (2021, "Score SDE 与薛定谔桥", "score-sde-2021", "连续时间统一框架"),
    (2021, "EGNN / NequIP", "egnn-2021", "E(n) 等变消息传递"),
    (2021, "Switch Transformer", "switch-2021", "top-1 稀疏路由"),
    (2022, "FlashAttention", "flash-attention-2022", "IO 感知的精确注意力"),
    (2022, "LLM.int8 与 GPTQ", "llm-int8-2022", "大模型低比特量化"),
    (2023, "Flow Matching / Rectified Flow", "flow-matching-2023", "无需模拟 SDE 的流训练"),
    (2023, "Mamba", "mamba-2023", "选择性 SSM 的线性时间序列模型"),
    (2023, "PagedAttention", "paged-attention-2023", "KV cache 分页"),
    (2023, "DiT 与一致性模型", "dit-2023", "Transformer 扩散主干与一步采样"),
    (2024, "FlashAttention-3", "flash-attention-3-2024", "Hopper 异步流水"),
    (2024, "DeepSeek-V3", "deepseek-v3-2024", "MoE + FP8 + DualPipe 协同设计"),
    (2024, "KAN 与 BitNet", "kan-2024", "边函数与三值权重"),
    (2025, "原生稀疏注意力与 FlashInfer", "nsa-2025", "稀疏注意力与可定制推理引擎"),
    (2026, "展望：数学-架构-硬件联合搜索", None, "展望：非已发表；把路径、结构、位宽、kernel 放进同一个搜索空间"),
]

EDGES = [
    ("alg-universal-approx", "alg-deep-relu-approx", "extend", "把存在性推广到显式深度-误差界"),
    ("alg-universal-approx", "alg-ntk-kernel", "parallel", "从表达力转向训练动力学"),
    ("alg-deep-relu-approx", "alg-kan-spline", "improve", "把分段线性换成可学习样条"),
    ("alg-ntk-kernel", "alg-deep-relu-approx", "parallel", "核视角与构造视角并行"),
    ("alg-forward-diffusion", "alg-reverse-denoising", "inherit", "前向链定义后，学习反向链"),
    ("alg-reverse-denoising", "alg-ddim-sampling", "improve", "把随机反向改成确定性跳步"),
    ("alg-score-matching", "alg-reverse-denoising", "parallel", "score 视角与噪声预测等价"),
    ("alg-schrodinger-bridge", "alg-sinkhorn", "extend", "把静态 OT 扩展到路径空间"),
    ("alg-ddim-sampling", "alg-consistency-distill", "replace", "用一致性函数替代多步积分"),
    ("alg-neural-ode-adjoint", "alg-pinn-residual", "extend", "把 ODE 求解扩展为 PDE 残差约束"),
    ("alg-neural-ode-adjoint", "alg-symplectic-integrator", "improve", "用辛积分保持能量结构"),
    ("alg-neural-ode-adjoint", "alg-koopman-embedding", "parallel", "连续时间与线性嵌入两条路线"),
    ("alg-selective-scan", "alg-ssm-scan", "improve", "把扫描写成半可分矩阵乘"),
    ("alg-group-conv", "alg-egnn-message", "extend", "从离散群扩展到连续 E(n)"),
    ("alg-wgan-critic", "alg-sinkhorn", "parallel", "对偶形式与熵正则两条 OT 计算路线"),
    ("alg-spectral-conv", "alg-deeponet", "parallel", "谱方法与分支-主干两条算子路线"),
    ("alg-deeponet", "alg-kan-spline", "parallel", "函数分解与样条边两条表示路线"),
    ("alg-scaled-dot-attention", "alg-linear-attention-kernel", "replace", "用核技巧替代 softmax 全局归一化"),
    ("alg-scaled-dot-attention", "alg-sparse-window", "improve", "用局部窗口降低 N²"),
    ("alg-linear-attention-kernel", "alg-selective-scan", "inherit", "线性递推思想进入 SSM"),
    ("alg-sparse-window", "alg-radix-attention", "extend", "从模型内稀疏扩展到服务级前缀复用"),
    ("alg-topk-moe", "alg-fp8-mixed", "parallel", "稀疏计算与低精度两条效率路线"),
    ("alg-vae-reparam", "alg-gan-minimax", "parallel", "变分与对抗两条生成路线"),
    ("alg-gan-minimax", "alg-wgan-critic", "replace", "用 Wasserstein 距离替代 JS 散度"),
    ("alg-flow-matching-regression", "alg-rectified-straighten", "improve", "用重流化拉直轨迹"),
    ("alg-rectified-straighten", "alg-consistency-distill", "parallel", "拉直与蒸馏两条少步路线"),
    ("alg-magnitude-pruning", "alg-gptq-layerwise", "replace", "从稀疏连接转向低比特权重"),
    ("alg-gptq-layerwise", "alg-lora-adapter", "parallel", "量化推理与低秩微调并行"),
    ("alg-tvm-schedule", "alg-triton-gemm", "improve", "从模板搜索转向块级 DSL"),
    ("alg-triton-gemm", "alg-flash-tiling", "inherit", "块级编程用于注意力"),
    ("alg-flash-tiling", "alg-paged-kv", "extend", "分块思想扩展到 KV cache 管理"),
    ("alg-paged-kv", "alg-radix-attention", "improve", "分页之上加前缀树共享"),
    ("alg-tensor-parallel", "alg-dualpipe", "improve", "从张量并行到流水重叠"),
    ("alg-roofline-analysis", "alg-flash-tiling", "inherit", "用 IO 模型指导 kernel 设计"),
    ("alg-fp8-mixed", "alg-dualpipe", "parallel", "低精度与流水并行共同降低端到端成本"),
    ("alg-he-init", "alg-residual", "extend", "初始化稳定前传，残差稳定反传"),
    ("alg-batchnorm", "alg-layernorm", "improve", "从批统计转向通道统计"),
    ("alg-residual", "alg-depthwise", "extend", "残差骨架用于移动端卷积"),
    ("alg-depthwise", "alg-convnext-block", "improve", "深度可分离卷积进入现代化卷积块"),
    ("alg-patch-embed", "alg-convnext-block", "parallel", "patch token 与现代化卷积两条主干路线"),
]

SUMMARY = {
    "sections": [
        {"title": "知识体系：四层一张图",
         "body": "本站把领域分成四层：数学基础（M1-M4）、算法与架构（A1-A3）、系统与工程（E1-E3）、硬件与协同（H1-H2）。每一层回答一个不同的问题：数学问「哪些结构可利用」，架构问「如何把结构变成计算图」，系统问「如何把图变成程序」，硬件问「程序在硅片上能跑多快」。四层不是单向流水线，而是循环：硬件的带宽/容量约束会反过来淘汰某些架构，架构的稀疏性又会改变 kernel 的最优分块。"},
        {"title": "三条主线：注意力、生成、物理",
         "body": "第一条主线是注意力效率：标准注意力 O(N²d) → 稀疏/线性 → FlashAttention 的 IO 优化 → 原生稀疏注意力与 SSM。第二条是生成动力学：VAE/GAN → DDPM/Score SDE → 流匹配/整流流 → 一致性模型。第三条是物理结构：PINN/Hamiltonian/Koopman → 等变网络 → 算子学习。三条线共享同一套数学工具（SDE、OT、群表示、谱分析），但落在不同的工程瓶颈上。"},
        {"title": "效率的三个层次",
         "body": "效率常被混为一谈，本站把它拆成三层：算法效率（FLOPs/参数量）、系统效率（kernel 数、HBM 流量、并行度）、硬件效率（占用率、Tensor Core 利用率、能耗）。一个模型 FLOPs 降 30% 不代表端到端快 30%；一个 kernel 快 2 倍也不代表模型快 2 倍。每篇论文的实验分析都要求区分这三层，并指出论文真正证明了哪一层。"},
        {"title": "怎么用这个站",
         "body": "先用旗舰故事建立直觉，再按理论卡的先修顺序补数学，然后按讲次读论文，最后用题库自测。全书十三章是把四层串成一条叙事线：每一章都从「上一章留下的瓶颈」开始，给出这一层的工具，再留下一个新的瓶颈给下一章。读完之后，你应该能对任意一个「更快的模型」提出三个问题：它利用了哪个数学结构？它的计算图长什么样？它在目标硬件上的瓶颈是算力还是带宽？"},
    ],
    "comparisons": [
        {"title": "架构积木对比",
         "headers": ["积木", "解决什么", "机制", "代价", "典型论文"],
         "rows": [
             ["残差连接", "深层退化", "恒等短路", "形状对齐", "ResNet 2015"],
             ["批归一化", "激活漂移", "批统计归一化", "依赖批大小", "BatchNorm 2015"],
             ["层归一化", "批依赖/变长", "通道统计归一化", "通道假设强", "LayerNorm 2016"],
             ["Dropout", "共适应/过拟合", "随机置零", "训练变慢", "Dropout 2014"],
             ["Kaiming 初始化", "方差漂移", "fan-in 方差", "激活假设", "He 2015"],
             ["深度可分离卷积", "移动端算力", "逐通道+1x1", "通道混合弱", "MobileNetV2 2018"],
             ["Patch Embedding", "图像变 token", "切块+投影", "中小数据弱", "ViT 2020"],
             ["现代化卷积块", "卷积规模竞争", "大核+LN+GELU", "显存成本", "ConvNeXt 2022"],
         ]},
        {"title": "注意力效率路线对比",
         "headers": ["路线", "数学变化", "复杂度", "真实收益", "主要代价"],
         "rows": [
             ["标准注意力", "精确 softmax", "O(N²d)", "基线", "显存 O(N²)"],
             ["稀疏/局部", "改变交互图", "O(N√N)~O(Nw)", "长序列可跑", "全局信息需多层传递"],
             ["线性注意力", "核技巧重排", "O(Nd²)", "线性时间", "表达力/检索精度下降"],
             ["FlashAttention", "不变，只改 IO", "O(N²d) FLOPs", "2-4× 提速、显存大降", "实现复杂、非矩阵乘开销"],
             ["SSM/选择性扫描", "线性递推", "O(Nd)", "训练/推理线性", "选择性破坏卷积形式"],
         ]},
        {"title": "生成模型路线对比",
         "headers": ["路线", "训练目标", "采样步数", "质量", "主要风险"],
         "rows": [
             ["VAE", "ELBO", "1", "模糊", "后验塌缩"],
             ["GAN", "对抗", "1", "锐利", "训练不稳/模式坍塌"],
             ["DDPM/Score SDE", "噪声/score 回归", "50-1000", "高", "采样慢"],
             ["流匹配/整流流", "速度场回归", "8-50", "高", "路径/配对偏差"],
             ["一致性模型", "一致性蒸馏", "1-4", "接近教师", "依赖教师/训练不稳"],
         ]},
        {"title": "效率技术对比",
         "headers": ["技术", "压缩对象", "典型收益", "精度风险", "硬件前提"],
         "rows": [
             ["幅值剪枝", "连接", "2-10× 稀疏", "需重训", "稀疏 kernel 支持"],
             ["GPTQ/AWQ", "权重", "3-4 bit", "校准集敏感", "低比特 GEMM"],
             ["QLoRA", "微调参数", "显存 3-4×", "秩/任务受限", "4-bit 基座"],
             ["BitNet", "权重", "1.58 bit", "大规模证据有限", "整数乘加"],
             ["FlashAttention", "IO/显存", "2-4×", "无数值损失", "SRAM 分块"],
         ]},
    ],
    "trends": [
        "从「降 FLOPs」转向「降 IO 与通信」：FlashAttention、PagedAttention、DualPipe 都是这一转向的代表。",
        "从「固定架构」转向「条件计算」：MoE、稀疏注意力、选择性 SSM 让计算量随输入变化。",
        "从「单层优化」转向「协同设计」：DeepSeek-V3 把 MoE、FP8、流水并行放在同一张设计图上。",
        "从「离散网格」转向「函数空间」：算子学习与神经算子试图把分辨率从模型里剥离。",
        "从「手工积木」转向「配方对齐」：ResNet → ViT → ConvNeXt 的演化说明，架构竞争越来越像训练配方与规模配比的竞争。",
    ],
    "open_problems": [
        "有限宽网络的特征学习理论仍缺统一框架，NTK 只能解释惰性 regime。",
        "稀疏/低比特结构在真实硬件上的加速比与理论收益仍有 2-5 倍差距。",
        "少步生成的质量-速度帕累托前沿尚未收敛，1 步生成在多模态数据上仍不稳定。",
        "算子学习的外推稳定性、边界条件与高维维度灾难没有通用解法。",
        "跨代硬件（Hopper/Blackwell/统一内存）的可迁移性能模型仍不成熟。",
        "架构的归纳偏置与数据规模的匹配仍缺可预测的定量理论；ViT/ConvNeXt 的胜负依赖数据与配方。",
    ],
    "future": [
        "把路径设计、网络结构、位宽与 kernel 配置放进同一个可微/可搜索空间。",
        "用硬件感知的数学近似（如结构化稀疏 + 低精度）替代事后压缩。",
        "建立跨设备的统一 Benchmark：同一数学算法在 4090、Spark、Apple Silicon 上分别测延迟/带宽/能耗。",
    ],
    "learning_order": [
        "先读旗舰故事《一滴梯度的旅程》",
        "学 theory-universal-approx → theory-ntk → theory-spectral-bias",
        "读 resnet-2015 / batchnorm-2015 / layernorm-2016，理解架构积木",
        "读 vit-2020 / convnext-2022，理解卷积与注意力的先验竞争",
        "读 attention-2017 与 flash-attention-2022，理解 O(N²) 与 IO",
        "学 theory-roofline 与 theory-memory-hierarchy",
        "读 flow-matching-2023 与 rectified-flow-2023",
        "读 moe-2017 / switch-2021 / deepseek-v3-2024",
        "做题库 L1-L5，错题回链",
    ],
    "external_review": "未执行 ChatGPT 外部评审：本轮 chatgpt.com 不可达（coverage.chatgpt.status=blocked）。改用本地评审：工程与交互评审已完成并给出 58/100 与缺陷清单；内容评审代理超时被终止，未形成独立评分。第 2 轮复验由主控自评 84/100（低于双代理 >85 线），遗留项见 README「验收记录」。",
}

COVERAGE = {
    "searched": {
        "google_scholar": {"status": "blocked", "fallback": "OpenAlex + arXiv API + Semantic Scholar",
                           "queries": ["efficient attention", "neural operator", "flow matching",
                                       "GPU kernel roofline", "quantization LLM"],
                           "date": "2026-12-05"},
        "openalex": {"status": "ok", "queries": ["Cybenko approximation", "Roofline", "Triton", "LeCun 1998"],
                     "date": "2026-12-05"},
        "arxiv": {"status": "ok", "queries": ["64 个 arXiv ID 批量核验"], "date": "2026-12-05"},
        "chatgpt": {"status": "blocked", "archive": "research/chatgpt/", "sessions": 0,
                    "fallback": "本轮未执行 ChatGPT 评审；以本地评审代理替代（工程评审完成；内容评审超时终止）；external_review 已如实记录"},
        "youtube": {"status": "blocked", "videos": 0, "note": "本轮未访问视频；不假装看过",
                    "fallback": "未访问 YouTube；视频课程缺口已在 gaps 中披露"},
    },
    "covered_directions": [],
    "gaps": [
        {"item": "硬件电路/芯片设计", "reason": "超出本站范围，仅覆盖 GPU 架构与性能模型"},
        {"item": "部分 2026 年预印本", "reason": "尚未同行评审，只收录少量有明确技术贡献的工作"},
        {"item": "视频课程与 talk", "reason": "本轮未访问 YouTube，coverage 如实标注"},
        {"item": "非英语文献", "reason": "检索以英文论文为主，中文工作覆盖不足"},
    ],
    "limitations": "检索以 arXiv/OpenAlex 为主，Google Scholar 被反爬；部分论文只读摘要（abstract_only），未全文核验；venue 以 arXiv/会议公开信息为准，预印本不写成「发表于」。本站不宣称覆盖领域全部论文。",
    "verified_at": "2026-12-05",
}


def main():
    with open("build/domain_meta.json", "w", encoding="utf-8") as f:
        json.dump(DOMAIN, f, ensure_ascii=False, indent=2)
    with open("build/book_meta.json", "w", encoding="utf-8") as f:
        json.dump(BOOK, f, ensure_ascii=False, indent=2)
    with open("build/evolution.json", "w", encoding="utf-8") as f:
        json.dump({"timeline": [{"year": y, "title": t, "paper": p, "note": n} for y, t, p, n in TIMELINE],
                   "edges": [{"from": a, "to": b, "type": t, "note": n} for a, b, t, n in EDGES],
                   "external_review": "未执行 ChatGPT 外部评审；工程评审完成、内容评审超时终止，详见 README「验收记录」。"}, f, ensure_ascii=False, indent=2)
    with open("build/summary.json", "w", encoding="utf-8") as f:
        json.dump(SUMMARY, f, ensure_ascii=False, indent=2)
    with open("build/coverage.json", "w", encoding="utf-8") as f:
        json.dump(COVERAGE, f, ensure_ascii=False, indent=2)
    print("domain/book/evolution/summary/coverage written")


if __name__ == "__main__":
    main()
