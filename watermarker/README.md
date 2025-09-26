# Watermarker 桌面应用

跨平台(Windows/Mac)批量图片加水印工具，使用 PySide6 + Pillow。

## 功能特性
- 导入：单图/多选/文件夹递归，缩略图列表展示
- 支持格式输入：JPEG, PNG(含透明), BMP, TIFF；输出：PNG / JPEG(可调质量)
- 文本水印：内容、字号、透明度、颜色、九宫格定位、拖拽任意位置、旋转、模板保存
- 图片水印：PNG等图片作为水印，缩放、透明度、旋转
- 实时预览：所有调整即时渲染
- 布局：九宫格一键定位 + 自由拖拽 (自动切换为 custom)
- 模板：保存/加载/删除，自动加载上次退出时配置
- 批量导出：命名策略（原名/前缀/后缀）、防止覆盖原目录、进度条与取消
- 状态持久化：窗口尺寸、最近目录

## 安装与运行
```bash
pip install -r requirements.txt
python -m watermarker.watermarker.app
```

## Windows 可执行文件打包与发布

### 本地打包
在 `watermarker` 目录下执行：
```powershell
./build_win.bat
```
完成后生成 `dist/Watermarker/Watermarker.exe`。

### GitHub Actions 自动发布
已配置工作流 `.github/workflows/release.yml`：
- 推送符合 `v*` 格式的标签（如 `v0.1.0`）会触发构建
- 生成 `Watermarker-win64.zip` 并上传到对应 Release

发布步骤示例：
```powershell
git add .
git commit -m "feat: first release"
git tag v0.1.0
git push origin main --tags
```
等待 CI 完成后，到 GitHub Releases 页面下载 zip，解压运行 `Watermarker.exe` 即可。

### 目录内文件说明
`Watermarker.exe` 主程序，`PySide6` 等依赖会放在同一文件夹；`templates` 目录用于保存用户模板（首次运行可为空）。

### 常见问题
1. 双击无响应：尝试在 PowerShell 里运行查看报错：
  ```powershell
  .\Watermarker.exe
  ```
2. 缺少 VCRUNTIME / DLL：确保使用 GitHub Release 的官方打包结果，不要随意删除旁边的 dll / pyd。
3. 运行后界面空白：更新显卡驱动或在低端远程环境加变量：
  ```powershell
  set QT_QPA_PLATFORM=windows:software
  .\Watermarker.exe
  ```

### 后续可改进的发布点
- 加入版本号写入（--version 参数）
- 提供单文件（--onefile）构建模式
- 代码签名减少 SmartScreen 警告
- 增加便携式压缩包 SHA256 校验

### 单文件 (Onefile) 打包
若需要单个 `Watermarker.exe` 便于分发，可执行：
```powershell
cd watermarker
./build_onefile_win.bat
```
### 体积瘦身 (可选)

PySide6/Qt 默认会打包大量未使用的模块（3D, 多媒体, WebEngine 等），可以通过两种方式减小体积：

1. 目录模式后处理 (推荐安全做法)
  运行普通打包后执行：
  ```powershell
  .\shrink_dist_win.bat
  ```
  该脚本会：
  - 删除未用的 Qt 模块 (Qt3D*, QtCharts, QtMultimedia, WebEngine 等)
  - 删除除 zh_CN / en 之外的翻译文件
  - 去掉 .pdb 调试符号
  - 生成压缩包 `Watermarker-win64-slim.zip` 与 SHA256

2. 直接在 PyInstaller 命令里排除模块 (更激进，需要确认不使用)：
  在命令中添加：
  ```
  --exclude-module PySide6.Qt3DCore --exclude-module PySide6.Qt3DRender \
  --exclude-module PySide6.Qt3DInput --exclude-module PySide6.Qt3DLogic \
  --exclude-module PySide6.Qt3DAnimation --exclude-module PySide6.QtCharts \
  --exclude-module PySide6.QtDataVisualization --exclude-module PySide6.QtMultimedia \
  --exclude-module PySide6.QtMultimediaWidgets --exclude-module PySide6.QtWebEngineCore \
  --exclude-module PySide6.QtWebEngineWidgets --exclude-module PySide6.QtWebSockets \
  --exclude-module PySide6.QtPositioning --exclude-module PySide6.QtLocation \
  --exclude-module PySide6.QtPdf --exclude-module PySide6.QtSensors \
  --exclude-module PySide6.QtStateMachine --exclude-module PySide6.QtHelp \
  --exclude-module PySide6.QtTest --exclude-module PySide6.QtSql --exclude-module PySide6.QtNetwork
  ```
  注意：如果未来新增网络/多线程/多媒体相关功能，需要去掉对应排除项。

### 单文件进一步瘦身

单文件模式会把所有数据打包进一个 exe，进一步减小可以尝试：
1. 开启 UPX (需下载 UPX 并放入 PATH)：添加 `--upx-dir C:/path/to/upx`。
2. 排除未用模块 (同上 `--exclude-module` 列表)。
3. 使用 `--strip` (Linux/macOS 有效；Windows 影响有限)。

### 各版本说明
| 版本 | 说明 | 适用场景 |
|------|------|----------|
| Watermarker-win64.zip | 完整目录版 | 调试、需要查看依赖文件 |
| Watermarker-win64-slim.zip | 精简目录版 | 发布给普通用户，体积更小 |
| WatermarkerOnefile.exe | 单文件版 | 用户无需解压，双击即用 |

### 校验文件
CI 生成的 `checksums.txt` 包含各产物的 SHA256，可用于用户下载后验证：
```powershell
Get-FileHash .\WatermarkerOnefile.exe -Algorithm SHA256
```
确认输出哈希与文件中对应行一致。
或手动命令：
```powershell
pyinstaller --noconfirm --onefile ^
  --name Watermarker ^
  --add-data "watermarker/templates;watermarker/templates" ^
  --hidden-import Pillow ^
  -w watermarker/app.py
```
输出：`dist/Watermarker.exe`

注意：首次启动会自解压，速度稍慢；若需调试日志，去掉 `-w` 以显示控制台。

## 使用步骤
1. 左侧“添加图片/文件夹”导入素材
2. 切换“水印设置”标签：
   - 选择类型 text / image
   - 若文本：输入内容、调节字号/透明度/颜色
   - 若图片：选择水印图片，调节缩放/透明度
   - 使用旋转滑块调节角度
   - 通过预设选择九宫格位置或在预览中拖拽
3. 可在底部模板区域保存当前方案，随时加载
4. 在“导出设置”选择：输出格式、质量、输出目录、命名策略
5. 点击“批量导出”查看进度，可随时取消

## 命名策略示例
- original: photo.jpg -> photo.png / photo.jpg
- prefix:   wm_ + photo -> wm_photo.png
- suffix:   photo + _watermarked -> photo_watermarked.png

## 项目结构
```
watermarker/
  requirements.txt
  README.md
  watermarker/
    app.py
    core/
      models.py
      image_loader.py
      watermark_apply.py
      config_manager.py
      export_worker.py
    ui/
      main_window.py
      preview_widget.py
      watermark_panel.py
      export_panel.py
    templates/ (运行时生成模板JSON)
```

## 后续可扩展想法
- 文本字体选择、加粗/斜体
- 描边/阴影 UI 控件
- 尺寸缩放输出（按宽/高/百分比）
- EXIF 信息保留
- CLI 命令行模式

## 许可证
学习/教学示例用途。
