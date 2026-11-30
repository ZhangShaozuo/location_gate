# 原项目意图与鸿蒙标准意图的核对结果

对照范围是 `normalized-coverage/data` 中的 57 个原项目意图和华为公开目录。逐项比较应用实际执行的动作、处理对象以及现有槽位是否足以区分动作。能匹配时更换意图名并保留原位置槽位、精度标签和数据划分。

## 已确认对应关系

| 原项目意图 | 华为标准意图 | 映射条件 |
| --- | --- | --- |
| 开始导航 | `StartNavigate` | 启动导航。标有 `track=no_route` 的项目对照沿用原名 |
| 叫车 | `RideHailing` | 叫车，上车点来源仍由 `pickup_src` 表达 |
| 查看乘车码 | `ViewTravelCardCode` | 查看乘车码，编码来源仍由位置槽位表达 |
| 寄快递 | `SendLogistics` | 发起寄件 |
| 预订餐馆 | `ReserveDinningTable` | 订餐厅座位 |
| 查询环境或生活指数 | `ViewLivingIndex` | 查看空气质量、紫外线、穿衣指数等。SDK 规定执行入参必须有 `entityId`，位置来源仍由 `slots.src` 表达 |
| 查询快递状态 | `ViewLogistics` | 查询既有快递进度，仅为「不涉及」对照 |
| 本地搜索旅游攻略 | `SearchTravelLocal` | 上一版单独加入的标准意图 |

6 个原项目意图的三分类样本做了映射，加上 `SearchTravelLocal` 后，三分类数据使用 7 个标准意图。算上 `ViewLogistics` 对照后共 8 个。本次补映射的 6 条生活指数记录包括 3 条城市级样本和 3 条对照。

## 范围交叉时的处理

| 原项目意图 | 官网中的相近动作 | 保留原名的理由 |
| --- | --- | --- |
| 查询公交地铁、查询公共交通 | `ViewRealTimeBusRoute`、`ViewMetroCrowdingInfo` | 分别查询公交实时到站和地铁拥挤度。现有记录也包括查最近站点、查步行时间和泛查公交地铁，已有槽位无法确认具体查询项 |
| 查询机场航班流量 | `ViewAirportStatus`、`ViewAirportLargeScreen` | 公开能力是指定机场的航班动态或进出港状态。现有意图及槽位没区分航班动态和流量统计 |
| 查询或预订机票、查询或预订火车票、查询已订行程 | `ViewFlightTicket`、`ViewTrainTicket` | 标准动作是查看某张指定车票或机票。原数据含查询可订票、购票和未区分票种的行程查询 |
| 预订酒店、查询酒店详情 | `ViewHotelAppointmentInfo` | 标准动作是查看已预订订单。原数据是找可预订酒店或查询酒店设施 |
| 查找招聘信息 | `ViewJobInfo` | 公开定义是查看已关联的工作信息详情。现有记录搜索候选岗位 |
| 查找设备、打开查找设备界面 | `SearchSmartDeviceLocal`、`FindEBicycle` | 前者用于筛选智能家居设备，后者仅针对电动自行车。现有记录是泛设备场景，包含响铃、查看目标位置和导航 |
| 查找或推荐地点、查询地点详情、查找本地服务 | `SearchHospital` 等具体对象的动作 | 现有位置槽位不足以确认所查的是医院、充电站等具体服务对象 |
| 查询路线、查询路线距离或耗时、结束导航 | `StartNavigate` | 规划路线、查距离和结束导航是各自独立的操作 |
| 查询天气、查询降雨、查询天气预警 | `ViewLivingIndex` | 环境生活指标是单独的查看动作。天气与预警样本未指定对应的指数类型 |
| 查询旅游指数 | `SearchTravelLocal` | 指数查询和攻略搜索的结果及动作不同 |

其余类别继续使用项目意图名。应用自注册动作需要其发布方的参数定义和执行语义才能匹配。

参考 [华为标准意图接入规范](https://developer.huawei.com/consumer/cn/doc/doccenter-capabilities/insight-intent-access-specifications) 和[公开标准意图目录](catalog.jsonl)。可执行映射见 [huawei_intents.json](../precision/huawei_intents.json)。
