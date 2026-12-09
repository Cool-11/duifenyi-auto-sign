# 更新日志

本项目的所有重要变更都记录在此文件中，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循语义化版本（`主版本.次版本.修订号`）。

**变更类型**：`新增` / `修复` / `变更` / `优化` / `移除` / `文档` / `测试` / `构建`

---

## [1.6.4] - 2026-12-09

修掉「下载解压后一启动就弹 `Failed to resolve Python.Runtime.Loader.Initialize`」。

### 修复

- **修复** 从浏览器下载的 zip 解压后，文件带 Mark-of-the-Web（`Zone.Identifier`），
  .NET 以「远程来源」为由拒绝加载 pythonnet 的 `Python.Runtime.dll`，表现为启动即弹
  `Failed to resolve Python.Runtime.Loader.Initialize`，且崩在写日志之前 → 启动时
  **先清掉本目录所有文件的下载标记再导入 webview**（`main.clear_motw`），无需用户操作
- **修复** 启动期的界面运行库加载失败此前完全无记录（`import webview` 在模块顶层，
  异常发生在安装日志钩子之前）→ 改为延迟导入，失败时写 `logs\run.log` 并弹出带
  处理步骤的中文提示
- **构建** 发布包附带 `对分易自动签到.exe.config`（`loadFromRemoteSources`），
  作为清标记之外的第二道保险；`build_release.py` 负责放置并校验它

### 新增

- **新增** `--selftest` 命令行开关：不启界面地检查「清标记 + pythonnet 加载」，退出码
  0/1 即结论。打包后可用来快速确认运行环境是否正常

### 文档

- 使用说明新增「弹出 Failed to resolve Python.Runtime 怎么办」，含手动解除锁定的三步

### 验证

- 用「给全部 96 个文件打上 Zone.Identifier」的方式复现了用户报的崩溃
- 修复后同一条件下 `--selftest` 退出码 0，日志：
  `清理网络下载标记：96 个文件` → `webview / pythonnet 加载成功`
- 去掉 app.config 只靠清理也能通过（95 个文件），说明是双保险而非单点
- `python -m unittest discover -s tests` → **90 passed**

---

## [1.6.3] - 2026-12-09

让「换了新版还是签不上」能自证、能自解。

### 修复

- **修复** 覆盖安装（把新包解压进旧目录）时，旧 `duifenyi.ini` 里的旧值会**覆盖**代码里的
  新默认值：`headcount_ratio=0.2`、`headcount_deadline_s=45`、`error_backoff_max_s=60`
  原样生效，等于 1.6.2 的修复从未到达用户 → 新增配置版本号 `cfg_ver`，启动时按版本
  把这三项重置为新默认值并写回，日志打印「检测到旧版配置，已把人数门禁的默认值升级为新版」

### 新增

- **新增** 界面「自检」按钮：一键把登录账号、当前课程、当前签到（类型/签到码/二维码令牌/
  roomID/剩余秒）、人数、教室坐标写进日志，便于非技术用户定位问题
- **新增** 检测到新签到活动时先记一行「检测到签到活动 xxx（类型 1，剩余 118 秒）」，
  把「没检测到」和「检测到但提交失败」两类故障区分开

### 文档

- **文档** 使用说明重写：按「下载 → 启动 → 登录 → 监听 → 签不上排查 → 设置」组织，
  新增按日志分流的排查流程（A 没反应 / B 账号不是自己的 / C 一直等待 / D 没检测到 /
  E 提交失败），并说明覆盖安装导致账号串号的处理办法

### 测试

- **测试** 新增配置迁移 3 例（旧值被替换、迁移后用户改值保留、自检未登录拦截）
  → `python -m unittest discover -s tests` **90 passed**

---

## [1.6.2] - 2026-11-06

修掉「别人下载发布包后怎么都签不上」的两个成因，并让发布包不再夹带本地登录状态。

### 修复

- **修复** 发布包误含 `duifenyi.ini`（内含 access/refresh token、账号与 DPAPI 加密的
  密码）：别人解压后程序会**直接以作者身份登录**，课程列表是作者的课，于是「一直签不上」
  → 新增 `build_release.py`：构建时剔除 `duifenyi.ini`、`logs/` 并校验，产物不含任何配置
- **修复** 人数门禁的兜底时限依赖服务端下发的创建时间，时间格式一旦解析不了就**无限等待**
  （表现：日志写「未达门槛，继续等待」，直到签到结束都没提交）→ 门禁计时改为以
  「本程序第一次看到该活动」为起点，与时间格式彻底解耦；解析失败时补一条提示日志
- **修复** 单次接口异常会让监控线程进入最长 60 秒退避，正好睡过签到窗口
  → 接口类错误降级为「记一条日志、下一轮重试」；退避上限 60 → 15 秒，起点改为一轮轮询
- **修复** 延迟门禁（`sign_delay_s`）按创建时间计时，签到晚于活动创建时形同失效
  → 改为按检测到的时间计时
- **修复** 时间解析补 `/Date(毫秒)/`（ASP.NET 老格式），避免平台换序列化后全线判空

### 变更

- **变更** `headcount_ratio` 默认 `0.2` → `0`：默认检测到就签，不再等别人先签
- **变更** `headcount_deadline_s` 默认 `45` → `20` 秒
- **变更** `error_backoff_max_s` 默认 `60` → `15` 秒
- **变更** 版本号 `1.6.1` → `1.6.2`

### 文档

- **文档** README 重写为简短、克制的说明：去掉夸张表述，明确「仅作用于本人账号」，
  补充「发布包不含任何账号」与隐私说明
- **文档** 使用说明同步新的默认值与首次运行提示

### 测试

- **测试** 新增 `tests/test_models.py`（时间解析 7 例）与门禁/异常降级 4 例
  → `python -m unittest discover -s tests` **87 passed**

### 构建

- **构建** 新增 `build_release.py`：`python build_release.py --build` 一键构建干净发布包
  并做「不含 ini / logs」校验

---

## [1.6.1] - 2026-11-04

让「代理是否生效」可被一眼确认。

### 新增

- **新增** 启动日志增加网络模式一行：`网络模式：直连，已忽略系统代理设置` 或
  `网络模式：经代理 http://…（证书校验已关闭）`。会话固定 `trust_env = False`，
  系统代理（Clash「系统代理」、Windows 代理设置）对本程序无效；需要走代理必须在
  设置里显式填写，否则会出现「浏览器能开、程序连不上」
- **新增** 设置里「代理地址」的说明补充：留空即直连并忽略系统代理，填写会自动关闭证书校验

### 变更

- **变更** 版本号 `1.6.0` → `1.6.1`

### 测试

- `python -m unittest discover -s tests` → **76 passed**

---

## [1.6.0] - 2026-11-04

后端整体切换到官方 App 的 JSON 接口，四类签到恢复可用。

### 修复

- **修复** 四类签到全部失效的根因：学生端网页接口（`/_CheckIn/CheckIn.ashx` 等）
  对普通账号返回 `{"msg":"0","msgbox":"禁止访问！"}`，改版后已不可用——改为调用
  `https://dfapp.duifene.com` 的 App REST 接口（实测在线：401 / `用户名或密码错误！`）
- **修复** 人数门禁在人数接口异常或人数为 0 时**永久静默等待**，导致四类签到一起
  「毫无反应」——改为 fail-open：异常/0 人直接放行，并新增 `headcount_deadline_s`
  兜底时限，超时不再等占比
- **修复** 定位签到坐标靠三边测量反推（5 km 探测环解 1000 km 外目标，1 m 测距误差
  放大到约 200 m 定位误差）——改为直接读 `room/GetCheckInRoomById` 的教室经纬度
- **修复** 二维码签到依赖教师端取图 + Pillow/pyzbar 本地解码——令牌改由
  `GetModelByInProgress` 的 `qrCode` 字段直接下发
- **修复** 签到码/汉字必须手动填写——服务端会下发 `checkIn.checkInCode`

### 变更

- **变更** 登录方式：取消微信链接登录，改为对分易账号密码登录（App 接口）
- **变更** 登录保持：Access Token 30 分钟、Refresh Token 7 天，后台每分钟检查并自动续期
- **变更** 记住密码：Windows 上用 DPAPI 按当前用户加密，换机无法解密
- **变更** 界面登录面板由「微信链接 / 账号密码」双页签改为单一账号密码表单，新增「退出登录」

### 移除

- **移除** `location.py` / `trilateration.py` / `push.py` / `signalr.py` /
  `login_watch.py` / `qrdecode.py`（网页时代的三边测量、WS 跟随、二维码图片解码）
- **移除** 依赖 `beautifulsoup4` / `websocket-client` / `Pillow` / `pyzbar`

### 测试

- **测试** 重写离线测试：App 接口请求构造/解析/401 续期、门禁 fail-open、四类分发、
  全链路轮询与去重 → `python -m unittest discover -s tests` **76 passed**

### 构建

- **构建** `build.spec` 去除 pyzbar 动态库收集，显式排除 `PIL`/`pyzbar`/`bs4`，
  产物与 v1.6 源码一致

---

## [1.5.4] - 2026-11-04

打包产物排查能力补齐：让 windowed exe 的失败可被取证，并重新产出与源码一致的包。

### 新增

- **新增** `duifene/runlog.py`：运行日志落盘到 exe 同目录的 `logs/run.log`
  （单文件上限 2 MB，超限轮转为 `run.log.1`，写盘失败静默禁用）
- **新增** 主线程 / 后台线程未捕获异常钩子：启动期崩溃写 `CRASH` 记录与 traceback，
  不再出现「双击没反应且无任何信息」的情况
- **新增** `bootstrap()` 返回 `log_path`，启动日志首行打印版本与日志文件位置
- **新增** `tests/test_runlog.py`（5 例）：目录自动创建、多行拆分、轮转、写盘失败静默

### 修复

- **修复** `dist\对分易自动签到\` 是 1.4.2 的陈旧产物（早于 v1.5.0 手动签到、v1.5.1 限流
  修复、v1.5.2 脏响应容错），用户运行的仍是旧逻辑——现重新打包为 1.5.4

### 变更

- **变更** 版本号 `1.5.3` → `1.5.4`

### 验证

- `python -m unittest discover -s tests -v` → **67 passed**

---

## [1.5.3] - 2026-11-04

任务 2（二维码解码模块与依赖声明）收尾：把「能解出令牌」变成可离线复现的用例。

### 优化

- **优化** `duifene/qrdecode.py`：`io` 提到模块级、`available()` 加 `lru_cache`
  （依赖不会在运行期变化，避免每轮重复 import）
- **优化** 解码支持一张图内多个码：取第一个能解出文本的结果

### 测试

- **测试** 新增 `tests/test_qrdecode.py`（7 例）：
  - 依赖声明断言：`requirements.txt` 必须含 Pillow/pyzbar，`build.spec` 必须
    `collect_dynamic_libs("pyzbar")`——防止「源码能解、打包不能解」复发
  - 脏输入降级：非法 base64 / 损坏 PNG 返回 `None`，不抛异常
  - **内嵌一张真实二维码图**（内容为带 `state=FIXTURE123` 的签到 URL），
    离线跑通「PNG → 解码 → 提取令牌」全链路

### 变更

- **变更** 版本号 `1.5.2` → `1.5.3`

### 验证

- `python -m unittest discover -s tests -v` → **62 passed**

---

## [1.5.2] - 2026-11-04

任务 1（`api.py` 四类接口修复）的收尾加固：响应异常不再抛异常。

### 修复

- **修复** `sign_by_location()`：响应非 JSON 时抛 `ValueError` → 改为返回 `None`，
  与 `sign_by_code()` 行为一致
- **修复** `fetch_activities()`：`msg` 兼容字符串 `"1"` 与数字 `1`；返回非对象/非 JSON
  时返回 `None` 而不是抛异常
- **修复** `fetch_courses()` / `login_by_password()`：JSON 解析失败时分别返回空列表 /
  空串，避免脏响应把登录流程打断

### 变更

- **变更** 版本号 `1.5.1` → `1.5.2`

### 验证

- `python -m unittest discover -s tests -v` → **55 passed**（新增 4 条脏响应用例）

---

## [1.5.1] - 2026-11-04

定位签到的限流死结：一次「过于频繁」= 整场活动静默。

### 修复

- **修复** 限流静默默认 `300` 秒 → **`10` 秒**：服务端「过于频繁」的冷却窗口只有几秒，
  300 秒静默会让 30–60 秒的签到活动整场错过（实机日志 01:24:57 起连续「限流中」）
- **修复** 反推探测半径 `800km` → **`5km`**：距离值过于异常，容易被判风控
- **修复** 反推被限流打断后从头重采：现在保留已采样本，冷却结束**从断点续采**
- **修复** 探测点 `6` → `4`、间隔 `4s` → `3s`，一次反推约 10 秒内完成
- **修复** 推送等待上限默认 `15` → `10` 秒，给反推留出时间窗

### 变更

- **变更** 版本号 `1.5.0` → `1.5.1`

### 验证

- `python -m unittest discover -s tests -v` → **51 passed**（新增「限流后断点续采」用例）

---

## [1.5.0] - 2026-11-04

补齐签到码与汉字的可用来源：平台不再下发给学生，改为「人工提供 + 程序提交」。

### 新增

- **新增** 界面「手动签到」输入框（状态栏，4 位签到码或 4 个汉字，回车可提交）
- **新增** `Bridge.submit_manual_code()`：登记后 5 分钟内有效，命中签到码/汉字活动即取用
- **新增** `ActivityProcessor` 支持注入手动码来源，取码顺序变为「列表字段 → 手动登记 →
  考勤入口页」，只消费一次，不会串到下一个活动
- **新增** 手动码被使用时在日志标明「活动 X 提交签到码 8888」，可追溯

### 变更

- **变更** 版本号 `1.4.2` → `1.5.0`
- **变更** README 新增 5.1「手动提交签到码 / 汉字」，并把两类失败排查指向该入口

### 说明

- 自动抓取这两类已确认不可行：实测活动**进行中**时，列表 17 个字段无 `CheckInCode`，
  教师页 `HFCheckCodeKey` 对学生为空，入口页也取不到——没有数据源，代码无法凭空生成
- 若后续愿意用账号密码走 App 接口（`/CK/GetModelByInProgress` 含 `checkInCode`），
  可再把这层手动逻辑替换为自动

### 验证

- `python -m unittest discover -s tests -v` → **50 passed**（新增手动码使用与一次性消费用例）

---

## [1.4.2] - 2026-11-04

针对 v1.4.1 实机日志暴露的问题修复（日志见 00:39–00:43 那一轮）。

### 修复

- **修复** 二维码令牌未做 URL 编码：令牌是 base64 形态，含 `+` / `/` / `=` 时会被服务端
  截断，直接判「参数错误」——这是「取到图也签不上」的主因
- **修复** 二维码失败只报「参数错误,请重新尝试」：现在区分「取图失败（含服务端原文）」
  「响应无图」「图片解码失败」「内容无令牌」四种，分别对应不同处置
- **修复** 每轮都重复提交「活动 ID 直签」：该形态服务端已不认，改为仅首轮尝试，
  省下的请求额度用于真正的令牌重投
- **修复** 定位反推连发 6 次签到请求触发「过于频繁」，导致整场 300 秒静默：
  新增 `probe_interval_s`（默认 4 秒）节流，且静默期内不再探测
- **修复** 定位反推被限流打断时判为 `SKIPPED`（永不重试）：改为 `DEFERRED`，
  静默结束后继续
- **修复** 定位失败日志缺活动 ID，多条活动并发时无法归属
- **修复** 签到码/汉字最终放弃时的文案：补一句原因（服务端未下发 / 学生端无法取得）

### 变更

- **变更** 版本号 `1.4.1` → `1.4.2`

### 验证

- `python -m unittest discover -s tests -v` → **48 passed**（新增令牌编码、二维码错误原因、
  反推节流三组用例）

---

## [1.4.1] - 2026-11-04

仅版本标识与重新打包，功能同 1.4.0（含其全部修复）。

### 变更

- **变更** 版本号 `1.4` → `1.4.1`：旧包与新包版本号相同导致「无法判断运行的是哪份构建」，
  现已可从窗口标题直接区分
- **变更** 重新打包 onedir 产物（`dist\对分易自动签到\`），并保留 exe 同目录的
  `duifenyi.ini`（登录态不丢）

---

## [1.4.0] - 2026-11-03

工程化补齐：把上一轮手工排查固化为脚本与测试，并给取码/取答案补上收口。

### 任务列表

- [x] **T1｜测试**：新增 `tests/` 离线单元测试，覆盖定位表单构造、二维码 base64/state 解析、
  签到回执判定、签到码/汉字取码兜底、日志静音与 `force` 语义
  —— **已完成**：`tests/test_api.py`（14 例）、`tests/test_processor.py`（12 例）、
  `tests/test_settings.py`（7 例，前端表单/持久化字段/区间三方一致性），
  `python -m unittest discover -s tests` 33 例全绿
- [x] **T2｜新增**：新增 `diagnose_sign.py`，把四类签到的链路排查固化为可复用脚本
  （原始响应打印、字段存在性核对、旧表单对照）
  —— **已完成**：八步诊断；`--reuse` 复用 Cookie、`--compare-location` 做新旧表单对照
- [x] **T3｜优化**：签到码与汉字答案的等待加轮次上限（`answer_wait_rounds`），
  避免整场活动无限重试刷屏
  —— **已完成**：新增 `ActivityProcessor._wait_answer()`，超限后判失败并给出确定结论
- [x] **T4｜优化**：二维码依赖可见化——启动与失败日志区分「缺 Pillow/pyzbar」与「未取到令牌」
  —— **已完成**：`bridge.bootstrap()` 启动即提示；`_sign_qr` 的失败文案按依赖状态分流
- [x] **T5｜变更**：设置面板暴露 `qr_retry_interval_s`、`qr_max_rounds`、`answer_wait_rounds`
  —— **已完成**：`PERSISTABLE_FIELDS` / `SETTING_LIMITS` / 前端「二维码与取码」分组 /
  README 参数表同步
- [x] **T6｜测试**：四类签到全链路仿真（活动 → 门禁 → 分发 → 提交 → 回执 → 去重）
  —— **已完成**：`tests/test_pipeline.py`（8 例）；四类各跑通一遍 `process()`，
  并覆盖“已出勤跳过”“签到成功后不重复”“定位无坐标跳过”“未知类型跳过”
- [ ] **外部依赖（非代码任务）**：真机验收——需有效登录凭证与进行中的活动，
  本机 Cookie 已过期且无活动，故未执行；用 `diagnose_sign.py` 一条命令即可补测

### 新增

- **新增** `tests/test_api.py`：定位表单六件套、二维码 base64 与 `state` 解析（含
  `G.aspx` 302 分支）、签到码三级取码、汉字答案回退、登录探测容错
- **新增** `tests/test_processor.py`：回执判定矩阵、日志静音与 `force`、签到码/汉字轮次收口、
  二维码「直签 → 令牌重投 → 轮次用尽」
- **新增** `tests/test_settings.py`：`web/app.js` 表单 key、`PERSISTABLE_FIELDS`、
  `SETTING_LIMITS` 三方一致性 + 新参数的校验与落盘
- **新增** `tests/test_pipeline.py`：以假传输层跑完四类签到的完整调度链路，
  断言提交参数（`checkincode` / `state` 令牌 / 经纬度）与去重行为
- **新增** `diagnose_sign.py`：登录态 → 课程 → 活动字段 ✓/✗ 核对 → 人数 → 签到码探针 →
  二维码直签与令牌 → 汉字/取码来源 → 定位远场测距，共八节
- **新增** `ActivityProcessor._wait_answer()`：取不到码/答案时的统一收口逻辑

### 修复

- **修复** `_extract_base64_image()`：服务端返回 `{"data":"iVBOR..."}` 且把 base64 中的
  `/` 转义成 `\/`，旧正则会被切断导致「有图却解不出令牌」；改为先按 JSON 取 `data`，
  回退时先还原转义再匹配（实测 23:55 的二维码活动已能拿到图，此前解析结果为 None）

### 优化

- **优化** `duifene/processor.py`：签到码与汉字的等待改为「先重试、满轮次再放弃」，
  日志只在首轮与收口时各打一条
- **优化** `duifene/bridge.py`：启动时检测二维码解码依赖，缺失则直接记一条 error 级日志
- **优化** 二维码失败文案：缺依赖时提示 `pip install -r requirements.txt`，
  而不是笼统的「无响应」

### 变更

- **变更** `duifene/settings.py`：`qr_retry_interval_s`、`qr_max_rounds` 进入可持久化字段，
  新增 `answer_wait_rounds`（默认 12）
- **变更** 监听时间窗默认值 `6–23` → **`0–24`（全天轮询）**；夜间实测时不再被静默拦住，
  需要限制时段可在设置里改回
- **变更** `web/app.js`：设置面板新增「二维码与取码」分组（3 项）
- **变更** 版本号 `1.3` → `1.4`
- **变更** README：参数表补 3 行、排查章节按新收口逻辑改写、调试脚本拆为三小节

### 构建

- **构建** `build.spec`：改用 `collect_dynamic_libs("pyzbar")` 收集 `libzbar-64.dll` 与
  `libiconv.dll`，修复「源码能解码、打包后二维码不可用」的隐性缺陷
  （仅加 hiddenimports 只能保证模块进 PYZ，动态库仍需显式收集）
- **构建** 重新产出 onedir 包 `dist\对分易自动签到\`（约 73.2 MB / 290 个文件）

### 验证

- `python -m unittest discover -s tests -v` → **41 passed**
- 打包产物冒烟：`对分易自动签到.exe` 启动后持续存活、stderr 为空
- 冻结环境自检：单独构建的校验程序输出 `available=True`，证明打包后 Pillow/pyzbar
  及其 DLL 可正常加载
- `python -m compileall duifene main.py diagnose_sign.py diagnose_location.py tests` → 通过
- `python diagnose_sign.py --help` 正常输出用法；`--reuse` 在 Cookie 失效时给出明确引导
- 启动冒烟：`python main.py` 进程持续存活、stderr 为空（GUI 正常拉起，未登录故未签到）
- 编辑器静态检查（basedpyright）对本次改动零报错（仅 `config.py` 存在既有告警）

---

## [1.3.0] - 2026-11-03

适配对分易 2026-10 下旬平台改版，修复四类签到的断链环节。

### 新增

- **新增** `duifene/qrdecode.py`：二维码解码模块（Pillow + pyzbar），把教师端实时二维码
  还原为 `state` 令牌；依赖缺失时抛 `QrDecodeUnavailable`，不静默失败
- **新增** `DuifeneApi.fetch_qr_state()`：`action=getcodeimage&cid=` 取图 → base64 提取 →
  解码 → 解析 `state`；兼容 `G.aspx?OnlyId=` 短链形态（跟随一次 302 取 `Location`）
- **新增** `DuifeneApi.prime_checkin_entry()`：按官方客户端路径预访 `Module.aspx?data=` 与
  考勤入口页，建立会话上下文（每教学班一次）
- **新增** `DuifeneApi.fetch_code_from_entry()`：入口页隐藏域／内联脚本兜底取 4 位签到码
- **新增** `DuifeneApi._location_payload()`：定位签到与距离探测共用的表单构造器
- **新增** `Settings.qr_retry_interval_s` / `qr_max_rounds`：二维码重试节拍与轮次上限
- **新增** 设置项 `sign_delay_s`（检测后延迟秒数）、`min_headcount`（最低已签人数）
- **新增** `config.resolve_ini_path()`：`duifenyi.ini` 锚定到程序目录，避免受工作目录影响
- **新增** `diagnose_location.py`：定位链路诊断脚本（远场测距 + 原始响应打印）
- **新增** `LICENSE`（MIT）、`.gitignore` 排除 `diagnose_cookies.json` 等本地凭证

### 修复

- **修复** 定位签到缺 `cid` / `tcid`：补齐 `action/cid/tcid/sid/经纬度` 六件套与
  `X-Requested-With`，修复「拿到正确坐标仍签不上」
- **修复** 二维码签到：服务端不再接受活动 ID 直签，改为直签失败后解码实时滚动令牌重投；
  删除把「参数错误」误报成「非微信链接登录」的错误映射
- **修复** 签到码/汉字取不到 `CheckInCode` 时静默跳过：改为入口页兜底，仍取不到则明确报错
- **修复** 汉字签到取不到答案时无限静默 `DEFERRED`：改为提示一次并持续重试
- **修复** `check_login()` 用 GET 携带表单体（可能被网关丢弃）：改为 POST，并容错空响应
- **修复** 人数接口异常时无日志地无限等待：补一条「人数获取失败，暂不签到」
- **修复** 「先失败、后重试成功」的成功回执被日志静音吞掉：结果日志支持 `force`
- **修复** 签到回执识别过窄：`已签到` / `已经签到` / `请勿重复签到` 也判定为成功
- **修复** 二维码提交未纳入限流状态机：补 `raise_if_blocking` 与限流文案判定

### 变更

- **变更** `DuifeneApi.sign_by_location()` 签名改为 `(course, longitude, latitude)`
- **变更** `DuifeneApi._sign_post()` 统一附带 `X-Requested-With: XMLHttpRequest`
- **变更** 版本号 `1.2` → `1.3`
- **变更** 仓库迁移至 `Cool-11/duifenyi-remote-sign`，原仓库保留为 `upstream`

### 构建

- **构建** `requirements.txt` 增加 `Pillow>=10.0.0`、`pyzbar>=0.1.9`
- **构建** `build.spec` 为 `pyzbar` / `PIL` 补充 hiddenimports

### 文档

- **文档** 重写 `README.md`：修复对照表、两种登录方式、四类签到工作原理、参数表、
  常见问题排查、调试脚本、安全隐私与免责声明

---

## [1.2.0] - 2026-10-21

### 新增

- **新增** WebView2 运行时检测（注册表四个安装通道 + 版本校验），缺失时弹窗引导安装
- **新增** 启动期原生加载遮罩（`before_show` 叠加 Label，`loaded` 后移除，15 秒看门狗兜底）

### 变更

- **变更** 窗口改为无边框模式，仅顶栏 `.pywebview-drag-region` 可拖动
- **变更** 版本号 `1.1` → `1.2`

---

## [1.1.0] - 2026-10-12

### 新增

- **新增** 汉字签到支持（`type=4`）：读取 `HFCheckCodeKey` 取正确顺序后按序提交
- **新增** `DuifeneApi.fetch_hanzi_answer()`：从教师端考勤页解析答案

### 文档

- **文档** README 补充汉字签到说明与四类签到策略表

---

## [1.0.0] - 2026-09-16

首个可用版本：网页接口链路 + pywebview 桌面界面。

### 新增

- **新增** 两种登录方式：微信 OAuth 链接免密登录、账号密码登录，Cookie 持久化到 `duifenyi.ini`
- **新增** 课程列表拉取与教学班选择（`/_UserCenter/CourseInfo.ashx`）
- **新增** 当日签到活动轮询（`/_CheckIn/MBCount.ashx`）与签到类型分发
- **新增** 签到码签到（`/_CheckIn/CheckIn.ashx`）
- **新增** 二维码签到（`/_CheckIn/MB/QrCodeCheckOK.aspx`）
- **新增** 定位签到三路坐标来源：messageHub WebSocket 推送跟随 → 班级坐标缓存 → 三边测量反推
- **新增** 距离预言机（`CheckInRoomHandler.ashx` 的「距离：x 米」回执）+ 多方位探测解算教室坐标
- **新增** 签到门禁：监听时间窗、小班快速通道、大班已签占比、旧活动上限、限流静默
- **新增** 登录态常驻哨兵（`LoginSentinel`）与登录失败回滚，失败不写盘
- **新增** pywebview 单页界面：登录面板、课程选择、运行状态、彩色日志（`web/`）
- **新增** PyInstaller onedir 打包配置（`build.spec`）与 WebView2 安装包
