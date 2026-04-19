## 技能概述

### 章节概述
本章节介绍了一个数据驱动的AI公众号写作技能（Skill）。该技能采用YAML Frontmatter和Markdown Body双层结构：Frontmatter包含name和description核心字段，以及context、model、allowed-tools等可选字段；Body则承载所有详细指令、规则和流程。新版本简化了配置，移除了version、author、triggers、prompt_files等旧版字段。推荐的内容结构模板涵盖四大模块：爆款标题生成（5大公式）、老金风格文章创作、9维度质量检测和选题自动过滤，形成完整的公众号内容生产工作流。

### 核心概念
- YAML Frontmatter
- Markdown Body
- SKILL.md
- 爆款标题生成
- 老金风格文章创作
- 9维度质量检测
- 选题自动过滤
- 数据驱动的AI公众号写作

### 章节原文
本Skill提供数据驱动的AI公众号写作能力，包括：

💡 关键变化：
YAML Frontmatter：name 和description 为核心字段，还支持context 、model 、allowed-
tools 等可选字段
Markdown Body：所有详细指令、规则、流程都在这里编写
不再需要：version 、author 、triggers 、prompt_files 等旧版配置
3.3 Markdown Body编写规范
 
Markdown Body是SKILL.md的核心部分，包含所有详细指令。推荐遵循以下结构：
推荐结构模板
 
- 爆款标题生成（5大公式）
- 老金风格文章创作
- 9维度质量检测
- 选题自动过滤
