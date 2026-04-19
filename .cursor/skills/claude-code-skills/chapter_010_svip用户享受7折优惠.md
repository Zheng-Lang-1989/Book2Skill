## SVIP用户享受7折优惠

### 章节概述
这段资料主要介绍了Claude Code的Skill系统，包括用户等级优惠、Hot Reloading特性、验证清单及目录结构。SVIP用户可享受7折价格优惠。Hot Reloading是Claude Code的重要特性，修改SKILL.md文件后无需重启，下次对话时修改会自动生效。验证Skill工作需检查目录存在、文件格式正确（YAML Frontmatter + Markdown Body）、关键词识别、注释生成规范及自动生效机制。Skill系统采用约定优于配置的目录结构，标准目录位于.claude/skills/下，每个Skill作为独立目录存在，为创建复杂Skill奠定基础。

### 核心概念
- SVIP用户
- 7折优惠
- Hot Reloading
- SKILL.md
- Claude Code
- Skill
- YAML Frontmatter
- Markdown Body

### 章节原文
elif user_level == "svip":
        return price * 0.7

🎯 Hot Reloading体验：修改SKILL.md后，无需重启Claude Code，下次对话时修改会自动生效！
2.2 验证Skill工作正常
 
完整验证清单：
.claude/skills/code-commenter/  目录存在
SKILL.md  文件格式正确（YAML Frontmatter + Markdown Body）
说"添加注释"等关键词时Claude能识别
生成的注释符合规范
修改SKILL.md后自动生效（Hot Reloading）
2.3 恭喜完成！
 
如果上面的测试都成功了，你已经创建了第一个可用的Skill！
下一步建议：
继续学习第三部分，了解完整的目录结构
尝试为你的工作领域创建专属Skill
第三部分：目录结构详解
 
本节目的：深入理解Skill的标准目录结构，为创建复杂Skill打基础。
3.1 标准目录结构
 
Skills采用约定优于配置的目录结构，每个Skill都是 .claude/skills/  下的一个独立目录：
