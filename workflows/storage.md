# 本地记忆操作

以Skill根目录运行下列命令。Python仅使用标准库。没有Python时直接创建同名目录、Markdown及JSON索引，按下述规则人工更新、检查和检索。无可靠指纹时逐项重读相关实现。不要在记忆目录外写项目缓存。多个会话避免同时改写同一份记录，写前重读避免覆盖。

```text
python scripts/mentor.py init
python scripts/mentor.py index
python scripts/mentor.py find demo 关键词 函数名
python scripts/mentor.py scan projects/demo/scope.json
python scripts/mentor.py accept projects/demo/scope.json
python scripts/mentor.py feedback demo
python scripts/mentor.py check
```

1. init只补缺失目录和入口。维护memory/INDEX.md中的项目代号、项目卡位置、进度入口和未完成任务。每次启动完整读取。笔记放在projects/项目代号/、progress/、user/、feedback/或evolution/。索引和指纹全部可丢弃重建，丢失基线时重新核实。
2. 记录关键证据、位置变化、反馈或纠错后立即写Markdown。按模板填好关联ID。index从笔记生成memory/index.json，保留路径、元数据和反向引用。find自动刷新，按项目检索标题、标签、字段及正文，返回候选位置。偏好单独查global。用户记不清名字时拆成业务别名、数据操作和历史问题分别查。打开原笔记核对后再查源码。多个候选无法排除时只问决定定位的差异。
3. scan只比较，不更新基线。每次先核对清单覆盖范围。accept只供完成核实后显式调用，不会证明源码已读。缺失文件先确认删除和影响，再修订清单。每个功能独立使用一个清单。feedback统计当前项目待复盘的独立事件，通用问题使用global单独统计。
4. 完成阶段时合并重复笔记，按实际实现提取公共部分，保留产品差异和原业务检索词。更新引用、入口和返回点后再移除冗余。执行check检查格式、重复ID及缺失引用。工具无法判断证据真假，必须人工复核。操作失败时说明未保存的内容，保留最近可靠状态。
