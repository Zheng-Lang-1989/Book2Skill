## 01-write.md (Command层)

### 章节概述
本文介绍了Claude Code的Command层和Skills系统设计。/write命令执行时，会读取规则文件、生成标题、应用风格规范并进行质量检测。复杂任务通过Command（入口）+ Skill（能力）的组合实现。渐进式披露原理是该系统的核心设计哲学，其四层结构包括：自动激活（用户无感）、显式调用（Slash命令触发）、深度定制（修改配置）、完全控制（修改代码）。这一设计让新手可直接使用无需学习，同时支持高级用户深度定制，团队也可将最佳实践沉淀到Skills中，实现工作流自动化。

### 核心概念
- Command层
- Skills系统
- 复杂任务
- 渐进式披露原理
- Progressive Disclosure
- 自动激活
- 显式调用
- 深度定制

### 章节原文
当用户输入 /write 时:
1. 读取 `.claude/skills/gongzhonghao-writer/prompts/baokuan-rules.md`
2. 调用 `scripts/title_generator.py` 生成标题
3. 应用 `prompts/laojin-style.md` 风格规范
4. 执行 `scripts/quality_detector.py` 质量检测

复杂任务：Command + Skill（Command是入口，Skill提供能力）
1.3 渐进式披露原理（Progressive Disclosure）
 
这是Skills系统的核心设计哲学，理解它能帮你更好地设计自己的Skill。
核心思想：只在用户需要时才展示复杂功能，避免信息过载。
四层披露结构
 
第一层：自动激活（用户无感）
用户完全不需要知道Skill的存在。
第二层：显式调用（简单控制）
用户通过Slash命令明确触发，获得更可控的流程。
第三层：深度定制（修改配置）
用户可以修改触发条件和参数。
第四层：完全控制（修改代码）
设计优势：
新手可以直接用，无需学习复杂配置
高级用户可以深度定制每个细节
团队可以将最佳实践沉淀到Skills中
1.4 什么时候该用Skills
 
适合使用Skills的场景：
用户："帮我写一篇关于Claude Code的公众号文章"
Claude Code：[检测到"公众号"关键词，自动加载gongzhonghao-writer Skill]
           "好的，我来帮你写..."
用户：/write Claude Code新功能解析
Claude Code：[执行完整的写作工作流]
