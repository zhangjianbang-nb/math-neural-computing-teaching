# 数学基础驱动的高效神经计算 · 领域研究与教学站

档位：**L3**　创建：2026-12-05　目录：`/Users/whu/workspace/ai_workspace/math-neural-computing-teaching-20261205`

线上：https://zhangjianbang-nb.github.io/math-neural-computing-teaching/ （GitHub Pages，`gh-pages` 分支）
仓库：https://github.com/zhangjianbang-nb/math-neural-computing-teaching （public）

**本项目合同下限：全站正文 ≥ 4,000,000 可见字符（正文口径，不数字段名；以 `site/contract.json` 为准）。**
技能默认的 5,000,000 仅作参考，本项目按用户指定的 400 万字验收；每个内容单元 ≥ 500 字。
`verify_site.py --phase all` 的 `E-VOLUME` / `E-THIN` 会拦；
开工先按 `references/teaching-templates.md` 的「字数下限与预算表」立项。
L1 只用于试水草稿，不得称为交付。

## 目录

```
research/    检索台账、逐篇笔记、ChatGPT 评审归档
teaching/    故事/理论/题库的人读稿
site/        index.html + data/*.json（唯一真源）+ bundle.js
```

## 执行顺序（不许跳阶段）

### Phase A 研究

1. 读 `references/paper-analysis-template.md`，按 10 节写 `research/papers/<id>.md`。
2. 填 `site/data/directions.json`、`algorithms.json`、`papers.json`、`evolution.json`、`coverage.json`。
3. 三渠道检索状态如实写进 `coverage.json`（Google Scholar / ChatGPT / YouTube，失败写 fallback）。
4. ChatGPT 评审全文放 `research/chatgpt/`，处置写 `decisions.md`。

### Gate A

```bash
S=~/.zcode/skills/ai-domain-research-and-teaching
python3 $S/scripts/verify_site.py --site site --profile L3 --phase research
```

### Phase B 教学

1. 按 `references/teaching-templates.md` 写故事、理论卡、五层题库。
2. 填 `site/data/stories.json`、`theory.json`、`assessments.json`。
3. `teaching/*.md` 与 JSON 同步（以 JSON 为准）。

### Gate B

```bash
python3 $S/scripts/verify_site.py --site site --profile L3 --phase teaching
```

### Phase C 网站

```bash
python3 $S/scripts/bundle_data.py --site site
python3 $S/scripts/verify_site.py --site site --profile L3 --phase all
```

然后截图亲眼看（至少 3 页）：

```bash
chromium --headless --disable-gpu --hide-scrollbars --window-size=1440,1000 \
  --screenshot=shots/home.png "file://$PWD/site/index.html#/home"
```

交互验收（推荐，需 puppeteer-core）：

```bash
node ~/.zcode/skills/ai-domain-research-and-teaching/scripts/e2e_site.js site
```

## 数据字段

完整 schema 见 `~/.zcode/skills/ai-domain-research-and-teaching/references/site-data-schema.md`。
所有文本不得为空；`domain.stats` 必须与数组长度一致；`coverage.gaps` 至少 1 条。

## 禁止

- 空白卡片 / TODO 占位 / 假论文 / 假引用 / AI 生成图冒充论文原图
- 只跑断言不看截图就交付
- 总量不到 400 万字就交付 / 单页不到 500 字就上站
- 把"检索不到"写成"该领域没有"

## 验收记录

### 第 1 轮（2026-12-07）

- 机检：`verify_site.py --phase all` 通过，0 error / 0 warning；全站可见正文 4,130,735 字符，高于合同下限 4,000,000。
- 工程与交互评审：58/100。主要问题集中在移动端公式横向溢出、对比度不足、无障碍标签缺失、筛选状态不持久、全局搜索只跳论文页、作答草稿与掌握状态不恢复、摘要级论文的阅读级别披露不足、空结果与无效详情页缺少统一出口。
- 内容评审：评审代理运行 103 分钟无产出后被终止，未形成独立评分；因此本轮没有可用的内容分，不能宣称"双评审通过"。
- 外部评审：本轮 chatgpt.com 不可达，未执行 ChatGPT 评审；`summary.json` 的 `external_review` 已如实记录。

### 第 1 轮修复

- 公式：`.katex-display` 允许横向滚动，打印时恢复可见；移动端详情页不再被公式撑宽。
- 可读性：提高弱化文字对比度；侧栏品牌从重复 `h1` 改为 `.brand-title`，全页只保留一个 `h1`。
- 无障碍：菜单按钮补 `aria-label/aria-expanded/aria-controls`，导航补 `aria-current`，筛选项与作答区补标签，Esc 关闭移动菜单。
- 搜索：顶栏回车改为进入 `#/search`，一次检索论文、算法、理论卡与故事，并显示分组计数与零结果提示。
- 筛选：论文/算法/题库的筛选值写入页面状态，路由重渲染后保持；零结果时显示可读空状态。
- 练习：作答草稿按题号写入 localStorage 并在重渲染时回填；"已掌握/未掌握"可切换、可取消，按钮 `aria-pressed` 与提示同步。
- 诚实披露：论文列表不再声称"完整 10 节分析"；摘要级论文详情页顶部加警告，相关小节标注"摘要级/通用示例"。
- 无效路由：统一为带 `h1` 与返回首页链接的未找到页面；页面标题随路由更新。

### 第 2 轮（2026-12-07）

- 机检：`verify_site.py --phase all` 通过，0 error / 0 warning；全站可见正文 **4,140,136** 字符。
- 评审代理：工程评审与内容评审两个代理均在 5 分钟时限后继续运行，超过 20 分钟仍无产出，被终止；因此**没有第二轮独立代理分数**。本轮改为主控自评，不冒充双代理通过。
- 主控自评：**84/100**（工程与交互 86、内容与事实 79、诚实披露 88、视觉与移动端 84）。低于「双代理均分 >85」的交付线，按用户「最多 3 轮、第 3 轮后必须交付并披露」的规则，本轮作为第 2 轮记录并披露遗留项。
- 本轮修复：
  - 变量符号（`hat f_k`、`lambda_k` 等）改为 KaTeX 行内公式；理论卡 3/3 渲染成功。
  - 论文详情的 `abstract_only` 显示改为中文「摘要级」。
  - 附录与 `coverage.json` 中残留的「外部评审待补」改为如实披露（ChatGPT 不可达、工程评审完成、内容评审超时终止）。
  - 去模板化：删除 177 次重复的「读到这里要停下来问…」；方法流水线的「承接上一步的误差」改为按步骤名生成；深读小节的「它」占位词清零，改用本单元术语；论文导读的阅读问题按论文标题与方向定制。
  - 全局搜索改为 `#/search`，一次检索论文、算法、理论卡、故事；顶栏占位符改为「搜索全站」。
  - 论文/算法/题库筛选写入 `sessionStorage`，路由往返与刷新后保持；零结果显示空状态。
  - 作答草稿与「已掌握/未掌握」写入 localStorage，重渲染后回填，可切换取消，`aria-pressed` 同步。
  - 移动端 `.katex-display` 横向滚动；390px 详情页 `scrollWidth=390`，无整页横向溢出。
  - 增加「跳到正文」跳转链接；移动菜单打开后焦点进入第一个导航项，Esc 关闭并回到菜单按钮。
- 遗留项（不掩盖）：
  - 64 篇论文全部是 `abstract_only`，方法走查与实验分析是教学推演，不能替代原文；页首与相关小节已标注。
  - 长文仍有可辨认的模板骨架；本轮只清除了最高频的重复句与占位词，没有逐篇重写。
  - 没有独立内容评审分数，也没有 ChatGPT 外部评审；`summary.json` 与 `coverage.json` 已如实记录。
  - 首屏需加载约 12 MB 的 `bundle.js`（gzip 后约 2.3 MB），冷启动在网络较慢时会有等待。


