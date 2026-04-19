## 六、输出格式

### 章节概述
本章介绍了Skill的输出格式规范，包括字段定义、类型及使用说明。核心字段有name（Skill名称，采用kebab-case小写连字符格式）和description（触发场景描述，用于明确激活条件）。规范强调description应清晰说明触发条件，包含的关键词能提高自动激活准确率。附录C提供YAML Frontmatter快速参考，涵盖最佳实践如命名规范；附录D则列举常用脚本示例，包括简单文本处理和JSON输出等场景。本章旨在帮助开发者正确配置Skill元数据，确保系统能准确识别和触发相应功能。

### 核心概念
- Skill
- 输出格式
- YAML Frontmatter
- kebab-case
- 字段定义
- name字段
- description字段
- 触发场景

### 章节原文
[定义输出结构...]

字段
类型
必
填
说明
示例
name
string
✅
Skill名称（小写、连字
符）
code-commenter
description
string
✅
触发场景描述
当用户要求"添加注释"时激
活
附录C：YAML Frontmatter快速参考
 
最佳实践：
name使用kebab-case（小写+连字符）
description应该明确说明触发条件
description中包含关键词会提高自动激活准确率
附录D：常用脚本示例
 
示例1：简单文本处理
示例2：JSON输出
