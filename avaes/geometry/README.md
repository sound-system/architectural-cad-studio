# AVAES 空间几何引擎 0.1.0

独立纯 Python 数值核心，Python 3.10+；无需 pip、GPU、AutoCAD 或专业声学软件。沿用 `avaes/minimal/schema.json` 的米/度、右手系 Z 向上约定，保留既有数据模型与原厂 Gate 0。

- 方位角从 +X 起，逆时针向 +Y；仰角向上为正、俯角为负。
- 设备位置直接读取最小模型，当前模型不保存俯仰角，因此 CLI 强制提供仰角，不擅自推断安装方向。
- 输出三维/水平距离、接收点方位/仰角、与轴向的三维夹角。纯竖直方向方位角为 null；同点不定义方向。
- 射线与无限平面相交时区分 hit / behind / parallel / coplanar。仅平面交点不证明落在有限观众区内；实际边界须在后续观众区模块内判断。
- 不含声压级、声学覆盖、反射、近场、波束、扬声器模型或吊挂安全；输出不作为施工依据。

## 运行（仓库根目录）

```powershell
pwsh -NoProfile -File avaes/minimal/Validate-Avaes.ps1 -Path avaes/minimal/example.json
python avaes/geometry/geometry.py --model avaes/minimal/example.json --equipment-id speaker --receiver 4 3 1.2 --elevation-deg -20 --plane-z 1.2
python -m unittest discover -s avaes/geometry -v
```

在 Linux 上使用 python3。CLI 仅校验本次消费的模型字段，完整结构/拓扑校验仍由 Validate-Avaes.ps1 负责。

## 解析基准

纯几何示例：轴起点 (0,0,3.2 m)，向 +X 俯指 8°，水平耳平面 z=1.2 m，交点 X=14.230739 m。同一轴与前端 (6,0,1.2 m)、后端 (26,0,5.2 m) 定义的斜耳平面相交于 X=9.396817 m。两个交点仅为光学轴向几何，不是 −6 dB 声学边界或实测数据。

## 下一阶段

用新模型描述有限观众区、坐标转换和扬声器指向；另建电声计算模块（距离衰减、到达时间、频带指向性与复数叠加），与几何模块解耦。先验证解析基准，再结合可授权读取的厂家模型与实测数据。
