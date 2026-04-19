## 二、核心能力

### 章节概述
本章节聚焦Skill系统的核心能力建设，重点涵盖爆款标题生成的5大公式和老金风格文章创作方法。V9.0版本进行了关键设计升级：采用SKILL.md单文件入口替代传统yaml+prompts多文件结构，实现Hot Reloading使修改即时生效，脚本按core/collectors/utils三类分类管理，配置参数统一存放于config/目录，并通过YAML Frontmatter常驻与Markdown Body按需加载实现渐进式披露。第七部分提供故障排查指南，针对Skill未激活等常见问题给出诊断方案，涵盖文件格式、配置描述、路径正确性等可能原因，同时引入9维度质量检测和选题自动过滤机制确保

### 核心概念
- 爆款标题生成（5大公式）
- 老金风格文章创作
- SKILL.md单文件入口
- Hot Reloading
- 脚本分类（core/collectors/utils）
- 配置驱动
- 渐进式披露
- YAML Frontmatter

### 章节原文
1. 爆款标题生成（5大公式）
2. 老金风格文章创作

关键设计点（V9.0更新）：
1. 单文件入口：SKILL.md替代skill.yaml+prompts/，简化管理
2. Hot Reloading：修改SKILL.md后立即生效
3. 脚本分类：core（核心）、collectors（收集）、utils（工具）
4. 配置驱动：所有可变参数放在config/目录
5. 渐进式披露：YAML Frontmatter常驻，Markdown Body按需加载
第七部分：故障排查
 
本部分的：快速解决Skill配置和运行中的常见问题。
7.1 常见错误及解决方案
 
错误1：Skill未激活
 
症状：输入触发词没有反应
可能原因：
1. SKILL.md  文件格式错误
2. description  配置不当
3. 文件路径不正确
3. 9维度质量检测
4. 选题自动过滤
