#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""5 个入门故事：主故事（贯穿四层）+ 四个方向故事。"""
import json

S = [
    dict(id="story-gradient-droplet", title="一滴梯度的旅程",
         scene="深夜的实验楼，一台机器正在训练一个会画画的网络。参数空间里下着细雨，一滴名叫「小梯」的梯度从损失函数的山顶出发，要穿过数学、网络、编译器和 GPU 四座城，最终把「画得像」这三个字送回每一个参数。它只有一夜的时间——天亮前，验证集上的分数必须从 0.31 涨到 0.90。",
         roles=[
             dict(role="小梯", maps_to="梯度向量", duty="携带损失对每个参数的偏导，决定参数往哪走"),
             dict(role="数学花园的园丁", maps_to="损失函数与链式法则", duty="把「画得像」翻译成可求导的标量"),
             dict(role="网络城的调度员", maps_to="反向传播/自动微分", duty="按拓扑序把梯度分发给每一层"),
             dict(role="编译器工厂的工头", maps_to="TorchInductor/Triton", duty="把算子融合成更少的 kernel"),
             dict(role="GPU 工地的塔吊", maps_to="SM 与 HBM", duty="搬运数据、执行矩阵乘"),
             dict(role="电表", maps_to="能耗/功率", duty="记录每一步花了多少焦耳"),
         ],
         plot=[
             dict(act="第一幕：数学花园", text="小梯在损失函数的山坡上醒来。园丁递给他一张地图：损失是预测与标签的均方误差，山坡的坡度就是偏导。小梯第一次明白，自己不是「误差」，而是「误差对每个参数的敏感度」——同一个误差，对不同参数的意义完全不同。"),
             dict(act="第二幕：网络城", text="网络城有 24 层楼，每层都在做线性变换和非线性激活。调度员按反向拓扑序把梯度一层层传下去，每过一层就乘上该层的雅可比。小梯在残差连接处遇到两条路：一条直通底层，一条穿过卷积。他第一次见到「梯度消失」——越往底层，自己的体型越小。"),
             dict(act="第三幕：编译器工厂", text="工厂把小梯经过的算子重新排布：卷积、偏置、激活被融合成一个 kernel，中间张量不再落盘。工头说：「你原来要过 7 道门，现在只过 2 道。」小梯的体积没变，但搬运次数少了 5 倍——他第一次意识到，快不等于算得少，而是搬得少。"),
             dict(act="第四幕：GPU 工地", text="工地有 132 个施工队（SM），每个队有 4 个班组（warp）。塔吊把 Q/K/V 的块从仓库（HBM）吊到临时堆场（SRAM），32 个工人同时搬 8 捆钢筋，剩下的 24 个只能等。小梯在等的时候看见电表跳得飞快——等待也在耗电。"),
             dict(act="第五幕：天亮", text="小梯回到参数空间，把一路收集的偏导撒进每个参数。天亮时验证分数 0.907。但他发现，这一夜真正省下来的不是 FLOPs，而是 HBM 的往返；真正限制下一次提速的，也不是算力，而是那 24 个等钢筋的工人。"),
         ],
         mapping=[
             dict(concept="损失函数", entity="数学花园的山坡"),
             dict(concept="反向传播", entity="网络城的调度员"),
             dict(concept="算子融合", entity="编译器工厂的合并门"),
             dict(concept="SM/warp", entity="施工队/班组"),
             dict(concept="HBM/SRAM", entity="仓库/临时堆场"),
             dict(concept="能耗", entity="电表"),
         ],
         boundaries=[
             "真实梯度是一个与参数同维的向量，不是「一滴」；故事把高维向量压成一个角色，丢掉了维度信息。",
             "真实的反向传播不是「按楼层走」，而是按计算图的拓扑序；残差连接也不是「两条路」，而是加法节点。",
             "真实 GPU 的等待不是「24 个人站着」，而是 warp 调度器切换到其他 warp；故事把并发隐藏的细节抹平了。",
         ],
         covers=["m1-foundations", "a2-architecture", "e2-systems", "e3-gpu", "h1-hardware"],
         art="""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 240" role="img">
<rect x="0" y="0" width="640" height="240" fill="#fbfaf6"/>
<path d="M0 190 Q80 150 160 175 T320 160 T480 185 T640 170 L640 240 L0 240 Z" fill="#e9eff5"/>
<circle cx="90" cy="150" r="18" fill="#1f4e79" opacity="0.85"/>
<circle cx="90" cy="150" r="5" fill="#fff"/>
<rect x="180" y="92" width="86" height="64" rx="6" fill="#fff" stroke="#d8d3c6"/>
<text x="223" y="128" font-size="11" text-anchor="middle" fill="#2b3540">网络城</text>
<rect x="300" y="104" width="86" height="52" rx="6" fill="#fff" stroke="#d8d3c6"/>
<text x="343" y="134" font-size="11" text-anchor="middle" fill="#2b3540">编译器</text>
<rect x="420" y="88" width="110" height="72" rx="6" fill="#fff" stroke="#d8d3c6"/>
<text x="475" y="118" font-size="11" text-anchor="middle" fill="#2b3540">GPU 工地</text>
<path d="M108 150 L178 128" stroke="#b45309" stroke-width="2" marker-end="url(#a)"/>
<path d="M266 124 L298 128" stroke="#b45309" stroke-width="2" marker-end="url(#a)"/>
<path d="M386 130 L418 124" stroke="#b45309" stroke-width="2" marker-end="url(#a)"/>
<defs><marker id="a" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill="#b45309"/></marker></defs>
<text x="90" y="196" font-size="10" text-anchor="middle" fill="#68727d">小梯</text>
<text x="475" y="182" font-size="10" text-anchor="middle" fill="#68727d">塔吊 · 仓库 · 电表</text>
</svg>"""),
    dict(id="story-attention-library", title="N² 张卡片的图书馆",
         scene="一座只收藏「关系」的图书馆。每进来一句话，管理员就要为句子里每个词准备一张卡片，卡片上写着这个词和其他所有词的关系。句子有 8192 个词，管理员要写 8192×8192 张卡片——67 万张，一张桌子放不下。 deadline 是 20 毫秒：读者在门外等，超时就退票。",
         roles=[
             dict(role="管理员", maps_to="注意力算子", duty="为每个词计算与其他词的相似度"),
             dict(role="卡片", maps_to="注意力分数矩阵", duty="记录词对之间的权重"),
             dict(role="阅览桌", maps_to="SRAM", duty="临时放得下的那一小块桌面"),
             dict(role="地下书库", maps_to="HBM", duty="存放全部卡片，但取一次要走 400 级台阶"),
             dict(role="索引员", maps_to="在线 softmax", duty="边写边算归一化，不回头看旧卡片"),
         ],
         plot=[
             dict(act="第一幕：任务", text="句子进来，8192 个词排成一列。管理员按老办法：先把所有卡片写好，再统一归一化，最后按权重求和。他算了一下，67 万张卡片，每张 2 字节，光存放就要 134MB——阅览桌只有 228KB。"),
             dict(act="第二幕：搬运", text="他只好把卡片放进地下书库。每写一张卡，要下 400 级台阶；每读一张，又要下 400 级。一天下来，他走了 1.3 亿级台阶，真正写字的时间不到三成。读者在门外开始敲桌子。"),
             dict(act="第三幕：在线归一化", text="索引员提出一个办法：不要等所有卡片写完再归一化。每写完一块（比如 128 张），就先算这一块的局部最大值和局部和，把之前的结果按新最大值缩放。这样，卡片永远不需要全部同时存在。"),
             dict(act="第四幕：分块", text="他们把句子切成 64 块，每块 128 个词。管理员只把当前块的 Q 和 K 搬到阅览桌，算完就扔；输出累加器留在桌上。67 万张卡片变成了 64 次「128×128」的小卡片堆，书库往返从 O(N²) 降到 O(N²/M)。"),
             dict(act="第五幕：代价", text="20 毫秒内完成，读者满意。但管理员发现，他仍然要算 67 万次乘法——省的是搬运，不是计算。如果句子再长一倍，计算量涨 4 倍，搬运涨 4 倍；真正的下一道墙，是「有没有必要让每个词都看所有词」。"),
         ],
         mapping=[
             dict(concept="注意力分数", entity="卡片"),
             dict(concept="softmax 归一化", entity="索引员的局部归一化"),
             dict(concept="SRAM", entity="阅览桌"),
             dict(concept="HBM", entity="地下书库"),
             dict(concept="FlashAttention 分块", entity="64 块小卡片堆"),
             dict(concept="O(N²) 计算", entity="67 万次乘法"),
         ],
         boundaries=[
             "真实的 softmax 是全局归一化，在线算法用 running max/sum 精确复现它，不是「局部近似」。",
             "真实的 GPU 不会「走 400 级台阶」，而是以 warp 为单位发起内存事务；延迟被其他 warp 隐藏。",
             "故事里的「卡片」是 fp16 分数矩阵；真实实现中它从不被物化，只存在于寄存器和 SRAM 的累加器里。",
         ],
         covers=["a2-architecture", "e3-gpu", "h1-hardware"],
         art="""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 240" role="img">
<rect x="0" y="0" width="640" height="240" fill="#fbfaf6"/>
<rect x="40" y="60" width="150" height="110" rx="8" fill="#fff" stroke="#d8d3c6"/>
<text x="115" y="88" font-size="11" text-anchor="middle" fill="#2b3540">阅览桌 SRAM</text>
<rect x="60" y="102" width="110" height="44" rx="4" fill="#e9eff5"/>
<text x="115" y="128" font-size="10" text-anchor="middle" fill="#1f4e79">128×128 块</text>
<rect x="240" y="46" width="170" height="150" rx="8" fill="#fff" stroke="#d8d3c6"/>
<text x="325" y="70" font-size="11" text-anchor="middle" fill="#2b3540">地下书库 HBM</text>
<g fill="#e6e2d8"><rect x="258" y="84" width="30" height="20"/><rect x="294" y="84" width="30" height="20"/><rect x="330" y="84" width="30" height="20"/><rect x="366" y="84" width="30" height="20"/><rect x="258" y="112" width="30" height="20"/><rect x="294" y="112" width="30" height="20"/><rect x="330" y="112" width="30" height="20"/><rect x="366" y="112" width="30" height="20"/><rect x="258" y="140" width="30" height="20"/><rect x="294" y="140" width="30" height="20"/><rect x="330" y="140" width="30" height="20"/><rect x="366" y="140" width="30" height="20"/></g>
<path d="M190 115 L238 115" stroke="#b45309" stroke-width="2" marker-end="url(#b)"/>
<defs><marker id="b" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill="#b45309"/></marker></defs>
<text x="214" y="104" font-size="10" text-anchor="middle" fill="#68727d">搬块</text>
<rect x="450" y="72" width="140" height="96" rx="8" fill="#fff" stroke="#d8d3c6"/>
<text x="520" y="98" font-size="11" text-anchor="middle" fill="#2b3540">索引员</text>
<text x="520" y="118" font-size="10" text-anchor="middle" fill="#68727d">running max/sum</text>
<text x="520" y="138" font-size="10" text-anchor="middle" fill="#68727d">不落盘 N×N</text>
</svg>"""),
    dict(id="story-flow-river", title="把一条河改直",
         scene="一条从「噪声高原」流向「数据海洋」的河。河水原本要走 1000 个弯，每个弯都要停一下问路（一次网络前向）。摆渡人只有 8 次停靠的机会，却要把整船货物送到对岸。河的上游是标准正态，下游是双月形状的数据分布。",
         roles=[
             dict(role="河水", maps_to="概率路径 x_t", duty="从噪声流到数据"),
             dict(role="摆渡人", maps_to="速度场网络 v_theta", duty="在每一段告诉河水往哪流"),
             dict(role="河道", maps_to="条件概率路径", duty="决定河流的形状（直线/弯曲）"),
             dict(role="水文站", maps_to="ODE solver", duty="按步长积分，决定停靠次数"),
             dict(role="老船夫", maps_to="扩散模型/教师", duty="原来要走 1000 步的老路线"),
         ],
         plot=[
             dict(act="第一幕：老路线", text="老船夫带河水走扩散路线：先加噪到高原，再一步步去噪。每步都要问一次「这里往哪流」，1000 次停靠，货物才到对岸。摆渡人看着表：太慢了，8 次停靠是硬指标。"),
             dict(act="第二幕：直线", text="摆渡人画了一条直线：从噪声点 x_0 直接连到数据点 x_1，速度就是 x_1-x_0。他把这条直线写成条件路径，训练网络回归这个速度。河水第一次不用问 1000 次路——它只需要沿着一个方向走。"),
             dict(act="第三幕：弯道", text="但直线路径并不完美：不同噪声点连到不同数据点，速度场在边缘处互相冲突，河流在中游打结。摆渡人用「重流化」：先按当前速度场采一批配对，再用这些配对重新画直线，重复两轮，河道被拉直。"),
             dict(act="第四幕：8 次停靠", text="拉直后，Euler 积分 8 步就能到对岸，MMD 只比 1000 步的教师差 0.003。摆渡人发现，省下来的不是「算得更快」，而是「路更短」——每一步的位移更大，但方向更一致。"),
             dict(act="第五幕：代价", text="代价是训练时要多采几轮配对，而且直线路径对多模态分布不一定最优：当数据有两个峰时，直线会从中间穿过去，生成出「既不左也不右」的样本。摆渡人明白，路径设计本身就是建模决策。"),
         ],
         mapping=[
             dict(concept="概率路径", entity="河道"),
             dict(concept="速度场", entity="摆渡人的方向"),
             dict(concept="ODE 积分步数", entity="停靠次数"),
             dict(concept="重流化", entity="把弯道拉直"),
             dict(concept="多模态冲突", entity="中游打结"),
         ],
         boundaries=[
             "真实的流匹配训练不需要模拟 SDE，但需要采样条件路径上的点；故事把「采样」简化成「河水自己流」。",
             "重流化不是「重复两轮就直」，它需要重新采样配对，且每轮都会引入配对偏差。",
             "8 步不是通用结论；步数与数据维度、路径曲率、solver 阶数都有关。",
         ],
         covers=["m2-probability", "a3-generative", "m4-geometry-ot"],
         art="""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 240" role="img">
<rect x="0" y="0" width="640" height="240" fill="#fbfaf6"/>
<path d="M40 200 C120 120 200 180 280 120 S440 160 600 70" fill="none" stroke="#b45309" stroke-width="3"/>
<path d="M40 200 L600 70" fill="none" stroke="#1f4e79" stroke-width="2" stroke-dasharray="6 5"/>
<circle cx="40" cy="200" r="12" fill="#68727d"/>
<text x="40" y="226" font-size="10" text-anchor="middle" fill="#68727d">噪声高原</text>
<circle cx="600" cy="70" r="12" fill="#15803d"/>
<text x="600" y="52" font-size="10" text-anchor="middle" fill="#15803d">数据海洋</text>
<text x="330" y="96" font-size="10" text-anchor="middle" fill="#1f4e79">拉直后的直线路径</text>
<text x="330" y="176" font-size="10" text-anchor="middle" fill="#b45309">原河道（弯曲）</text>
<g fill="#fff" stroke="#d8d3c6"><rect x="470" y="180" width="120" height="40" rx="6"/></g>
<text x="530" y="204" font-size="10" text-anchor="middle" fill="#2b3540">8 次停靠</text>
</svg>"""),
    dict(id="story-gpu-site", title="132 个施工队的工地",
         scene="一块 80GB 的工地，分成 132 个施工区（SM）。每个区有 4 个班组（warp），每个班组 32 个工人。今天的任务是把 8192×8192 的钢筋网（注意力矩阵）焊出来。仓库（HBM）离工地 400 级台阶，临时堆场（SRAM）只有 228KB。工期 20 毫秒。",
         roles=[
             dict(role="施工区", maps_to="SM", duty="独立调度，拥有自己的堆场"),
             dict(role="班组", maps_to="warp", duty="32 个工人同步执行一条指令"),
             dict(role="工人", maps_to="CUDA core", duty="做乘加"),
             dict(role="塔吊", maps_to="TMA/异步拷贝", duty="从仓库吊料到堆场"),
             dict(role="仓库", maps_to="HBM", duty="存全部材料，但取料慢"),
             dict(role="监工", maps_to="warp scheduler", duty="谁等料就换谁上"),
         ],
         plot=[
             dict(act="第一幕：领料", text="开工前，监工发现每个班组要焊 32×32 的钢筋。仓库一次只能发 8 捆，32 个工人里有 24 个原地等。监工没有让他们闲着，而是切换到另一个班组——只要堆场里还有料，就有人能干活。"),
             dict(act="第二幕：堆场", text="临时堆场只有 228KB，放不下整张 8192×8192 的网。工头决定分块：每次只把 128×128 的一块 Q 和一块 K 吊进来，焊完就扔。堆场够用了，但塔吊往返次数变成了 64×64=4096 次。"),
             dict(act="第三幕：等待", text="塔吊一次吊 32KB，要走 400 级台阶，往返 800 级。工人焊一块只要 200 个周期，等料要 800 个周期。监工算了一下：如果只靠等待，利用率只有 20%。他把两个班组错开，一个焊、一个等，利用率回到 70%。"),
             dict(act="第四幕：异步", text="新工地装了异步塔吊（TMA）：塔吊把料直接放进堆场，不经过寄存器；焊工用 WGMMA 指令边等边算。监工把工人分成「生产者」和「消费者」两组，流水线不再停。工期从 35 毫秒压到 18 毫秒。"),
             dict(act="第五幕：电表", text="工期达标，但电表跳了 1.2 度。工头说：等待也耗电，搬运也耗电。下一块工地如果还是「每个词看所有词」，就算塔吊再快，钢筋网也会大到放不下——真正的极限不是塔吊，是那张网本身。"),
         ],
         mapping=[
             dict(concept="SM", entity="施工区"),
             dict(concept="warp", entity="班组"),
             dict(concept="CUDA core", entity="工人"),
             dict(concept="HBM", entity="仓库"),
             dict(concept="SRAM", entity="临时堆场"),
             dict(concept="warp scheduler", entity="监工"),
             dict(concept="TMA", entity="异步塔吊"),
         ],
         boundaries=[
             "真实 GPU 的 warp 切换是零开销的硬件行为，不是「监工喊话」；故事把它拟人化了。",
             "真实 HBM 延迟约 400-800 个周期，但带宽被大量 warp 共享；「800 级台阶」只是数量级示意。",
             "真实 SM 的寄存器文件与堆场是分开的；故事把「塔吊直接放堆场」简化了 TMA 的路径。",
         ],
         covers=["e3-gpu", "h1-hardware", "h2-codesign"],
         art="""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 240" role="img">
<rect x="0" y="0" width="640" height="240" fill="#fbfaf6"/>
<rect x="30" y="40" width="180" height="160" rx="8" fill="#fff" stroke="#d8d3c6"/>
<text x="120" y="62" font-size="11" text-anchor="middle" fill="#2b3540">施工区 SM ×132</text>
<g fill="#e9eff5"><rect x="48" y="78" width="60" height="36" rx="4"/><rect x="116" y="78" width="60" height="36" rx="4"/><rect x="48" y="124" width="60" height="36" rx="4"/><rect x="116" y="124" width="60" height="36" rx="4"/></g>
<text x="78" y="100" font-size="9" text-anchor="middle" fill="#1f4e79">warp</text>
<text x="146" y="100" font-size="9" text-anchor="middle" fill="#1f4e79">warp</text>
<text x="78" y="146" font-size="9" text-anchor="middle" fill="#1f4e79">warp</text>
<text x="146" y="146" font-size="9" text-anchor="middle" fill="#1f4e79">warp</text>
<rect x="250" y="60" width="130" height="120" rx="8" fill="#fff" stroke="#d8d3c6"/>
<text x="315" y="84" font-size="11" text-anchor="middle" fill="#2b3540">临时堆场 SRAM</text>
<rect x="270" y="98" width="90" height="30" rx="4" fill="#fdf3e3"/>
<text x="315" y="118" font-size="9" text-anchor="middle" fill="#b45309">128×128 块</text>
<text x="315" y="150" font-size="9" text-anchor="middle" fill="#68727d">228KB</text>
<rect x="430" y="50" width="170" height="140" rx="8" fill="#fff" stroke="#d8d3c6"/>
<text x="515" y="74" font-size="11" text-anchor="middle" fill="#2b3540">仓库 HBM</text>
<g fill="#e6e2d8"><rect x="450" y="90" width="40" height="24"/><rect x="496" y="90" width="40" height="24"/><rect x="542" y="90" width="40" height="24"/><rect x="450" y="122" width="40" height="24"/><rect x="496" y="122" width="40" height="24"/><rect x="542" y="122" width="40" height="24"/><rect x="450" y="154" width="40" height="24"/><rect x="496" y="154" width="40" height="24"/><rect x="542" y="154" width="40" height="24"/></g>
<path d="M210 120 L248 120" stroke="#b45309" stroke-width="2" marker-end="url(#c)"/>
<path d="M380 120 L428 120" stroke="#b45309" stroke-width="2" marker-end="url(#c)"/>
<defs><marker id="c" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill="#b45309"/></marker></defs>
</svg>"""),
    dict(id="story-molecule-carousel", title="旋转木马上的分子",
         scene="一座 3D 旋转木马，上面坐着一个 12 原子的分子。木马每转 90 度，分子的坐标就变一次，但它的能量必须不变。观众（网络）要在不重新训练的情况下，认出「这是同一个分子」。木马旁边有 8 个座位，每个座位对应一个群元素。",
         roles=[
             dict(role="分子", maps_to="3D 点云/图", duty="节点坐标 + 原子类型"),
             dict(role="木马旋转", maps_to="E(3) 群作用", duty="旋转/平移/翻转"),
             dict(role="观众", maps_to="等变网络", duty="在变换下保持预测一致"),
             dict(role="座位", maps_to="群元素", duty="每个座位一个变换副本"),
             dict(role="能量表", maps_to="不变量输出", duty="旋转后读数不变"),
         ],
         plot=[
             dict(act="第一幕：普通观众", text="普通 GNN 只看距离和角度，但把坐标当普通特征输入。木马一转，坐标数值全变，观众认不出同一个分子，能量预测从 3.2 eV 跳到 5.8 eV。"),
             dict(act="第二幕：等变观众", text="等变观众把节点特征和坐标分开：标量特征（原子类型、距离）不变，坐标更新只沿径向。木马转 90 度，坐标跟着转，但距离不变，能量读数仍是 3.2 eV。"),
             dict(act="第三幕：座位", text="观众发现，只靠径向消息会丢掉角度信息。他加了球谐函数，把方向信息编码成高阶张量；8 个座位对应 8 个群元素，每个座位上的权重是同一个权重的变换副本——参数量没有增加 8 倍。"),
             dict(act="第四幕：代价", text="高阶张量的计算量随角动量 l 增长，l=3 时消息维度膨胀到 16 个通道；木马转得更快，观众的计算时间从 2ms 涨到 7ms。他明白：等变不是免费的，对称性越强，表示越贵。"),
         ],
         mapping=[
             dict(concept="E(3) 等变", entity="木马旋转下读数不变"),
             dict(concept="标量/坐标分离", entity="观众的两本账"),
             dict(concept="球谐表示", entity="高阶座位"),
             dict(concept="权重共享", entity="同一个权重的变换副本"),
         ],
         boundaries=[
             "真实的 E(3) 群包含连续旋转，不是 8 个离散座位；故事用 C4 离散化示意。",
             "等变网络的坐标更新不是「跟着转」，而是由相对坐标与消息共同决定；平移不变性来自相对量。",
             "高阶张量的维度不是「16 个通道」，而是 (2l+1) 维不可约表示；l=3 时是 7 维。",
         ],
         covers=["m4-geometry-ot", "a2-architecture"],
         art="""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 240" role="img">
<rect x="0" y="0" width="640" height="240" fill="#fbfaf6"/>
<ellipse cx="320" cy="200" rx="150" ry="22" fill="#e9eff5"/>
<circle cx="320" cy="110" r="56" fill="none" stroke="#d8d3c6" stroke-width="2"/>
<g fill="#1f4e79"><circle cx="320" cy="54" r="7"/><circle cx="376" cy="110" r="7"/><circle cx="320" cy="166" r="7"/><circle cx="264" cy="110" r="7"/></g>
<g stroke="#b45309" stroke-width="1.5"><line x1="320" y1="54" x2="376" y2="110"/><line x1="376" y1="110" x2="320" y2="166"/><line x1="320" y1="166" x2="264" y2="110"/><line x1="264" y1="110" x2="320" y2="54"/></g>
<text x="320" y="24" font-size="11" text-anchor="middle" fill="#2b3540">E(3) 旋转木马 · 12 原子分子</text>
<text x="320" y="222" font-size="10" text-anchor="middle" fill="#68727d">旋转后能量读数不变 = 等变/不变</text>
</svg>"""),
]


def main():
    with open("build/stories_meta.json", "w", encoding="utf-8") as f:
        json.dump(S, f, ensure_ascii=False, indent=2)
    print("stories:", len(S))
    for s in S:
        assert len(s["plot"]) >= 4
        assert len(s["boundaries"]) >= 2


if __name__ == "__main__":
    main()
