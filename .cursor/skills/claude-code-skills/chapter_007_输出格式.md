## 输出格式

### 章节概述
本文档描述了Skill配置文件的编写规范。Skill由元数据和Markdown指令组成，其中元数据包含name（命名规范为小写、无空格、可使用连字符）、description（描述触发场景）和Markdown Body（详细指令）。采用“渐进式披露“设计理念，元数据常驻内存以快速判断激活条件，指令按需加载以优化性能。配置完成后需进行双重验证：检查文件结构完整性及YAML格式正确性。Skill支持热重载功能，允许在运行时动态更新配置而无需重启应用，从而提升开发效率。

### 核心概念
- Skill配置
- 元数据
- name字段
- description字段
- Markdown Body
- 渐进式披露
- YAML格式
- 文件结构验证

### 章节原文
直接输出添加注释后的完整代码，不要额外解释或对话。
EOF

name ：小写、无空格、可用连字符（如code-commenter ）
description ：清晰描述触发场景，Claude用此判断是否激活
Markdown Body：详细指令，只在Skill被激活后加载
这实现了"渐进式披露"：元数据常驻内存，指令按需加载
步骤3：验证Skill配置
 
验证文件结构：
验证YAML格式：
步骤4：测试Skill（利用Hot Reloading）
 
Windows（PowerShell）：
