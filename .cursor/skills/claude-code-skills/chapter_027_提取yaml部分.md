## 提取YAML部分

### 章节概述
这段Python代码演示了从文档中提取并验证YAML格式内容的方法。代码首先通过find()方法定位文档中的YAML边界标记（三个破折号---），确定起始和结束位置后，使用字符串切片提取中间部分，并通过strip()方法去除多余空白。随后使用yaml.safe_load()对提取的内容进行格式验证，采用try-except结构捕获YAMLError异常。当YAML格式正确时输出成功标记，错误时则打印错误信息并调用sys.exit(1)终止程序。这种技术在处理Markdown等文档的元数据（front matter）时非常实用，能有效确保配置信息的有效性和完整性。

### 核心概念
- YAML格式
- 字符串find()方法
- 字符串切片
- strip()方法
- yaml.safe_load()
- YAMLError异常
- try-except异常捕获
- 边界标记

### 章节原文
yaml_start = content.find('---')
yaml_end = content.find('---', yaml_start + 3)
yaml_content = content[yaml_start+3:yaml_end].strip()
try:
    yaml.safe_load(yaml_content)
    print('✅ YAML格式正确')
except yaml.YAMLError as e:
    print(f'❌ YAML错误: {e}')
    sys.exit(1)
"
