## 目录结构

### 章节概述
这段资料描述了Skill项目的目录结构规范。系统由四个核心组件构成：SKILL.md作为定义文件，scripts目录存放可执行脚本，templates目录管理输出模板，config目录存储配置文件。创建新Skill时会显示确认信息并提供后续操作指引。附录B提供了SKILL.md的完整模板规范，包含name和description字段，其中description字段定义了关键词触发机制，当用户提及指定关键词时，系统自动激活对应的Skill提供相应功能。

### 核心概念
- SKILL.md
- scripts目录
- templates目录
- config目录
- Skill创建流程
- 关键词触发机制
- 核心定义文件
- 输出模板

### 章节原文
- SKILL.md: 核心定义文件
- scripts/: 可执行脚本
- templates/: 输出模板
- config/: 配置文件
EOF
echo "✅ Skill创建完成: ${SKILL_DIR}"
echo ""
echo "下一步:"
echo "1. 编辑 ${SKILL_DIR}/SKILL.md"
echo "2. 填写description字段"
echo "3. 编写Markdown Body内容"

附录B：SKILL.md完整模板
 
---
name: skill-name
description: 当用户提到[关键词1]、[关键词2]或[关键词3]时，自动激活本Skill提供[核心能力]
---
