## 普通用户无折扣

### 章节概述
本文档介绍了Claude Skill的目录结构规范和SKILL.md配置文件详解。Skill采用模块化目录设计，包含必需的SKILL.md核心文件，以及可选的scripts/、templates/、config/、docs/、data/等目录，分别用于存放工具脚本、输出模板、运行时配置、内部文档和数据文件。SKILL.md是Skill的核心定义文件，由YAML Frontmatter元数据和Markdown Body详细指令两部分组成。元数据支持name（名称）、description（描述）、context（运行上下文）、model（运行模型）、agent（代理类型）、allowed-too

### 核心概念
- SKILL.md
- YAML Frontmatter
- Markdown Body
- scripts目录
- templates目录
- config目录
- docs目录
- data目录

### 章节原文
else:
        return price
.claude/skills/[skill-name]/
├── SKILL.md                # [必需] Skill核心定义文件（身份证+说明书）
├── scripts/                # [可选] 工具脚本目录（功能模块）
│   ├── processor.py        # Python处理脚本
│   ├── validator.js        # JavaScript验证脚本
│   └── utils/              # 工具函数
├── templates/              # [可选] 模板文件目录
│   ├── output-template.md  # 输出模板
│   └── report-template.md  # 报告模板
├── config/                 # [可选] 配置文件目录
│   └── settings.json       # 运行时配置
├── docs/                   # [可选] 内部文档
│   └── design.md           # 设计文档
└── data/                   # [可选] 数据文件
    └── knowledge-base.json # 知识库数据

目录/文件
是否必
需
用途
生活类比
SKILL.md
✅ 必
需
定义Skill元信息(YAML)+详细指令
(Markdown)
APP的安装包信息+完整
说明书
scripts/
可选
可执行的工具脚本
APP的功能代码
templates/
可选
输出内容的模板
文档模板
config/
可选
运行时配置参数
APP的设置选项
docs/
可选
开发者内部文档
开发手册
data/
可选
静态数据文件
离线数据包
各目录用途说明
 
🎯 重要说明：当前版本不再使用skill.yaml 和prompts/ 文件夹，所有内容统一到SKILL.md 文件
中！
3.2 SKILL.md配置详解
 
SKILL.md  是Skill的核心定义文件，由两部分组成：YAML Frontmatter（元数据）和Markdown 
Body（详细指令）。
YAML Frontmatter字段表

字段名
类型
是
否
必
填
默认
值
说明
name
string
推
荐
目录
名
Skill名称，同时作为/ 斜杠命令
（小写、连字符分隔，最多64字
符）
description
string
推
荐
-
简短描述（最多1024字符），
Claude用此判断是否自动激活
context
string
可
选
-
设为fork 时在独立子代理上下文
中运行（Forked Context）
model
string
可
选
继承
指定运行模型（如opus 、
sonnet 、haiku ）
agent
string
可
选
-
指定代理类型（如Explore ）
allowed-tools
string
可
选
全部
限制可用工具列表（逗号分隔，
如Read, Grep, Glob ）
user-invocable
boolean
可
选
true
是否允许用户通过/ 命令手动调
用
disable-model-invocation
boolean
可
选
false
设为true时禁止Claude自动激
活，只能手动/ 调用
argument-hint
string
可
选
-
参数提示（如[filename]
[format] ）
最小配置示例
 
完整配置示例（公众号写作助手）
 
---
