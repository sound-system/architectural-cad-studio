# AVAES 最小数据模型 0.1（独立草案）

此目录针对 architectural-cad-studio 提交 dd7f8a308a6456c1d647c0e0c637b6a88f0b428d 制作，尚未集成到仓库。需要 PowerShell 7（使用 Test-Json 和 JSON Schema 2020-12 支持）。

运行：`pwsh -NoProfile -File ./Run-Tests.ps1`；单独检查：`pwsh -NoProfile -File ./Validate-Avaes.ps1 -Path ./example.json`。

坐标为右手系：X、Y 在水平平面，Z 向上；平面图上 X 向右、Y 向上。空间 origin 为矩形底面左下角，尺寸分别沿 X、Y、Z。方位角从 +X 开始，向 +Y 逆时针增加，范围 [0,360)；不表达俯仰和横滚。设备位置为设备参考点，未校验空间包含或实体尺寸。

schema 验证结构和基础取值；Validate-Avaes.ps1 另行验证集合内 ID 唯一性、引用、端口方向与信号类型。ID 区分大小写；端口 ID 在各型号内部唯一。参数来源在型号层记录，例子使用虚构设备，不能用于实际选型。报告记录校验器及 schema 版本；JSON 无效时 schema 版本为 null。

不包含建筑 plan_spec 映射、设备参数、声学计算、吊挂安全或 CAD 生成。原 Gate 0 的结果不覆盖本模型。本原型使用 PowerShell 7，原仓库的 PowerShell 5.1 兼容性尚未实现；集成前需确定兼容策略和独立依赖。

