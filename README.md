# 定位精度判定

本项目用意图和位置槽位判定本机定位所需的精度，分为精确、区域级模糊和城市级模糊。

| 入口 | 内容 |
| --- | --- |
| [归一化数据与训练](https://github.com/ZhangShaozuo/location_gate/tree/normalized-coverage) | 原版意图和槽位数据，含训练与评估说明 |
| [鸿蒙标准意图适配](https://github.com/ZhangShaozuo/location_gate/tree/harmonyos-intent-slots) | 华为标准意图映射、适配数据和模型代码 |
| [鸿蒙适配版训练指令](https://github.com/ZhangShaozuo/location_gate/blob/harmonyos-intent-slots/harmonyos-intents/LOCATION.md#复现) | CPU 训练、单条测试和本地实验台运行方式 |
| [在线定位精度实验台](https://zhangshaozuo.github.io/location_gate/) | 输入意图和槽位，查看精度标签及模拟位置返回结果 |
| [手机端定位保护 Demo](https://zhangshaozuo.github.io/location_gate/mobile-demo/) | 切换任务和保护开关，对照智能体实际收到的位置数据 |
