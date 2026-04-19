## 创建Skill文件夹（名称必须小写，用连字符）

### 章节概述
本章节介绍了如何创建Claude Skill文件夹及其核心文件。首先创建Skill文件夹时必须遵循严格的命名规范：文件夹名称必须全小写，只能使用小写字母、数字和连字符（-），禁止使用空格、下划线或特殊字符，且文件夹名需与YAML配置中的name字段保持一致。使用PowerShell命令New-Item可快速创建目录结构。其次需要创建SKILL.md文件作为Skill的核心定义文件，该文件由YAML Frontmatter元数据区和Markdown Body内容区组成。遵循这些规范可确保Skill被Claude正确识别和加载。

### 核心概念
- Skill文件夹
- 命名规范
- 小写字母
- 连字符命名
- name字段
- SKILL.md文件
- YAML Frontmatter
- PowerShell命令

### 章节原文
New-Item -ItemType Directory -Path ".claude\skills\code-commenter" -Force

💡 命名规范：
文件夹名必须与YAML中的name 字段一致
只能使用小写字母、数字、连字符（-）
不能有空格、下划线或特殊字符
步骤2：创建SKILL.md文件
 
这一步要做什么：创建Skill的核心定义文件（YAML Frontmatter + Markdown Body）
创建文件 .claude/skills/code-commenter/SKILL.md ：
Windows（PowerShell）：
