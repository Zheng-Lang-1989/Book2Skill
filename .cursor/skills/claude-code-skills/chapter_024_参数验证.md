## 参数验证

### 章节概述
这是一段Python脚本参数验证的代码示例。脚本通过检查sys.argv列表的长度来验证用户是否提供了必要的命令行参数数量。当检测到参数不足时，程序会显示详细的用法说明，包括基本使用格式“python script.py <input>”和带JSON标志的用法“python script.py <input> --json”，并附带具体示例。最后调用sys.exit(1)以错误状态码1退出程序。这段代码展示了如何为命令行工具实现基本的参数验证和用户友好的错误提示功能，帮助用户正确使用脚本。

### 核心概念
- 参数验证
- sys.argv
- 命令行参数
- sys.exit()
- 用法说明
- 帮助信息
- 错误处理

### 章节原文
if len(sys.argv) < 2:
        print("用法: python script.py <input> [--json]")
        print("")
        print("示例:")
        print("  python script.py '测试输入'")
        print("  python script.py '测试' --json")
        sys.exit(1)
