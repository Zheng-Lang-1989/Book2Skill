## 版本历史

### 章节概述
本章节主要介绍了SKILL.md的版本演变与常见问题解答。版本从V1.0.0（初始版本）发展到V2.0.0，主要变化包括适配新特性、改为单文件结构。FAQ部分覆盖了开发者常遇到的20个核心问题，涵盖：Hot Reloading不生效的排查步骤（检查文件、YAML格式、压缩上下文、重启）、中文路径处理（建议避免或确保UTF-8编码）、MCP工具调用支持、Skill共享与跨项目使用的方法（通过Git或全局配置目录）、版本回退技巧、内置变量${CLAUDE_SKILL_DIR}的使用（用于引用同目录文件）、测试验证流程以及性能优化建议。附录还提供了快速创建脚本。该章节为Skill开发者提供了从基础使

### 核心概念
- SKILL.md
- YAML Frontmatter
- Hot Reloading
- UTF-8编码
- MCP (Model Context Protocol)
- Git仓库
- 全局配置目录（~/.claude/skills/）
- ${CLAUDE_SKILL_DIR}变量

### 章节原文
### V2.0.0 (2025-01-18)
- 适配当前版本新特性
- 改为SKILL.md单文件结构
### V1.0.0 (2025-01-01)
- 初始版本

Q11：Hot Reloading不生效怎么办？
 
A：
1. 确认修改的是SKILL.md而不是其他文件
2. 检查YAML Frontmatter格式是否正确
3. 尝试使用/compact 压缩上下文后重试
4. 最后手段：重启Claude Code
Q12：如何处理中文路径问题？
 
A：Windows上尽量避免中文路径。如果必须使用，确保SKILL.md文件编码为UTF-8（带BOM或不带
BOM都可以，但要一致）。
Q13：Skill可以调用MCP吗？
 
A：可以。在SKILL.md的Markdown Body中可以引用MCP工具。Claude Code会自动识别并调用。
Q14：如何共享Skill给团队？
 
A：将整个 .claude/skills/你的skill/  目录提交到Git仓库。团队成员克隆后即可使用。
Q15：Skill可以跨项目使用吗？
 
A：可以。将Skill放在全局配置目录（~/.claude/skills/）即可在所有项目中使用。
Q16：如何回退到旧版本Skill？
 
A：使用Git回退到旧版本的提交，或者在SKILL.md的版本历史中查看旧版本的内容。
Q17：SKILL.md中可以使用变量吗？
 
A：SKILL.md 支持一个特殊内置变量 ${CLAUDE_SKILL_DIR} ，其他自定义模板变量不支持。
${CLAUDE_SKILL_DIR}  变量说明：
含义：指向当前 Skill 文件（SKILL.md）所在的目录路径
用途：在 SKILL.md 正文中引用同目录下的其他文件（模板、配置、示例等）
示例：
优势：使 Skill 可以组织为包含多个文件的目录结构，而不是将所有内容塞进一个 SKILL.md
如果需要更复杂的动态内容，使用 scripts/ 中的脚本生成
Q18：如何测试Skill是否正常工作？
 
A：
1. 检查SKILL.md文件结构是否完整（YAML + Markdown）
2. 验证YAML Frontmatter格式
3. 手动测试scripts/中的脚本
4. 在Claude Code中测试触发词
请阅读 ${CLAUDE_SKILL_DIR}/templates/code-review.md 中的代码审查模板
请参考 ${CLAUDE_SKILL_DIR}/config/rules.yaml 中的规则配置

Q19：Skill加载很慢怎么办？
 
A：
1. 减少SKILL.md的行数
2. 优化scripts/中的脚本性能
3. 检查是否有不必要的config/文件
Q20：如何学习更高级的Skill开发？
 
A：
1. 阅读公众号写作助手项目中的 SKILL.md 正文
2. 参考官方Skill示例
3. 实践中不断迭代优化
4. 理解渐进式披露和Hot Reloading机制
第九部分：附录
 
附录A：Skill目录快速创建脚本
 
macOS/Linux一键创建脚本：
#!/bin/bash
