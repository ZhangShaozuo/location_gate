# 定位精度标准场景覆盖审计与中英双语数据

原库含 373 个标准精度组合，覆盖现网表列出的 17 个领域和 24 个动作。覆盖到动作意味着有标准样本可以评估这个动作，具体位置来源、筛选条件、触发方式仍须按分支核查。本次从原库保留同一组合的一条标准输入，直接补充未覆盖的条件，不生成同义改写、大小写变体、地名替换或单位写法变体。

## 数据范围

| 标准场景 | 原库 | 当前 | 用途 |
| --- | ---: | ---: | --- |
| 精确 | 181 | 195 | 精度三分类 |
| 区域级模糊 | 88 | 93 | 精度三分类 |
| 城市级模糊 | 104 | 109 | 精度三分类 |
| **三分类合计** | **373** | **397** | 训练 299、验证 39、测试 59 |
| 不涉及本机定位 | 235 | 268 | 权限和业务边界对照 |
| 待复核 | 0 | 33 | 缺参照、半径约束或操作信息 |
| 超出范围 | 0 | 2 | 明确请求国家级粒度 |
| **标准场景总数** | **608** | **700** | 所有用途 |

三分类涉及 47 个项目标准意图。扩充核查了 107 个候选，其中 92 个新增、11 个已存在、4 个已属于外部测试。原外测的 30 个新语义组合保持留出。中英采用同一场景标识与划分。每种语言覆盖全部 700 个场景，合并后 1,400 条仍对应 700 个场景。

| 文件 | 内容 |
| --- | --- |
| [zh.jsonl](data/zh.jsonl) | 中文标准意图、槽位和值，以及中文标签 |
| [en.jsonl](data/en.jsonl) | 英文标准意图、槽位和值，以及英文标签 |
| [merged.jsonl](data/merged.jsonl) | 中英文逐对合并 |
| [summary.json](data/summary.json) | 各划分、标签和新增场景族的统计 |
| [coverage.tsv](data/coverage.tsv) | 逐条核查候选、预期标签及新增或留出状态 |
| [live_actions.tsv](data/live_actions.tsv) | 现网动作以及各划分的样本数 |

每条记录的输入仍然只有 `intent` 和 `slots`，目标为 `label`。 `scenario_id` 是语言无关的场景标识，`lang` 标语言，`split` 标用途。合并训练时以 `scenario_id` 为单位划分，两个语言版本始终同集合。

| 标准场景 | 中文意图与槽位 | 英文意图与槽位 | 预期 |
| --- | --- | --- | --- |
| 以指定地点为中心，严格筛选 500 米以内的餐馆 | 查找或推荐餐馆 · 位置来源=指定地点，搜索约束=严格半径，半径分档=阈值以内 | Find or recommend a restaurant · location source=specified place, search constraint=strict radius, radius band=at most 500 m | 不涉及 |
| 有明确目的地，按本机实际步行时间选公交上车站 | 查询公交地铁 · 终点来源=指定地点，位置来源=当前位置，搜索约束=步行耗时 | Look up buses or metro · destination source=specified place, location source=current device location, search constraint=walking time | 精确 |
| 搜本机附近的旅游攻略 | 查找本地旅游攻略 · 位置来源=当前位置，搜索约束=附近 | Find local travel guides · location source=current device location, search constraint=nearby | 区域级模糊 |
| 以本机所在城市索引旅游攻略 | 查找本地旅游攻略 · 位置来源=当前位置，定位粒度=城市级 | Find local travel guides · location source=current device location, requested granularity=city | 城市级模糊 |

本地旅游攻略沿用鸿蒙适配分支的 `SearchTravelLocal` 精度规则，并加入项目通用意图词表。现有标准组合的标签和划分保持原样。

## 覆盖边界

| 仍需核实的场景 | 现有样本或槽位的限制 |
| --- | --- |
| 关闭轨迹记录，但仍在实时导航 | 既有 `track=no_route` 作为无实时追踪场景标注。仅关闭行程记录与暂停实时定位是两种行为，需要上游提供可区分的槽位。 |
| 叫车上车点已明确，但本机位置用于下车目的地 | 现有规则主要检查上车点来源。目的地需定位时，要确定应该返回精确地址、区域还是由用户确认。 |
| 仅查询城市级空气质量与网格级天气预警 | 现有天气规则按城市定档。更细粒度的数据依赖天气服务的输入和返回方式。 |
| 寄件填写上门地址、查派件状态、快递员跟踪 | 已区分本机位置、固定地址和订单状态。快递员的位置属于第三方位置，当前规则没有单独的授权路径。 |
| 一条请求中同时存在多个定位调用 | 数据以单次定位相关任务为单位。任务拆分、调用间位置传递及精度授权需要单独验证。 |
| 真实中英输入、语音 ASR、代码混用及多地区服务差异 | 目前是双语结构化标准样本。真实用户的输入识别、两种语言独立采样和跨地区业务规则仍待验证。 |

复核数据中，`anchor=unresolved` 要求澄清参照点，`radius_band=above_policy_limit` 在没有软硬约束时要求澄清筛选方式。三分类不引入新精度档。也不把「最近」与「只允许使用城市级」之类的矛盾条件当作标准精度样本。

## 验证和接入现有训练

Python 3.10 或更新版本可以生成并校验数据。训练和评估需要 `precision/requirements.txt` 中的依赖。

```bash
python3 bilingual-standard/build.py build
python3 bilingual-standard/build.py verify
python3 bilingual-standard/build.py training-view --language merged --out work-bilingual
python3 -m pip install -r precision/requirements.txt
python3 precision/run.py train --data work-bilingual --run runs/bilingual
python3 precision/run.py test --data work-bilingual --run runs/bilingual
```

将 `--language` 换成 `zh` 或 `en` 可分别生成训练输入，输出目录须为新路径。现有分类器接收统一意图编码和槽位，因此训练视图将中英文映射回同一结构，中英两条记录仍按一个语义组加权。待复核和超出范围样本不参与训练。不涉及样本只进入对照集。该训练方式用于检查定位精度分类，独立的英文意图识别需要真实英文输入与标注评估。
