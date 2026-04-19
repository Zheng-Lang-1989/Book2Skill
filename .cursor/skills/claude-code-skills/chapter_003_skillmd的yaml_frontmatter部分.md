## SKILL.md的YAML Frontmatter部分

### 章节概述
本章介绍了SKILL.md文件的YAML Frontmatter部分，包括name和description字段。YAML Frontmatter定义了skill的元数据，而Markdown Body部分用于调整生成风格和处理逻辑。Skill适用场景包括领域专业化（如公众号写作）、知识积累、复杂工作流自动化、团队标准化以及可复用能力共享。不适合使用Skill的场景有：一次性任务、高度变化的任务以及无法标准化的创意工作。章节还提供了5分钟快速开始指南，以创建一个简单的“代码注释生成器”Skill为例，说明只需创建文件夹和SKILL.md文件即可，无需额外依赖，并支持热重载功能。

### 核心概念
- YAML Frontmatter
- Markdown Body
- gongzhonghao-writer
- 领域专业化
- 知识积累
- 复杂工作流
- 团队标准化
- 可复用能力

### 章节原文
---
name: gongzhonghao-writer
description: 当用户提到"公众号"、"写文章"、"老金风格"等关键词时激活
---
用户可以:
- 修改SKILL.md的Markdown Body部分调整生成风格
- 编辑scripts/*.py改变处理逻辑
- 创建新的templates/定制输出格式

场景类型
示例
为什么适合
领域专业化
公众号写作、技术博客、学术论文
需要预置大量领域知识
知识积累
数据驱动的规则优化
需要持续迭代和版本管理
复杂工作流
Research→写作→质检→发布
需要多步骤自动化
团队标准化
代码审查规范、文档模板
需要统一团队标准
可复用能力
跨项目共享的工具包
需要在多个项目使用
场景类型
为什么不适合
替代方案
一次性任务
没有复用价值
直接在对话中描述
高度变化
每次都不同
灵活的Command
无法标准化
完全依赖创意
保持AI自由发挥
不适合使用Skills的场景：
第二部分：5分钟快速开始（立即见效）
 
本节目的：用最快速度创建第一个Skill，让你立即看到效果！
⏱️ 预计时间：5-10分钟
2.1 创建你的第一个Skill
 
为什么选这个示例？
✅ 最简单，只需要1个文件夹 + 1个SKILL.md
✅ 效果直观，立即看到输出
✅ 无依赖，不需要安装任何东西
✅ 支持Hot Reloading（修改后自动生效）
目标：创建一个"代码注释生成器"Skill，自动为代码添加中文注释。
步骤1：创建Skill文件夹
 
这一步要做什么：创建Skill的文件夹（文件夹名必须与skill名称一致）
Windows系统（PowerShell）：
macOS/Linux系统：
