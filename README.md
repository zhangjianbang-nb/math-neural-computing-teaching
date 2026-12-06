# 数学基础驱动的高效神经计算 · 领域研究与教学站

档位：**L3**　创建：2026-12-05　目录：`/Users/whu/workspace/ai_workspace/math-neural-computing-teaching-20261205`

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

