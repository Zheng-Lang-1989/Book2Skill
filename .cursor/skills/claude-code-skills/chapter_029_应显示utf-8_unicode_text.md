## 应显示：UTF-8 Unicode text

### 章节概述
本文档介绍了Claude Code中Skills的配置与管理方法。Scripts主要支持Python和Bash，推荐使用Python以获得更好的生态和跨平台支持。Skill通过YAML Frontmatter中的description字段实现自动激活，Claude Code会根据该描述判断触发时机。每个Skill对应.claude/skills/下的独立目录，可创建多个，但需注意避免description重复导致的冲突。更新Skill时应在SKILL.md开头添加版本历史章节。单个SKILL.md建议不超过1000行，过长会影响加载速度和AI理解，可考虑拆分为子Skill或使用scripts。

### 核心概念
- Scripts
- Python
- Bash
- Skill
- YAML Frontmatter
- description字段
- 自动激活
- .claude/skills/

### 章节原文
请列出当前已加载的所有Skills

Q4：scripts支持哪些语言？
 
A：主要支持Python和Bash。推荐Python，因为生态好、跨平台、易维护。JavaScript也可以，但不如
Python常用。
Q5：如何让Skill自动激活？
 
A：在SKILL.md的YAML Frontmatter中配置description 字段。Claude Code会根据description判断
何时激活。例如：
Q6：可以有多个Skill吗？
 
A：可以。每个Skill是 .claude/skills/  下的独立目录，可以有任意多个。
Q7：Skill之间会冲突吗？
 
A：如果description中描述的触发场景重复可能会冲突。建议每个Skill使用独特的触发场景描述。
Q8：如何更新Skill版本？
 
A：在SKILL.md的Markdown Body开头添加"版本历史"章节，记录每次变更。例如：
Q9：SKILL.md多大合适？
 
A：建议单个SKILL.md不超过1000行。太长会影响加载速度和AI理解。大的Skill应该考虑拆分成多个子
Skill或使用scripts/。
Q10：如何调试Skill？
 
A：
1. 验证YAML Frontmatter格式
2. 手动运行scripts/中的脚本测试
3. 检查description是否清晰
4. 查看Claude Code的Skill加载日志
---
description: 当用户要求"添加注释"或"代码注释"时激活
---
