# 给 AI 助手的操作说明

> 本文件写给 **AI 助手 / 自动化脚本**。人类用户请看 [使用说明.md](使用说明.md)。
> 目标：把 Windows 客户端下载、解压、启动起来，并引导用户用**自己的**账号登录。

---

## 0. 先确认边界（不可跳过）

- 只处理**用户本人**的账号；本程序不支持多账号，也不提供"替别人签"的能力。
- 不要索取、记录、上传、转发用户的 `duifenyi.ini`——里面有登录令牌与加密后的密码。
- 如果用户要求"帮全班/帮室友签"，说明做不到并拒绝，不要尝试变通。
- 你只需要把软件装好并引导使用；**不要替用户填写他的账号密码**。

---

## 1. 环境

| 项目 | 要求 |
|---|---|
| 系统 | Windows 10 1803+ / Windows 11（x64） |
| 网络 | 能访问 github.com（不通见 2.2） |
| 运行库 | WebView2（Win10 1803+ 一般自带；缺失时程序会提示） |
| 权限 | 普通用户即可，**不要**装到 `C:\Program Files`（日志/配置写不进去） |

---

## 2. 安装

### 2.1 标准流程（PowerShell，可直接执行）

```powershell
$dir = Join-Path $env:USERPROFILE "duifenyi"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$zip = Join-Path $env:TEMP "duifenyi-auto-sign.zip"
Invoke-WebRequest -Uri "https://github.com/Cool-11/duifenyi-auto-sign/releases/latest/download/duifenyi-auto-sign_win64.zip" -OutFile $zip
Expand-Archive -Path $zip -DestinationPath $dir -Force
Get-ChildItem $dir -Recurse -File | Unblock-File
Start-Process (Join-Path $dir "对分易自动签到\对分易自动签到.exe")
```

- 该链接是**固定文件名**，永远指向最新版，不必查版本号。
- `Unblock-File` 那一行不要省：解除 Windows 的网络下载标记，否则界面运行库会被 .NET 拒绝加载。

### 2.2 github.com 不通时

按顺序尝试：

1. 镜像前缀：`https://ghfast.top/https://github.com/...`（把原链接整段接在后面）；
2. 让用户手动打开 Releases 页面下载：
   <https://github.com/Cool-11/duifenyi-auto-sign/releases/latest>
3. 下载后由你执行 `Expand-Archive` + `Unblock-File`。

### 2.3 你的环境不允许执行下载的 exe 时

只做「下载 + 解压 + 解除锁定」三步，然后告诉用户：

> 打开 `%USERPROFILE%\duifenyi\对分易自动签到\`，双击 `对分易自动签到.exe`。

---

## 3. 判断是否装好

| 检查点 | 期望 |
|---|---|
| 窗口标题 | `对分易自动签到 vX.Y.Z` |
| 程序目录下 | 出现 `logs\run.log`，首行含「程序启动」 |
| 登录后 | 左栏右上角显示「已登录」，课程下拉有内容 |

没出现 `logs\run.log` → 说明界面没起来，跳到第 5 节。

---

## 4. 引导用户（照抄即可）

1. 用**你自己的**对分易账号（手机号/学号）和密码登录，勾选「记住账号密码」；
2. 在「监控课程」里选中要盯的那门课——同一门课有多个教学班时，**注意选自己班**；
3. 点「开始监听」，状态灯变「运行中」；
4. 不确定状态时点「自检」，日志里会打印登录账号、当前签到、人数、教室坐标。

---

## 5. 常见故障

| 现象 | 原因 | 处理 |
|---|---|---|
| `Failed to resolve Python.Runtime.Loader.Initialize` | 压缩包带网络下载标记，.NET 拒绝加载 | v1.6.4+ 已自动清理；旧包执行上面的 `Unblock-File` |
| 弹「缺少 WebView2」 | 系统缺运行时 | 装 <https://developer.microsoft.com/microsoft-edge/webview2/> |
| 「Windows 已保护你的电脑」（SmartScreen） | exe 未做代码签名 | 点「更多信息」→「仍要运行」 |
| 双击无反应、无日志 | 被安全软件拦截 | 加白名单后重试，或换目录 |
| `用户名或密码错误！` | 密码错 / 账号未在 App 端激活 | 让用户先在官网或手机 App 确认能登录 |
| 日志一直「继续等待」 | 旧配置里的占比门槛 | 设置里「已签占比门槛」改 0 |
| 有活动但签不上 | 码/令牌/坐标缺失或已结束 | 让用户点「自检」，把 5–8 行日志发出来 |

排错顺序：**先看有没有 `logs\run.log`** → 再看有没有「检测到签到活动」→ 最后看提交结果。
「没检测到」通常是课程或教学班选错，不是程序坏了。

---

## 6. 不要做的事

- 不要把 `duifenyi.ini`、`logs\run.log` 上传到公开的地方（含凭证）。
- 不要修改用户的系统代理/安全软件设置来"绕过"拦截；被拦就说明原因让用户决定。
- 不要为了让程序跑起来而关闭杀毒软件。
- 不要承诺"一定能签上"：能否签到取决于服务端是否下发活动与签到要素。
