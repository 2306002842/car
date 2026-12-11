# 智慧停车管理系统

面向校园 / 园区停车场的 Web 管理系统。入口摄像头抓拍车头照片，系统自动识别车牌并判定进场 / 出场；出场按计费规则自动计算停车费，生成可追溯的停车记录。管理员在后台维护车辆档案、月卡、车位与计费规则，通过数据看板掌握车位占用与收入情况。

> 离线可运行：Bootstrap / ECharts / Bootstrap Icons 全部本地化，断网环境正常显示；车牌识别基于 hyperlpr3 ONNX 模型 CPU 推理。

---

## 目录

- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [目录结构](#目录结构)
- [快速开始](#快速开始)
- [默认账号](#默认账号)
- [页面与路由](#页面与路由)
- [计费规则](#计费规则)
- [车牌识别说明](#车牌识别说明)
- [接口约定](#接口约定)
- [数据表设计](#数据表设计)
- [关键配置项](#关键配置项)
- [切换到 MySQL](#切换到-mysql)
- [常见问题](#常见问题)
- [扩展功能（选做）](#扩展功能选做)

---

## 功能特性

| 模块 | 功能 |
| --- | --- |
| 用户认证 | 用户名 + 密码 + 图片验证码登录；Session 管理；登录拦截中间件（未登录 302 跳登录页 / Ajax 返回 JSON）；注销 |
| 页面框架 | 母版模板继承；顶部导航含系统名称、模块入口、下拉菜单 |
| 车辆档案 | 列表（车牌/车主/手机号/车型/月卡/照片）；新增编辑共用弹窗 + Ajax；删除二次确认；车牌格式校验（ModelForm + 前端实时查重）；关键字搜索 + 分页 |
| 月卡管理 | 关联车辆、生效/到期日期、金额、状态；日期选择控件；到期早于生效报字段级错误；Excel 批量导入（车牌不存在 / 已有有效月卡自动跳过并统计）；有效期内出场免费 |
| 车辆入场 | 浏览器摄像头抓拍；Ajax 上传识别；返回车牌、置信度、耗时、抓拍图；同车牌 60 秒幂等；重复入场记异常；车位满拒绝入场；低置信提示人工确认 |
| 车辆出场计费 | 自动配对入场记录；按规则计费；保存时长、金额、计费明细、出口抓拍、置信度；无入场记录记异常；月卡免费；支持人工改价 |
| 停车记录台账 | 车牌 / 状态 / 日期区间筛选；分页保留条件；在场记录实时显示已停时长与预估金额；按筛选条件导出 Excel |
| 数据看板 | 6 项指标卡（今日入场/出场、在场/总车位、占用率、今日收入、待处理异常）；近 7 日收入趋势（折线+柱状）、车型分布（饼图）、24 小时进场分布（柱状）；ECharts 本地引用 |
| 异常台账 | 无入场记录 / 重复入场 / 超时未出场 / 识别低置信 / 车位已满；筛选、标记处理、记录处理人与时间 |
| 操作日志 | 登录、入场、出场、车辆/月卡维护、Excel 导入、导出、改价、异常处理等自动留痕 |

## 技术栈

| 层 | 技术 |
| --- | --- |
| 后端 | Python 3.10+ / Django 4.2 |
| 数据库 | SQLite（默认，开箱即用），可无缝切换 MySQL 8.0 |
| 前端 | Bootstrap 5.3 + Bootstrap Icons + 原生 JS（fetch/Ajax）+ ECharts 5.5（全部本地化） |
| 车牌识别 | hyperlpr3（ONNX 预训练模型，CPU 推理，不做模型训练） |
| 验证码 | django-simple-captcha |
| Excel | openpyxl（导入 / 导出） |

## 目录结构

```
car/
├── manage.py                     # Django 管理入口
├── init_data.py                  # 初始化数据脚本（管理员/收费员/车场/计费规则）
├── db.sqlite3                    # SQLite 数据库（首次 migrate 后生成，不入库）
├── parking_system/               # 项目配置
│   ├── settings.py               # 全局配置（含计费参数、识别阈值等业务配置）
│   └── urls.py
├── parking/                      # 主应用
│   ├── models.py                 # 7 张核心数据表
│   ├── urls.py                   # 应用路由
│   ├── middleware.py             # 登录拦截中间件
│   ├── context_processors.py     # 站点信息注入
│   ├── admin.py                  # Django Admin 注册
│   ├── forms/
│   │   ├── vehicle.py            # 车辆表单（车牌格式校验）
│   │   └── monthly_card.py       # 月卡表单（日期区间校验）
│   ├── views/
│   │   ├── common.py             # 登录 / 注销 / 验证码刷新
│   │   ├── vehicle.py            # 车辆档案 CRUD + 车牌查重
│   │   ├── monthly_card.py       # 月卡 CRUD + Excel 导入
│   │   ├── entry.py              # 入场识别 + 幂等 + 异常
│   │   ├── exit.py               # 出场配对 + 计费 + 结算
│   │   ├── record.py             # 记录筛选 / 实时预估 / Excel 导出
│   │   ├── dashboard.py          # 看板真实聚合查询
│   │   └── anomaly.py            # 异常台账
│   ├── utils/
│   │   ├── billing.py            # ★ 计费纯函数（免费时长/首小时/计费单位/日封顶/跨天）
│   │   ├── plate.py              # ★ 车牌识别封装（hyperlpr3，含旋转兜底）
│   │   ├── response.py           # 统一 JSON 返回 {status, data, error}
│   │   └── log_util.py           # 操作日志写入
│   ├── templates/
│   │   ├── base.html             # 母版（导航 + 下拉菜单 + 本地资源）
│   │   ├── registration/login.html
│   │   └── parking/
│   │       ├── vehicle/list.html
│   │       ├── monthly_card/list.html
│   │       ├── entry/capture.html
│   │       ├── exit/capture.html
│   │       ├── record/list.html
│   │       ├── dashboard/index.html
│   │       └── anomaly/list.html
│   └── static/
│       ├── css/base.css
│       ├── js/base.js            # Ajax / Toast / 确认框 / 表单错误渲染
│       └── vendor/               # Bootstrap / ECharts / Icons（本地化）
├── media/                        # 抓拍图上传目录（运行后生成）
└── test_plates/                  # 测试车牌图片（场景版，可直接用于识别测试）
```

## 快速开始

### 1. 环境要求

- Python 3.10 及以上（开发环境 Python 3.12）
- 无需独立数据库（默认 SQLite）

### 2. 安装依赖

```bash
pip install django==4.2.18 Pillow openpyxl django-simple-captcha hyperlpr3
```

> 国内网络建议加镜像：`-i https://pypi.tuna.tsinghua.edu.cn/simple`
>
> 首次调用识别时，hyperlpr3 会自动下载 ONNX 模型权重到用户目录 `~/.hyperlpr3`（约 12MB），之后离线可用。

### 3. 初始化数据库

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. 初始化默认数据

Windows PowerShell：

```powershell
Get-Content init_data.py | python manage.py shell
```

macOS / Linux：

```bash
python manage.py shell < init_data.py
```

将创建：

- 管理员 `admin / admin123`
- 收费员 `clerk / clerk123`
- 默认车场（200 车位）
- 默认计费规则（免费 15 分钟 / 首小时 5 元 / 2 元每 15 分钟 / 日封顶 30 元）

### 5. 启动

```bash
python manage.py runserver 127.0.0.1:8000
```

浏览器访问 **http://127.0.0.1:8000**，使用上述账号登录。

> 注意：摄像头抓拍（入场 / 出场）必须通过 `127.0.0.1` 或 `localhost` 访问，浏览器仅在安全上下文开放摄像头 API。

### 6. 识别功能测试

仓库自带两张测试车牌图（`test_plates/`）：

- `测试车牌_京A12345.png`
- `测试车牌_粤B67890.png`

把图片全屏显示在屏幕上（或手机），用摄像头对准抓拍即可。也可在入场/出场页直接点「上传图片识别」选择图片测试。

> 说明：请展示"场景图"（车牌置于深色背景中、占画面约 40%）效果最好；纯车牌占满整帧的图片检测模型容易漏检。

## 默认账号

| 账号 | 密码 | 角色 | 权限 |
| --- | --- | --- | --- |
| admin | admin123 | 管理员 | 全部功能 + Django Admin 后台 |
| clerk | clerk123 | 收费员 | 抓拍识别、人工确认、补录、记录查看 |

## 页面与路由

| 路由 | 页面 | 说明 |
| --- | --- | --- |
| `/login/` | 登录 | 验证码登录 |
| `/dashboard/` | 数据看板 | 指标卡 + 三类 ECharts 图表 |
| `/vehicle/` | 车辆档案 | 搜索 / 分页 / 弹窗 CRUD |
| `/monthly-card/` | 月卡管理 | CRUD + Excel 批量导入 |
| `/entry/` | 车辆入场 | 摄像头抓拍 → 识别 → 确认入场 |
| `/exit/` | 车辆出场 | 抓拍 → 识别 → 配对计费 → 结算单 |
| `/record/` | 停车记录 | 多条件筛选 / 实时预估 / Excel 导出 |
| `/anomaly/` | 异常台账 | 筛选 / 标记处理 |
| `/admin/` | Django Admin | 数据表直接管理 |

## 计费规则

规则集中定义于 `settings.py` 并可被数据库 `BillingRule` 表覆盖（看板/结算优先读表）：

| 项目 | 默认值 | 说明 |
| --- | --- | --- |
| 免费时长 | 15 分钟 | 不超过免费时长 → 0 元 |
| 首小时 | 5 元 | 超过免费时长后，首 60 分钟按 5 元 |
| 计费单位 | 15 分钟 / 2 元 | 超出首小时后按 15 分钟向上取整计费 |
| 单日封顶 | 30 元 | 单个自然日最多 30 元 |
| 跨天 | 按自然日拆分 | 每个自然日独立计算并各自封顶，再求和 |
| 月卡 | 免费 | 有效期内（生效日 ≤ 出场日 ≤ 到期日）出场免收 |

示例（时长计费，不含免费减免，超过 15 分钟后按总时长计）：

| 停车时长 | 计算过程 | 应收 |
| --- | --- | --- |
| 10 分钟 | 免费时长内 | ¥0 |
| 16 分钟 | 首小时 | ¥5 |
| 61 分钟 | 首小时 5 + 15 分钟 × 2 | ¥7 |
| 100 分钟 | 首小时 5 + 45 分钟(取整) × 2 | ¥11 |
| 16 小时（同日） | 触发日封顶 | ¥30 |

计费逻辑实现为纯函数 `utils/billing.py::compute(entry_time, exit_time, is_monthly)`，视图层不写死任何规则。

## 车牌识别说明

- 封装位置：`parking/utils/plate.py`，唯一入口 `recognize(image_path)`
- 引擎：hyperlpr3 `LicensePlateCatcher`（ONNX 运行时，CPU 推理）
- 检测级别：640 高精度（适配 720p 摄像头画面）
- 兜底策略：原图识别失败时自动尝试旋转 90° / 270° / 180°（应对手机竖拍）
- 置信度阈值：`settings.PLATE_CONFIDENCE_THRESHOLD = 0.7`，低于阈值前端提示人工核对并记"识别低置信"异常
- 识别失败时可人工修正车牌后继续业务流程，记录标记为人工录入
- 识别失败绝不抛异常，统一返回 `{plate, confidence, elapsed, ok, rotated}`

## 接口约定

所有 Ajax 接口统一返回：

```json
{ "status": true, "data": {}, "error": null, "msg": "ok" }
```

表单校验失败时附带字段级错误（前端在对应输入框下展示）：

```json
{ "status": false, "data": null, "error": "表单校验失败",
  "errors": { "plate": ["车牌号格式不正确"] } }
```

- 业务错误统一 HTTP 200 + `status=false`，前端不会拿到 500
- 未登录 Ajax 请求返回 `{"status": false, "error": "请先登录"}`

## 数据表设计

| 表 | 模型 | 关键字段 |
| --- | --- | --- |
| 车辆 | `Vehicle` | plate（唯一）、owner、phone、vehicle_type、photo、status |
| 月卡 | `MonthlyCard` | vehicle(FK)、start_date、end_date、amount、status |
| 停车记录 | `ParkingRecord` | plate、entry_time、exit_time、duration_minutes、amount、billing_detail、status、entry/exit_photo、entry/exit_confidence、source、operator |
| 计费规则 | `BillingRule` | free_minutes、first_hour_fee、unit_minutes、unit_fee、daily_cap |
| 车场 | `ParkingLot` | name、total_spots、address |
| 异常 | `Anomaly` | record(FK)、plate、anomaly_type、description、handle_status、handler、handle_time |
| 操作日志 | `OperationLog` | operator、action、target、detail、ip、created_at |

记录 / 异常 / 月卡状态均提供中文 `get_xxx_display()`。

## 关键配置项

`parking_system/settings.py` 中集中管理（不允许散落在视图中）：

```python
# 计费
BILLING_FREE_MINUTES = 15
BILLING_FIRST_HOUR_FEE = 5.0
BILLING_UNIT_MINUTES = 15
BILLING_UNIT_FEE = 2.0
BILLING_DAILY_CAP = 30.0

# 识别
PLATE_CONFIDENCE_THRESHOLD = 0.7

# 入场幂等
ENTRY_IDEMPOTENT_SECONDS = 60

# 默认车场
DEFAULT_PARKING_LOT_NAME = '校园停车场'
DEFAULT_PARKING_LOT_CAPACITY = 200
```

## 切换到 MySQL

修改 `settings.py::DATABASES`：

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'parking',
        'USER': 'root',
        'PASSWORD': 'your_password',
        'HOST': '127.0.0.1',
        'PORT': '3306',
        'OPTIONS': {'charset': 'utf8mb4'},
    }
}
```

> 需安装驱动：`pip install mysqlclient`（Windows 可用 `pip install pymysql` 并在 `parking_system/__init__.py` 中添加 `pymysql.install_as_MySQLdb()`）
>
> 然后重新执行 `python manage.py migrate` 与初始化数据脚本。

## 常见问题

**Q1：点「开启摄像头」没有反应 / 报错？**
A：确认地址栏是 `http://127.0.0.1:8000`（不能用局域网 IP），且摄像头未被其他程序占用；也可改用「上传图片识别」。

**Q2：车牌识别不出来？**
A：
1. 车牌需置于画面中部、实际宽度占画面 30%~60%，避免占满整帧；
2. 保持车牌正立（系统虽支持旋转兜底，但正立识别率最高）；
3. 首次识别需加载模型约 1 秒，请稍候；
4. 识别不准时可在输入框手动修正，系统会标记为人工录入。

**Q3：为什么在场记录的金额是"预估"？**
A：在场车辆尚未出场，系统按"入场时间 → 当前时间"实时试算，出场结算时以实际结算为准。

**Q4：怎么修改计费价格？**
A：方式一：Django Admin → 计费规则；方式二：修改 `settings.py`（无数据库记录时生效）。

**Q5：Excel 导入月卡的表头格式？**
A：`车牌号 | 生效日期 | 到期日期 | 金额`，从第 2 行开始读取；车牌不在车辆档案 / 已有有效月卡的记录会被跳过并统计。

**Q6：数据库文件能提交到 Git 吗？**
A：不建议。仓库 `.gitignore` 已排除 `db.sqlite3`、`media/` 等运行时产物，克隆后按「快速开始」重建即可。

## 扩展功能（选做）

当前已实现基础版本，以下为后续可扩展方向：

1. 车位级管理（车位编号、占用状态、可视化车位图）
2. 收费员班次与交接班结算
3. 月卡到期提醒与一键续费
4. 批量作废记录、批量延期月卡
5. 图表联动（点击某日收入下钻该日流水）
6. 前端车牌格式即时校验提示
7. 操作日志独立查询页面

---

## 免责声明

本项目为教学 / 演示用途，车牌识别模型来自开源项目 [HyperLPR3](https://github.com/szad670401/HyperLPR)，请遵守其开源协议；生产环境使用请自行评估识别准确率与数据合规要求。
