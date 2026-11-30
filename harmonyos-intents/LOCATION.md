# 鸿蒙标准意图接入定位精度实验台

## 输入与映射

华为标准意图使用 SDK 提供的 JSON Schema 声明动作和参数。项目适配器接收独立的位置证据：

```json
{
  "name": "SearchTravelLocal",
  "param": {"keywords": "周末游", "travelGuidesType": "CitySelection"},
  "slots": {"src": "device_current", "level": "city"}
}
```

- `name` 和 `param` 遵循华为标准，应用执行器继续接收其原有入参。原型检查已适配动作的顶层字段、类型、部分公开枚举。接入实际应用时仍需按目标版本 SDK 校验嵌套结构、条件必填和执行器返回值。
- `slots` 是项目接口。主要字段有 `src`（位置来源）、`scope`（空间条件）、`level`（所需粒度）、`radius_m`（搜索半径）。导航另用 `from_src` 和 `track`，叫车另用 `pickup_src`。模型只读取标准意图名及归一化槽位。
- `SearchTravelLocal` 的 `keywords`、`city`、`location` 和 `travelGuidesType` 均为可选参数。即使 `param.city` 或 `param.location` 已有值，适配器仍根据位置证据判定来源。示例中的城市值用于回放和构造同参对照；真实调用应先判断能否取本机位置，再补写需要解析的城市。
- 已有语义按等价关系映射到 `StartNavigate`、`RideHailing`、`ViewTravelCardCode`、`SendLogistics`、`ReserveDinningTable`、`ViewLivingIndex`、`ViewLogistics`。原数据中标有 `track=no_route` 的导航样本保留项目意图名。查旅游指数和本地搜索旅游攻略保留为独立意图。网站保留原来的输入入口，选择「鸿蒙标准意图」可运行新版模型。
- 支持的意图范围见 [精度适配映射](../precision/huawei_intents.json) 和[映射核对表](MAPPING.md)。公开目录中的其他标准意图可在 [catalog.jsonl](catalog.jsonl) 查询。暂无等价项的原始场景沿用项目意图，等待业务映射验证。

| 固定 `name=SearchTravelLocal` 和同一组 `param` 的对照 | `slots` | 标签与处理 |
| --- | --- | --- |
| 用本机行政城市筛攻略 | `{"src":"device_current","level":"city"}` | 城市级模糊，仅返回城市 |
| 泛搜本机周边攻略 | `{"src":"device_current","scope":"nearby"}` | 区域级模糊，可返回网格中心 |
| 本机为起点的下游步骤按实际距离取最近 | `{"src":"device_current","scope":"nearest"}` | 精确，受系统权限及规则确认约束 |
| 用用户指定的城市 | `{"src":"named_place","level":"city"}` | 不涉及，不调用本机定位 |
| 只有应用参数，缺失位置来源 | `{}` | 待复核，暂不返回坐标 |

“最近”“步行耗时”和“硬半径”是针对实际下游工具支持的任务约束标注。华为 `SearchTravelLocal` 的公开参数表没有这几个筛选字段。只有编排器确认下游会执行对应操作，才适用这些精度样本。源于目标地点、历史数据或用户指定地址的位置，依相应场景规则判定。

## 小艺的公开接入路径

1. 开发者可在小艺开放平台的自建工作流中，配置单独的大模型节点输出 JSON。用浅层结构表示候选动作和槽位，例如 `{"name":"SearchTravelLocal","slots":{"src":"unknown","scope":"nearby"}}`。该大模型节点需要选择 JSON 输出。官方文档说明，节点本身挂载技能时，输出固定为文本，因此把受保护的工具执行放在后续节点。
2. 由编排器用实际参数来源与计划步骤校验候选槽位。用户指定的城市、用本机定位换算的城市、来源不明的城市编码是三种不同证据。编排器持有原来的 `param`，按单次定位请求把 `name` 和校验过的 `slots` 一并送到判定器。模型生成的槽位可描述任务条件，设备位置来源和授权仍由实际执行上下文确认。
3. 由掌控定位调用与返回的组件执行精度限制。自建工作流可以管住它自己发起的定位或位置插件调用。若系统进一步要覆盖应用在意图执行期间自行发起的定位，系统定位服务还须可靠地关联该次调用和执行上下文，并保有现行权限检查。公开资料未确认量产小艺内置意图允许插入这个节点、将它的槽位带到系统定位服务，或跨应用自发定位请求完成该关联，均保留。当前实现为数据、判定接口和网站模拟，尚未在真机跑通该路径。

参考 [华为标准意图接入规范](https://developer.huawei.com/consumer/cn/doc/doccenter-capabilities/insight-intent-access-specifications#本地搜索旅游攻略)、[意图开发概述](https://developer.huawei.com/consumer/cn/doc/harmonyOS-Guides/insight-intent-definition/)、[小艺开放平台大模型节点](https://developer.huawei.com/consumer/cn/doc/service/large-model-node-0000002471264289/)。

## 数据与评估

共 385 条三分类语义组，分为训练 290、验证 41、测试 54。另有 238 条不涉及和 4 条待复核，没有送入三分类训练。35 条已有记录映射为七个标准意图，另添加 12 条旅游搜索三分类、3 条旅游搜索对照和 4 条待复核。原记录未包含原生参数，保留空缺。人工构造的标准调用参数以 `param` 留在记录中供复核。完整数量和样本见 [dataset_summary.json](data/dataset_summary.json) 和 [location_cases.jsonl](location_cases.jsonl)。

仅用训练集拟合的逻辑回归在语义组独立划分上，验证集 38/41，测试集 53/54。验证集的模糊样本中 2/25 被误判为精确，测试集为 0/33。留出的 6 条旅游攻略样本全部判对。完整结果见 [evaluation.json](data/evaluation.json)。这些数据主要来自规则整理和合成，生产环境效果待验证。本分支的实验台使用 385 条重拟合后的浏览器权重。在网站上，规则核对过的组合才能触发位置输出，权限限制仍然生效。

## 复现

直接用 Git 中已生成的 JSONL 数据训练，依赖安装后可在 CPU 上运行。先独立评估，再按需要用全部三分类数据拟合部署模型。

```bash
git clone --single-branch --branch harmonyos-intent-slots https://github.com/ZhangShaozuo/location_gate.git location-gate-harmonyos
cd location-gate-harmonyos
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r precision/requirements.txt

RUN_ROOT="runs/harmonyos-$(date +%Y%m%d-%H%M%S)"
python harmonyos-intents/build_location.py train --run "$RUN_ROOT/eval"
python harmonyos-intents/build_location.py test --run "$RUN_ROOT/eval"
python harmonyos-intents/build_location.py train --all --run "$RUN_ROOT/full"
```

修改映射后可运行 `python harmonyos-intents/build_location.py prepare` 重建适配数据。它读取仓库现成的归一化数据，无需下载原语料。评估报告与错误明细在 `$RUN_ROOT/eval` 中。

单条测试可以使用全量模型：

```bash
python harmonyos-intents/build_location.py predict --run "$RUN_ROOT/full" \
  --input '{"name":"ViewLivingIndex","param":{"entityId":"C245885"},"slots":{"src":"device_current","level":"city"}}'
```

运行本地实验台：

```bash
python harmonyos-intents/build_location.py export-web --run "$RUN_ROOT/full"
node --test location-precision-lab/test/*.test.mjs
python -m http.server 27872 --directory location-precision-lab/dist
```
