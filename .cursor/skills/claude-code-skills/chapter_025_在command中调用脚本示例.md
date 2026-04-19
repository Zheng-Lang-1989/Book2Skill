## 在Command中调用脚本示例

### 章节概述
本章节介绍了在Claude Code中调用脚本的实战方法。首先通过质量检测脚本示例展示了脚本调用流程和JSON结果解析规范。章节详细说明了四种参数传递方式：命令行参数适用于简单场景，标准输入用于大量文本，文件传递适合复杂数据，环境变量用于配置信息。结果解析需检查返回码、success字段和errors数组。核心案例为公众号写作8步自动化工作流，从选题过滤到发文前检查，通过数据驱动架构实现配置自动同步。完整Skill目录包含核心脚本、质量检测、配置管理和指令文档，体现了单一职责、明确输入输出、可断点恢复和可观测的设计原则。

### 核心概念
- 脚本调用
- 质量检测
- 参数传递方式
- JSON结果解析
- 多步骤工作流
- 公众号写作流程
- 数据驱动架构
- Skill目录结构

### 章节原文
### 步骤X：执行质量检测
**调用脚本**：
```bash
cd ".claude/skills/gongzhonghao-writer/scripts" && python quality_detector.py "文
章内容" --json
{
  "success": true,
  "data": {
    "ai_score": 15,
    "natural_score": 85,
    "passed": true
  },
  "message": "检测通过"
}
### 5.4 参数传递方式
| 方式 | 适用场景 | 示例 |
|------|---------|------|
| 命令行参数 | 简单参数 | `python script.py "topic"` |
| 标准输入 | 大量文本 | `echo "content" \| python script.py` |
| 文件传递 | 复杂数据 | `python script.py --input file.json` |
| 环境变量 | 配置信息 | `API_KEY=xxx python script.py` |
### 5.5 结果解析规范
**标准输出格式（JSON）**：
```json
{
  "success": true,
  "data": {
    "result_key": "result_value"
  },

Claude Code解析模式：
第六部分：实战案例分析
 
本部分的：通过分析真实的企业级Skill，学习高级设计模式。
6.1 多步骤工作流设计
 
案例：公众号写作流程（8步自动化）
  "message": "处理成功",
  "errors": []
}
当脚本执行完成后，解析输出：
1. **检查执行状态**
   - 返回码为0：执行成功
   - 返回码非0：执行失败，查看错误信息
2. **解析JSON输出**
   - 检查 `success` 字段
   - 提取 `data` 中的结果
   - 如有 `errors`，记录错误信息
3. **应用到后续步骤**
   - 使用解析结果继续工作流
步骤0：选题过滤
    │
    │ worth_writing?
    │
    ├──→ No ──→ 结束，给出建议
    │
    ▼ Yes
步骤1：读取规范
    │
    ▼
步骤2：智能判断（是否需要Research）
    │
    │ need_research?
    │
    ├──────────┬──────────┤
    │          │          │
    ▼          ▼
步骤3      跳过
(Research)
    │          │
    └────┬─────┘
         │
         ▼
步骤4：创作文章
         │
    ┌────┴────┐
    │         │

工作流定义原则：
1. 单一职责：每个步骤只做一件事
2. 明确输入输出：步骤间数据传递清晰
3. 可断点恢复：失败后可以从断点继续
4. 可观测：每个步骤都有状态反馈
6.2 数据驱动架构
 
公众号写作助手的数据驱动流程：
配置文件示例（formulas_config.json）：
    ▼         ▼
步骤5     步骤7
(标题)    (质量检测)
    │         │
    └────┬────┘
         │
         ▼
步骤6：保存 ←── 条件：质量检测通过
         │
         ▼
步骤8：发文前检查
数据收集 → 数据分析 → 自动同步 → 配置更新 → 脚本生效
    │          │          │          │          │
    │          │          │          │          ▼
    │          │          │          │      质检/标题
    │          │          │          │      脚本使用
    │          │          │          │      新配置
    │          │          │          │
    │          │          │          ▼
    │          │          │   formulas_config.json
    │          │          │   brands_config.json
    │          │          │   quality_config.json
    │          │          │
    │          │          ▼
    │          │   sync_config.py
    │          │   （自动同步脚本）
    │          │
    │          ▼
    │   rule_validation_report.json
    │   （分析报告）
    │
    ▼
wechat_articles.json
（原始数据）
{
  "version": "8.0",
  "last_updated": "2025-12-17",
  "formulas": {
    "tool_recommendation": {
      "name": "工具推荐型",
      "pattern": "[品牌词] + [数字] + [推荐词]",

6.3 企业级Skill目录结构
 
公众号写作助手完整结构（V9.0 当前版本适配）：
SKILL.md结构示例：
      "effectiveness": 5.25,
      "example": "Claude Code 5个必装插件，让你的开发效率翻倍"
    },
    "tutorial": {
      "name": "教程词型",
      "pattern": "[动作词] + [品牌词] + [场景]",
      "effectiveness": 1.95,
      "example": "手把手教你用Cursor，从入门到精通"
    }
  }
}
.claude/skills/gongzhonghao-writer/
├── SKILL.md                              (核心定义文件：YAML + Markdown)
├── scripts/
│   ├── core/
│   │   ├── quality_detector.py           (质量检测)
│   │   ├── title_generator.py            (标题生成)
│   │   ├── title_scorer.py               (标题评分)
│   │   ├── topic_filter.py               (选题过滤)
│   │   └── pre_publish_checker.py        (发布检查)
│   ├── collectors/
│   │   └── collect_time_range.py         (数据收集)
│   └── utils/
│       └── fix_feishu_format.py          (格式修复)
├── config/
│   ├── formulas_config.json              (公式配置)
│   ├── brands_config.json                (品牌配置)
│   ├── quality_config.json               (质检配置)
│   └── sync_config.py                    (同步脚本)
├── instructions/
│   └── workflow.md                       (详细指令)
└── DATA_DRIVEN_WORKFLOW.md               (数据驱动文档)
---
name: gongzhonghao-writer
description: 当用户提到"公众号"、"写文章"、"老金风格"等关键词时，自动激活AI写作助手系统
---
