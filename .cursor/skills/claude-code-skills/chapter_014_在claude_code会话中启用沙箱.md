## 在Claude Code会话中启用沙箱

### 章节概述
Claude Code沙箱采用三层架构设计：第一层元数据常驻内存用于自动激活判断；第二层Markdown Body中的指令在Skill激活时才加载，可包含数千行详细指令，用完即释放；第三层资源（scripts、templates、config）按需调用。相比旧版本（skill.yaml+prompts/），新版本（SKILL.md）具有显著优势：仅加载元数据降低内存占用、读取单个文件提升激活速度、支持热重载无需重启、单文件管理降低维护成本。SKILL.md不再使用独立的prompts/文件夹，所有提示词统一写在Markdown Body中，可按功能分章节或按工作流阶段组织。

### 核心概念
- 沙箱
- 元数据常驻
- YAML Frontmatter
- 指令按需加载
- 资源按需调用
- SKILL.md
- 提示词工程
- Hot Reloading

### 章节原文
/sandbox
第一层：元数据常驻
├─ YAML Frontmatter的name和description
├─ 始终在内存中，用于自动激活判断
└─ 极小的内存占用（<100字节）
第二层：指令按需加载
├─ Markdown Body在Skill激活时才加载
├─ 可以包含数千行的详细指令
└─ 用完即释放，不占用常驻内存

方式
旧版本（skill.yaml+prompts/）
新版本（SKILL.md）
内存占用
所有prompts常驻
只加载元数据
激活速度
需要读取多个文件
读取单个文件
修改生效
需要重启
Hot Reloading
维护成本
多文件同步
单文件管理
性能优势对比：
第四部分：SKILL.md提示词工程
 
本节目的：掌握在SKILL.md中组织提示词的技巧和最佳实践。
🎯 重要说明：不再使用独立的prompts/ 文件夹，所有提示词内容统一写在SKILL.md的Markdown 
Body中！
4.1 提示词组织方式
 
方式1：按功能分章节组织（推荐）
方式2：按工作流阶段组织
第三层：资源按需调用
├─ scripts/中的脚本只在调用时执行
├─ templates/中的模板只在渲染时读取
└─ config/中的配置只在需要时加载
