"""程序入口：在 pywebview 中启动对分易自动签到。

**为什么 webview 要延迟导入**：pywebview 在 Windows 上依赖 pythonnet 加载
``Python.Runtime.dll``。从网上下载的 zip 解压出来的文件带「网络下载标记」
（Mark-of-the-Web），.NET 会以「远程来源」为由拒绝加载该程序集，表现为弹窗
``Failed to resolve Python.Runtime.Loader.Initialize``，而且崩在写日志之前，
用户与开发者都拿不到任何线索。

因此这里先装日志钩子、清掉本目录的下载标记，再导入 webview；导入失败也能留下
可读的日志与中文提示。``--selftest`` 用于不启界面的冒烟检查（CI/排错用）。
"""

from __future__ import annotations

import ctypes
import os
import sys
import traceback

from duifene import __version__
from duifene.bridge import Bridge
from duifene.runlog import FileLog, default_log_path, install_crash_hooks
from duifene.settings import Settings

# 窗口与加载覆盖层共用的底色，保证揭幕时无跳色。
_BACKGROUND = "#f7f9f9"


def app_dir() -> str:
    """程序所在目录：冻结后是 exe 目录，源码运行时是项目根目录。

    配置文件、日志与「网络下载标记」都以它为基准，绝不能跟随当前工作目录——
    用户从快捷方式、命令行或别处双击启动时，CWD 可能完全不同。
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(*parts: str) -> str:
    """解析随程序分发的静态资源路径，返回绝对路径。

    PyInstaller 冻结后资源被解包到 ``sys._MEIPASS``；源码运行时相对脚本目录。
    """
    base = getattr(sys, "_MEIPASS", app_dir())
    return os.path.join(base, *parts)


def clear_motw(base: str) -> int:
    """删除目录下所有文件的 ``Zone.Identifier`` 数据流（网络下载标记）。

    Returns:
        实际清掉标记的文件数。

    Windows 会给「从浏览器下载的压缩包」解出来的每个文件挂上
    ``Zone.Identifier``，.NET 据此把程序集当作远程来源拒绝加载。删掉这个数据流
    等价于右键属性里点「解除锁定」，但不需要用户操作。

    失败（只读目录、文件被占用等）静默跳过：这一步是尽力而为，清了几个算几个。
    """
    if sys.platform != "win32":
        return 0
    try:
        delete_file = ctypes.windll.kernel32.DeleteFileW
        delete_file.argtypes = (ctypes.c_wchar_p,)
        delete_file.restype = ctypes.c_int
    except (AttributeError, OSError):
        return 0
    removed = 0
    for root, _dirs, files in os.walk(base):
        for name in files:
            stream = os.path.join(root, name) + ":Zone.Identifier"
            try:
                if delete_file(stream):
                    removed += 1
            except OSError:
                continue
    return removed


def _warn_startup_failure(detail: str) -> None:
    """界面起不来时的模态提示：必须让用户知道下一步该做什么。"""
    message = (
        "程序启动失败：界面运行库（pythonnet / WebView2）没能加载。\n\n"
        "最常见的原因是压缩包是「从网上下载」的，Windows 给解压出来的文件加了"
        "网络下载标记，.NET 拒绝加载。\n\n"
        "请依次尝试：\n"
        "1. 右键那个 zip → 属性 → 勾选「解除锁定」→ 确定，然后重新解压；\n"
        "2. 或把解压出来的整个文件夹挪到 D 盘等非系统目录再运行；\n"
        "3. 确保系统已安装 .NET Framework 4.7.2 或更高（Win10 1803+ 通常自带）；\n"
        "4. 仍然不行，把 logs\\run.log 的内容发出来。\n\n"
        f"详细信息：\n{detail[:800]}"
    )
    try:
        ctypes.windll.user32.MessageBoxW(None, message, "启动失败", 0x10)
    except Exception:  # noqa: BLE001
        print(message, file=sys.stderr)


def _import_webview(log: FileLog):
    """导入 pywebview（连带 pythonnet）；失败时记日志 + 弹提示，返回 None。"""
    try:
        import webview  # noqa: F401 - 延迟导入，见模块文档
    except Exception:  # noqa: BLE001
        detail = traceback.format_exc()
        log.write("CRASH", detail)
        _warn_startup_failure(detail.strip().splitlines()[-1])
        return None
    return webview


# WebView2 运行时在注册表中的四个安装通道（正式版 / Beta / Dev / Canary）
_WEBVIEW2_CLIENT_KEYS = (
    "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
    "{2CD8A007-E189-409D-A2C8-9AF4EF3C72AA}",
    "{0D50BFEC-CD6A-4F9A-964C-C7416E3ACB10}",
    "{65C35B14-6C1D-4122-AC46-7148CC9D6497}",
)


def _has_webview2() -> bool:
    """检测 WebView2 运行时是否已安装（仅 Windows 需要）。"""
    if sys.platform != "win32":
        return True
    import winreg

    for client_key in _WEBVIEW2_CLIENT_KEYS:
        for root, prefix in (
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE"),
        ):
            try:
                with winreg.OpenKey(
                    root, rf"{prefix}\Microsoft\EdgeUpdate\Clients\{client_key}"
                ) as key:
                    version, _ = winreg.QueryValueEx(key, "pv")
            except OSError:
                continue
            if version and version != "0.0.0.0":
                return True
    return False


def _warn_missing_webview2() -> None:
    """弹出模态提示，告知需安装 WebView2 运行时。"""
    message = (
        "未检测到 Microsoft Edge WebView2 运行时，程序无法正常显示界面。\n\n"
        "请下载并安装 WebView2Setup.exe 后重试：\n"
        "https://developer.microsoft.com/microsoft-edge/webview2/\n\n"
    )
    try:
        import ctypes as _ctypes

        _ctypes.windll.user32.MessageBoxW(None, message, "缺少运行环境", 0x10)
    except Exception:
        print(message, file=sys.stderr)


def _install_loading_overlay(window) -> None:
    """WebView2 冷启动期间在窗体上盖一层原生加载画面。

    Windows 后端下客户区完全由 WebView2 控件占据，其内核进程冷启动 + 首次
    导航期间会绘制一块空白画布；把窗体背景设成任何颜色都盖不住它，因为空白
    来自控件自身。这里在控件之上叠加一个原生 ``Label``，用 ``before_show``
    时机装好，等 ``loaded``（页面已绘制）再移除，从而消除启动白屏。
    非 Windows 或后端不同时静默跳过，退化为原有行为。
    """
    try:
        from System import Action
        from System.Drawing import ColorTranslator, ContentAlignment, Font
        from System.Windows.Forms import DockStyle, Label, Timer

        form = window.native
        overlay = Label()
        overlay.Dock = DockStyle.Fill
        overlay.BackColor = ColorTranslator.FromHtml(_BACKGROUND)
        overlay.ForeColor = ColorTranslator.FromHtml("#536471")
        overlay.Font = Font("Microsoft YaHei UI", 11)
        overlay.Text = "正在加载…"
        overlay.TextAlign = ContentAlignment.MiddleCenter
        form.Controls.Add(overlay)
        overlay.BringToFront()

        removed = False

        def _detach() -> None:
            # 仅在 UI 线程执行：WinForms 控件必须在创建它的线程上增删。
            try:
                form.Controls.Remove(overlay)
                overlay.Dispose()
            except Exception:
                pass

        def _remove() -> None:
            nonlocal removed
            if removed:
                return
            removed = True
            # pywebview 在后台线程触发 loaded，须切回 UI 线程再动控件。
            try:
                form.BeginInvoke(Action(_detach))
            except Exception:
                _detach()

        # loaded 在 WebView2 的 NavigationCompleted 之后触发，此时页面已绘制，
        # 揭开覆盖层不会露出二次白屏。
        window.events.loaded += _remove

        # 兜底：若 WebView2 初始化失败、始终不来 loaded，覆盖层会在超时后自动
        # 揭开，避免窗口被永久遮挡。Timer 在 UI 线程触发，移除控件是线程安全的。
        watchdog = Timer()
        watchdog.Interval = 15000
        watchdog.Tick += lambda *_: (watchdog.Stop(), _detach())
        watchdog.Start()
    except Exception:
        pass


def selftest() -> int:
    """不启界面的冒烟自检：清理下载标记 + 导入 pythonnet，结果写日志。

    打包后没有控制台，退出码就是结论：0 通过 / 1 失败，细节看 ``logs\\run.log``。
    """
    log = FileLog(default_log_path())
    install_crash_hooks(log)
    log.write("info", f"自检模式 v{__version__}，目录 {app_dir()}")
    removed = clear_motw(app_dir())
    log.write("info", f"清理网络下载标记：{removed} 个文件")
    if _import_webview(log) is None:
        return 1
    log.write("info", "webview / pythonnet 加载成功，界面具备启动条件")
    return 0


def main(argv: list[str] | None = None) -> int:
    """创建窗口并进入 pywebview 事件循环。"""
    args = list(sys.argv[1:] if argv is None else argv)
    if "--selftest" in args:
        return selftest()

    # windowed 构建没有 stderr：先把未捕获异常接到日志文件，否则启动期崩溃
    # 表现为「双击没反应」，用户与开发者都拿不到任何信息。
    log = FileLog(default_log_path())
    install_crash_hooks(log)
    removed = clear_motw(app_dir())
    if removed:
        log.write("info", f"已解除 {removed} 个文件的「网络下载」标记，避免 pythonnet 拒绝加载")

    webview = _import_webview(log)
    if webview is None:
        return 1
    if not _has_webview2():
        _warn_missing_webview2()
        return 1
    bridge = Bridge(Settings())
    window = webview.create_window(
        title=f"对分易自动签到 v{__version__}",
        url=resource_path("web", "index.html"),
        js_api=bridge,
        width=1000,
        height=660,
        min_size=(1000, 660),
        resizable=False,
        # 无边框：去掉系统标题栏与描边，由前端自绘顶栏（含最小化/关闭）。
        frameless=True,
        # easy_drag=False：该开关会在 window 上挂全局 mousedown 监听，导致
        # 整个窗口都能拖动。这里关掉它，改用 pywebview 另一套机制——
        # document.body 上无条件挂载的处理器只认 .pywebview-drag-region 元素，
        # 因此仅顶栏（带该类）可拖，页面其余区域不可拖。
        easy_drag=False,
        background_color=_BACKGROUND,
    )
    bridge.set_window(window)
    window.events.before_show += lambda: _install_loading_overlay(window)
    webview.start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
