## 查看SKILL.md前几行（YAML部分）

### 章节概述
本段内容展示了一个通过SKILL.md配置文件来定制AI编程助手行为的示例。章节标题指向查看技能文件的YAML配置部分，内容包含一个实际的人机对话示例：用户请求AI为一个计算折扣价格的Python函数添加注释，AI随后生成了带有规范docstring的代码版本。该示例说明了通过预定义技能配置（如code-commenter）可以标准化AI的响应方式，包括要求遵循特定的注释格式（如Args、Returns等字段）。这种工作流体现了通过配置文件而非直接对话来引导AI行为的设计思路。

### 核心概念
- SKILL.md技能文件
- code-commenter代码注释技能
- YAML配置格式
- docstring文档字符串
- AI助手定制
- Python函数注释
- 参数说明（Args）
- 返回值说明（Returns）

### 章节原文
head -n 10 .claude/skills/code-commenter/SKILL.md
claude
你：帮我给这段代码添加注释
def calculate_discount(price, user_level):
    if user_level == "vip":
        return price * 0.8
    elif user_level == "svip":
        return price * 0.7
    else:
        return price
def calculate_discount(price, user_level):
    """
    根据用户等级计算折扣后的价格
    Args:
        price: 原始价格
        user_level: 用户等级（vip/svip/普通）
    Returns:
        折扣后的价格
    """
