## 内容...

### 章节概述
本文档介绍了Claude Code的调试技巧与Skill系统核心概念。调试方面包括三个关键技巧：手动测试脚本、检查文件编码、查看Skill加载日志。通过特定命令可查看所有被识别的Skills及其基本信息。文档FAQ部分阐明了Command与Skill的区别：Command如同“按钮“作为触发器，Skill如同”APP“是能力包，两者配合使用。SKILL.md是Skill的唯一必需文件，没有它系统无法识别Skill。对于SKILL.md的大小，建议控制在1000行以内，太大影响加载速度和AI理解，如内容较多应使用scripts/、config/等资源文件夹进行管理。

### 核心概念
- 手动测试脚本
- 检查文件编码
- 查看Skill加载日志
- Skills识别与基本信息
- Command（触发器）
- Skill（能力包）
- SKILL.md必需文件
- SKILL.md大小限制

### 章节原文
技巧3：手动测试脚本
技巧4：检查文件编码
技巧5：查看Skill加载日志
在Claude Code中输入：
这会显示所有被识别的Skills及其基本信息。
第八部分：FAQ（20个常见问题）
 
Q1：Skill和Command有什么区别？
 
A：Command是"按钮"（触发器），Skill是"APP"（能力包）。Command用于显式触发，Skill用于封装
知识和工具。两者通常配合使用：Command作为入口，Skill提供能力。
Q2：必须要SKILL.md吗？
 
A：是的，SKILL.md  是Skill的唯一必需文件。没有它Claude Code无法识别这是一个Skill。
Q3：SKILL.md可以是任意大小吗？
 
A：理论上可以，但建议控制在1000行以内。太大的SKILL.md会影响加载速度和AI理解。如果内容很
多，考虑使用scripts/、config/等资源文件夹。
