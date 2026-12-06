# 教学稿

- `stories.md`：领域主故事 + 每个方向的微型故事（场景/角色/剧情/映射/边界）
- `theory.md`：按先修顺序的理论课（8 问卡）
- `assessments.md`：五层题库与答案五件套

结构化真源在 `site/data/{stories,theory,assessments}.json`；本目录是人读稿，
写完请同步（以 JSON 为准）。

**视觉三件套**：每个单元除正文外，必须有公式块（`$$...$$`）、表（带 `<thead>`/`<th>`）、
内联 SVG 图（带 `<figcaption>`）。配额见 `site/data/VISUAL_BUDGET.md`；缺项
`verify_site.py --phase all` 会报 `E-VISUAL` / `E-FORMULA`。
