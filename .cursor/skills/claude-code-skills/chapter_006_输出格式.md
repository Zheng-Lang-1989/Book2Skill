## 输出格式

### 章节概述
这是一个Claude代码注释技能的配置文件，定义了当用户要求为代码添加中文注释时系统的行为规范。该技能通过PowerShell脚本创建，使用Out-File命令和here-doc语法生成SKILL.md文件，文件采用UTF-8编码确保中文兼容性。技能配置包含名称、描述和触发关键词（添加注释、代码注释、注释代码），系统将自动为用户提供代码的摘要说明和核心概念清单，以JSON格式返回结果。

### 核心概念
- Claude skill
- 代码注释技能
- PowerShell脚本
- here-doc语法
- Out-File命令
- UTF-8编码
- SKILL.md配置文件
- JSON输出格式

### 章节原文
直接输出添加注释后的完整代码，不要额外解释或对话。
'@ | Out-File -FilePath ".claude\skills\code-commenter\SKILL.md" -Encoding utf8
cat > .claude/skills/code-commenter/SKILL.md <<'EOF'
---
name: code-commenter
description: 当用户要求"添加注释"、"代码注释"或"注释代码"时，自动为代码添加清晰的中文注释
---
