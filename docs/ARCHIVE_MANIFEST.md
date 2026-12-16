# A#387 归档清单与缺口对账（2026-12-16 12:05–12:07；A#393 18:08 更新续传进度）

> 触发：施子催「盘点家产，归档了嘛，没有就尽快了」。
> 口径：所有本地数为本轮现场实测，标注取法与时刻；远程仓为 GitHub MCP 实读。

## 一、本地家底（2026-12-16 12:05 实测）

| 层 | 数量 | 取法 | 体量/备注 |
|---|---|---|---|
| 素材 expanded | 10,886 篇 | `find world_building/expanded -maxdepth 2 -name '*.md' \| wc -l` | 产能层，按 11 个子目录分库 |
| 金句 | 31,399 条 | 读 `world_building/golden_quotes/worldview_quotes.json` | json 12.94MB（12,944,891B） |
| 真人物卡 | 20 张 | `character_cards/001–020_*.md` | 212K；另有总索引/关系图谱/网络扩展 3 份非人物卡 |
| 群体参数卡 | 62 张 | society9＋economy8＋military9＋geography9＋system18＋thought9 | 分六库 |
| 故事原型 | 11 篇 | `story_prototypes/*.md` | — |
| B 类小品 | 29 篇 | `b_class/*.md` | — |
| 待办 | 173 题 | `ls gap_tasks/*.json \| wc -l`（动态量，报时刻） | 12:02:07=173 |
| 快照 | 索引 294 条 / 目录 424 | `snapshots/snapshot_index.json` 条数；`snapshots/snapshot_*` 目录 | 索引 124,463B |
| 坑册 | 末号 897，1,497,900B | `踩坑手册.md` | 判据层，尾换行 True |
| 演化日志 | 911 段，11,230,009B | `evolution_log.md`，段数 `grep -ac '^## 第'` | 尾换行 True |
| 探针目录 | 97 个 | `probe_A* / probe_B*` | 过程层，不归档 |
| 引擎代码 | world_engine 746 文件 / 15M | 含 reaction_engine.py 82,486B、event_classifier.py 21,246B、chain_run.py 115,703B | 多数为历史探针脚本 |

## 二、本地备份现状

- 本轮新打：`backups/明末引擎关键文件备份_20261216_1205_归档巡检.tar.gz`，6.02MB，44 条目（25 md / 10 py / 2 json），`gzip -t` 通过。
- 包内：config.yaml、6 个核心 .py、4 个启动脚本、self_loop_state.json、日志、坑册、20 人物卡、reaction_engine/event_classifier/chain_run/world_run、金句 json。
- 缺口：上一份本地轻量包停在 12-08（chains_before_A292 / wsl_before_A292），中间 8 天无 tar；本轮已补。
- 根目录另有 29 份 9/5–9/6 全量核心资产包（tar.gz），backups/ 内 56 份历史包。

## 三、远程仓现状（Shizi001-Byte/mingmo-small-world，main，12:06 实读）

归档前：
- `README.md`（1,853B，2026-10-16）：定位页，旧家底数 9437 素材 / 11542 金句 / 20 卡。
- `docs/` 仅 3 篇早期骨架：simulation_step_28.md、social_rules_farmers.md、world_engine_overview.md。
- 人物卡、参数卡、金句、坑册、日志、引擎源码、快照：**全部未上仓**。

本轮已上仓：
- README.md 更新：现家底读数＋仓内目录＋归档边界。commit `b2ee91e94053a70292b80ff53b684a8585b4f992`，blob `a98532b39fb149f65aedc8ebe095c7763de8d8b7`，2,350B。

## 四、归档口径（分层）

| 层 | 内容 | 去向 | 理由 |
|---|---|---|---|
| 身份/判据/规则/人物卡 | README、人物卡、群体卡、反应引擎与分类器源码、坑册精选 | 远程仓长期存档 | 五年不坏、可复核 |
| 产能层 | expanded 素材、金句 json、快照、探针、B 类成稿 | 本地＋tar 备份 | 可再生产、体量巨大，不适合逐文件上 GitHub |
| 运行记录 | 演化日志 11.2MB | 本地＋tar；远程只放精选段/状态账 | 体量超单文件内联稳妥范围 |

## 五、续传待办（下轮起分批，走 MCP create_or_update_file）

**A#393 更新（2026-12-16 18:08 实测）**：远程 `character_cards/` 001–020 共 20 张已全部上仓，size 与本地基线逐张核回一致；`engine/event_classifier.py` 已上仓（commit `3c427692`，21,246B）。本轮本地家底：素材 10,934｜金句 31,400 条 / 12,944,891B｜真人物卡 20｜待办 173｜B 类 29。

1. ~~`character_cards/`：20 张真人物卡逐张上仓~~ ✅ 已完成（A#389–A#393，001–020 全量核回）。
2. `engine/`：event_classifier.py ✅ 已上（21,246B）；**reaction_engine.py（82,486B）待上**，上仓前先敏感扫描。
3. `docs/`：本清单 manifest（本文件）；群体参数卡说明、总索引/关系图谱/网络扩展 3 份 md 是否上仓未定。
4. 坑册 1.5MB / 日志 11.2MB / 金句 12.9MB：单文件内联超限，需另寻打包或分卷上传路径，本轮未动。

## 六、边界与未判

- 本机 `git push` 无凭证（401）、GITHUB_TOKEN 为空、gh hosts.yml 不存在；远程只能走 MCP 逐文件内联，全量上万素材无法走此通道。
- 远程仓是否已有他人/历史内容需先核对：本轮实读根目录仅 README＋docs，未见他人物件，更新 README 已带旧 sha，未覆盖未知文件。
- 归档范围（全量素材是否最终上仓）待施子拍板；本清单先按「规则层上仓、产能层本地备份」口径执行。
