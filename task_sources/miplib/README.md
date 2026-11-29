# MIPLIB 两个开放实例的数据准备

核查日期：2026-11-29 UTC。此目录是离线数据资产与验收器参考；没有运行下载的项目代码，没有向 MIPLIB 提交结果，也没有修改网站或后端。

| 实例 | 方向 | 公开最好可行目标 | 状态 | 变量（其中二元） | 约束 | 矩阵非零项 |
| --- | --- | --- | --- | --- | --- | --- |
| liu | 最小化 | 1082，解 ID 6，2026-09-22 | open | 1156（1089） | 2178 | 10626 |
| assign1-10-4 | 最小化 | 422，解 ID 1，2018-10-13 | open | 572（520） | 582 | 28280 |

这两个数是固定日期的可行解基线，均未标为最优。`miplib2017-v37.solu` 对二者写的是 `=best=`。独立验收可以证明提交向量可行、重算目标以及是否低于基线；不能据此证明全局最优。数据源是 [liu 官方页](https://miplib.zib.de/instance_details_liu.html)、[assign1-10-4 官方页](https://miplib.zib.de/instance_details_assign1-10-4.html) 和 [版本 37 目标列表](https://miplib.zib.de/downloads/miplib2017-v37.solu)。

`liu` 模型提交者为 X. Liu，领域是 VLSI floorplan/placement。当前解作者为 Yicheng Huang、Wenzhi Gao、Dongdong Ge、Madeleine Udell、Yinyu Ye，页面描述为 LLM4MIP。`assign1-10-4` 模型提交者为 Robert Fourer，其解说明为 MIPLIB2017 problem selection，未注明个人求解者。两者的官方页面均说明从 MIPLIB2010 导入。

## 原始文件与派生文件

原始 `.mps.gz`、版本化 `.best-N.sol.gz`、HTML 页面、`.solu` 列表与 checker ZIP 全部保留。解文件的原 URL 路径见 `manifest.json`。同名无 `.gz` 文件是逐字节解压结果；未改列名、数值、排序或约束。

- `*.sparse.json`：构建期从原始 MPS 生成的稀疏模型。变量按 COLUMNS 首次出现顺序编号；约束 `terms` 为 `[变量索引,整数系数]`；`upper: null` 表示正无穷。
- `*.baseline.json`：完整变量顺序的提交格式示例，所有值为十进制字符串。原始 `liu` 解仅显式列出 437 个非零/给定变量，剩余变量按零补齐后已逐约束精确检查。`assign1-10-4` 解列出了全部 572 个变量。
- `verified-baselines.json`：原始规模核对、变量/约束类型、目标、三个真实变量示例、首条约束和完整目标系数。
- `manifest.json`：每个原文件/派生文件的 SHA256、大小、来源或生成关系；`SHA256SUMS` 也包括 manifest 自身，排除其自身以避免递归。
- `minimal-excerpts.txt`：从实际原文件截取的最小阅读示例，明确是不完整片段，不能当成完整模型或提交。

## 使用条款结论

**未找到这两个继承自 2010 的模型及各自解文件的逐实例明确许可，因此没有把它们标成 CC BY-SA 或 MIT。** 当地保存原件、生成实验资产与核查已经完成；公开镜像原模型/解/派生矩阵前，仍需要取得明确的逐实例授权依据。可以先在任务说明中提供官方来源链接与公开事实，不给模型套上未经证实的许可证。

[MIPLIB 作者论文第 3.1 节](https://link.springer.com/article/10.1007/s12532-020-00194-3) 说明：2017 新投稿首次强制附带可再分发许可，默认 CC BY-SA 4.0，但允许其他许可；旧 2010 投稿保留原投稿信息。论文指向每项投稿 `.meta` 内的许可信息。我们只读访问该官方 [submissions 仓库](https://git.zib.de/miplib2017/submissions) 时收到 HTTP 429，响应保存在 `submissions_repository.html`，尚未获得这两项 `.meta`。网页和 MPS 本身均未包含逐项授权声明。

下载的 testscript ZIP 中 `LICENSE` 是 Copyright 2019 Zuse Institute Berlin 的 MIT 文本，单独保存为 `checker-software-LICENSE.txt`。**此许可适用于其软件和文档，不应扩张为 MPS 数据或研究者解文件的许可。** 本目录自编转换器与参考验收器没有复制该项目实现。

## 格式与独立验收设计

[作者论文第 3.3 节](https://link.springer.com/article/10.1007/s12532-020-00194-3) 明确全库将最大化实例转为最小化。两份实际 MPS 无 OBJSENSE；只有一个 N 类型目标行，目标行没有 RHS/常数项，所以显式写 `sense:min, offset:0`。这些判断不是猜测原应用的方向。

两份原件都只使用 `NAME / ROWS / COLUMNS / RHS / BOUNDS / ENDATA`、INTORG/INTEND 标记与 UP 边界。系数、RHS、边界和当前解中的全部数值都是整数。连续变量默认下界 0、上界无穷；标记为整数的每个变量都显式给出 UP 1，因而确认为二元。`liu` 使用 1122 条 L 和 1056 条 G；`assign1-10-4` 使用 520 条 G 和 62 条 E。`liu` 一条 COLUMNS 记录可含两对行/值，转换器处理两对，重复矩阵项相加，未指定 RHS 为 0。格式依据：[MOSEK 官方 MPS 文档](https://docs.mosek.com/latest/capi/mps-format.html)。

`prepare_assets.py` 有意只接受此次实测子集，未知段、未知行/变量、多 RHS/边界集合、重复 RHS/UP、格式不完整、非整数系数、未结束整数块、非 UP 边界或未显式 UP 1 的整数变量均拒绝。它不是通用 MPS 导入器。以后扩题时必须专门支持并验证或明确拒绝 OBJSENSE/OBJNAME、目标常数、其他 N 行、RANGES、LO/FX/FR/MI/PL/BV/LI/UI/SC/SI、科学记数法/D 指数、空字段续行、定宽名称、半连续/半整数、SOS、indicator、二次项和其他扩展，不能静默略过。

在线提交建议只接受四字段对象：`schema`、`instance`、`sourceMpsSha256`、`values`。`values` 必须是与完整变量顺序等长的数组，值是严格十进制字符串，最多 24 位整数和 12 位小数。不要接受提交者传来的矩阵、目标系数、变量类型、容差或声称的分数。示例完整向量在 baseline.json；三个变量片段见 minimal-excerpts.txt。

`check-assignment.mjs` 是无依赖独立参考实现：将十进制字符串精确乘以 10^12 得 BigInt，逐一检查原变量边界、整数性、全部 L/G/E 约束，再重算目标。所有系数为整数，故过程中完全无浮点误差，精确可行取零容差，不会因约束 epsilon 制造虚假的纪录。此严格规则可能拒绝某些只在求解器浮点容差内成立的解；应让贡献者修复/精确化连续变量，不能称其与官方容差 checker 完全等价。超过 12 位小数的有理数目前也不支持，应另开有理数提交版本，不能静默舍入。

验收成本为 O(变量数 + 非零项数)，只需普通 CPU，无 GPU，无求解器许可证。浏览器可作本地预检；排名必须由服务器对固定模型再次验收，不能相信客户端通过标志。服务层还应限制请求字节数、数组长度和小数文本长度；不得执行贡献者上传的程序。BigInt 在本地测试范围内可精确比较低于基线的目标，仍只代表更好可行解。

## 已运行的验证

只运行本目录自编标准库 Python 和本目录自编 JS。Python 用 Fraction 精确有理数；JS 用 BigInt 定点数；两条独立算术路径均零容差接受原始最佳解，并重算得到 1082、422。两个模型的全部规模与官方统计一致。

```sh
python3 prepare_assets.py
node test-assets.mjs
node check-assignment.mjs liu.sparse.json liu.baseline.json
sha256sum -c SHA256SUMS
```

14 条真实实例测试向量包括两个基线、全零不满足约束、缺变量、NaN、负边界、小数二元变量、实例错配；另有 11 条微型边界测试覆盖精确 0.5、等式两侧各 10^-12 违反、微小整数性/边界违反、过多小数位、指数/Infinity/数值类型拒绝、伪造目标字段拒绝以及大整数精确计算。没有调用或编译下载的官方 solchecker，没有使用商业求解器，也没有做任何上游提交。
