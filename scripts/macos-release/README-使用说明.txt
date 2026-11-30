奶蛙 macOS 安装包

需要 macOS 14 Sonoma 或更新版本。App 已包含 Python、Qt、动画和音频素材，不需要安装 Python、Git 或 Xcode。

选择安装包：
- Apple Silicon（M1/M2/M3/M4 等 M 系列）：选择 arm64。
- Intel Mac：选择 x86_64。
- 可在苹果菜单 → 关于本机查看芯片类型。

安装：
1. 解压 ZIP，把 NaiwaDeleter.app 拖入「应用程序」文件夹。
2. 在解压的文件夹里双击 Install Finder Menu.command。它会安装 Finder 快速操作并启动 App。
3. 在 Finder 里右键一个文件 → 快速操作 / 服务 → 召唤奶蛙吃掉它。

首次打开：
App 使用本地临时签名，尚未经过 Apple 公证。若 macOS 提示无法验证开发者，请先尝试打开一次，再到「系统设置 → 隐私与安全性」中找到对应的提示并选择「仍要打开」。安装菜单的 .command 文件被拦截时，也可按相同步骤打开。

使用：
启动 App 后只会出现菜单栏图标；通过 Finder 右键菜单召唤时，奶蛙才会出场。
点「是」会把选中的文件移入废纸篓；点「不是」或等待超时会保留文件。
召唤时让鼠标留在目标文件附近，奶蛙会使用鼠标位置定位。
退出：菜单栏奶蛙图标 → 退出奶蛙。
快速操作未出现：系统设置 → 通用 → 登录项与扩展 → Finder 扩展，确认启用「召唤奶蛙吃掉它」；不同 macOS 版本也可能在「隐私与安全性 → 扩展」中。

卸载：
双击 Uninstall Finder Menu.command 移除右键菜单；退出 App 后可把 App 移到废纸篓。
如果移动了 App，重新运行 Install Finder Menu.command 更新菜单所记录的位置。

如果双击 .command 后未运行，可在终端执行：
bash "/安装包所在目录/Install Finder Menu.command"

本安装包的构建和演示经过验证；Apple Silicon 版由原生 ARM 构建机生成。不同桌面环境下的实际 Finder 交互仍可能有差异。
