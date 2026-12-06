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
