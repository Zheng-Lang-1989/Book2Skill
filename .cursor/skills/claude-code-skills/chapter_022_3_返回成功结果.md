## 3. 返回成功结果

### 章节概述
本章节展示了函数返回结果的标准化处理模式。通过ProcessResult对象统一封装处理结果，包含success（成功标志）、data（返回数据）、message（处理消息）和errors（错误列表）四个字段。当处理成功时，返回success=True并附带结果数据；当捕获异常时，返回success=False并将错误信息同时放入message和errors字段。此外还定义了_core_process方法作为核心处理逻辑的入口点，该方法设计为可被子类覆盖，以实现不同的处理需求。这种设计模式确保了返回结果的一致性和规范性，便于调用方统一处理成功和失败的场景。

### 核心概念
- ProcessResult
- success标志
- data数据字段
- message消息字段
- errors错误列表
- 异常处理（Exception）
- _core_process核心处理方法
- 子类覆盖

### 章节原文
return ProcessResult(
                success=True,
                data=result_data,
                message="处理成功",
                errors=[]
            )
        except Exception as e:
            return ProcessResult(
                success=False,
                data={},
                message=f"处理失败: {str(e)}",
                errors=[str(e)]
            )
    def _core_process(self, data: str) -> Dict:
        """核心处理逻辑（子类可覆盖）"""
