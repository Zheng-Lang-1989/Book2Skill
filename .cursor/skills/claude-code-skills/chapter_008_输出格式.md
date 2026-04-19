## 输出格式

### 章节概述
这是一段关于Claude skill配置文件的资料，定义了一个名为code-commenter的代码注释技能。该技能在用户请求为代码添加注释时自动激活，支持三种触发词：添加注释、代码注释、注释代码。配置要求输出纯JSON格式，包含summary和concepts两个字段，不输出任何额外解释。资料还提供了PowerShell命令用于创建或更新该skill配置文件，文件保存路径为.claude/skills/code-commenter/SKILL.md，使用UTF-8编码。

### 核心概念
- code-commenter
- skill配置
- JSON输出格式
- 触发词
- 添加注释
- 代码注释
- 注释代码
- SKILL.md

### 章节原文
直接输出添加注释后的完整代码，不要额外解释。
'@ | Out-File -FilePath ".claude\skills\code-commenter\SKILL.md" -Encoding utf8
cat > .claude/skills/code-commenter/SKILL.md << 'EOF'
---
name: code-commenter
description: 当用户要求"添加注释"、"代码注释"或"注释代码"时，自动为代码添加清晰的中文注释
---
