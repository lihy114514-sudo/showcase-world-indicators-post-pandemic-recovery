# 疫情后经济复苏路径分析

[English](README.md)  ·  [作品集中的本项目](https://hangyi-data-portfolio.foggycinch32.chatgpt.site/#p0)

## 六项指标如何呈现经济体之间的差异？

将世界银行 WDI 的六项指标整理为 **217 个经济体、2,170 条年度记录**，以 2019 年为基线，用等权指数比较变化，并在同一套分组下追踪 2019、2021 和 2024 年的迁移。

在 3 至 6 组的候选方案中，6 组的轮廓系数最高（**0.221**），但组间仍有重叠。看板支持从综合指数下钻到单项指标，分组不代表复苏排名。

![不同分组数的轮廓系数](assets/results.png)

[数据接入](src/download.py) · [指数与聚类](src/analysis.py) · [Streamlit](app.py) · [测试](tests/)

本次运行的图表来源（运行后在本地生成）：`data/processed/cluster_selection_scores.csv` · WDI • 2026-08-25 UTC

独立复刻，仅沿用课程研究主题。项目使用公开数据，不包含课程题目、已提交作业、团队原始材料或个人资料。 分析不构成投资建议或因果推断。

## 项目问题

- 各国的多维经济画像在疫情前后发生了怎样的变化？
- 哪些经济体相对 2019 年表现出更大的方向调整后复苏改善？
- 国家在多指标聚类之间如何迁移？

## 指标体系

| 维度 | WDI 指标 |
| --- | --- |
| 增长 | GDP 增长率（年度 %）- `NY.GDP.MKTP.KD.ZG` |
| 价格稳定 | 居民消费价格通胀率（年度 %）- `FP.CPI.TOTL.ZG` |
| 劳动力市场 | 总失业率（劳动力 %）- `SL.UEM.TOTL.ZS` |
| 外部开放度 | 贸易额占 GDP 比重 - `NE.TRD.GNFS.ZS` |
| 工业基础 | 制造业增加值占 GDP 比重 - `NV.IND.MANF.ZS` |
| 社会结果 | 出生时预期寿命 - `SP.DYN.LE00.IN` |

复苏指数对六项指标作方向统一、全局标准化和等权平均：增长、贸易、制造业占比、预期寿命的方向为正；通胀和失业率的方向为负。该指数是透明、便于沟通的比较工具，不是经济因果模型。

## 本地运行

建议使用 Python 3.11 或 3.12，在本仓库根目录下使用独立虚拟环境。首次获取数据需要联网。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python run_pipeline.py
python -m streamlit run app.py
```

管道会从世界银行官方 API 重新获取所需指标，排除区域/收入组等聚合条目；对国家内部的时间序列缺口做线性插值，再以同年份中位数补齐剩余缺口。若某年某项指标全部缺失，则以该指标全期中位数作为记录在案的最终兜底。生成的数据文件默认被 Git 忽略，可随时重新构建。

## 演示页面

- **Overview：** 全球复苏指数变化地图，以及相对 2019 年改善最大的经济体。
- **Country Explorer：** 国家筛选、复苏轨迹、方向统一标准化指标画像与所在聚类。
- **Cluster Transitions：** 2019 -> 2021 -> 2024 聚类迁移 Sankey 图和 PCA 国家画像散点图。
- **Methodology：** 数据来源、缺失值规则、指数定义和复现元数据。

## 页面截图

![Overview 页面](assets/overview.png)

![Country Explorer 页面](assets/country-explorer.png)

截图来自本地管道运行结果，仅使用从 WDI API 独立下载的数据。

## 测试与复现

```powershell
python -m pytest
python -m compileall src app.py
```

测试覆盖数据字段、国家-年份重复记录、缺失值处理、随机种子下的聚类复现性，以及国家聚类迁移表。每次运行管道都会生成 `pipeline_metadata.json`，记录 API 访问时间和最终选择的聚类数。

## 数据署名与许可

数据来源：World Bank，*World Development Indicators (WDI)*，通过 [World Bank API](https://data.worldbank.org/) 获取。WDI 当前采用 [CC BY 4.0](https://datacatalog.worldbank.org/public-licenses) 许可。本项目会记录访问时间并独立完成处理；不代表世界银行认可本项目或其结论。

部分 WDI 指标可能来自第三方机构，并带有额外署名要求。若修改指标或再分发衍生数据，应先检查当前 WDI metadata。

## Streamlit Community Cloud 部署说明

1. 发布前检查 `git status`，确认没有原始数据、个人信息或课程文件。
2. 创建 GitHub 仓库并按预期读者选择私有或公开可见性；推送源代码时不推送 `data/raw/` 和 `data/processed/`。
3. 在 Streamlit Community Cloud 选择仓库，主入口设为 `app.py`。
4. 部署环境需要通过构建步骤或定期工作流运行一次 `python run_pipeline.py`。不要因为 API 获取失败而上传课程数据替代。
