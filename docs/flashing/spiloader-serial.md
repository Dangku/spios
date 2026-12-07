# 串口单独烧写 spiloader

适用于 BPI-AI2H 和 BPI-AI2N。新板的 SPI Flash 为空，或者 spiloader 已损坏、板子无法启动时，用工位电脑通过下载串口把 spiloader 写到 SPI Flash 偏移 `0`。工具先把原版 Flash Writer 送入板子内存，再用一次 `XLS2` 命令写入 spiloader。**只写 spiloader 一个区**，BL2、FIP、env 和 SPIOS 保持原样。写完后，再按[产线烧录](factory-sd-sop.md)第 2 节插入 SD 工位卡烧写其余部分。

## 准备

| 项目 | 要求 |
| --- | --- |
| 工位电脑 | Linux：Python 3 和 pyserial（`sudo apt install python3-serial`），当前用户能读写串口（属于 `dialout` 组，加组后重新登录）。Windows：安装 Tera Term，并装好下载串口的 USB 驱动 |
| 工具 | SPIOS 项目的 `tools/` 目录，原版 Flash Writer 已在 `tools/flash-writer/<板型>/` 内。[工具入口](../../tools/README.md) |
| 固件 | 本板的 `out/bpi-<板型>/components/bootloader/spiloader-bananapi-<板型>.srec` 和同目录的 `SHA256SUMS`。工具写入前会核对摘要。另一台工位电脑上要保持 `tools/` 和 `out/` 同级；放在其他位置时，用环境变量 `OUT` 指向包含 `bpi-*` 目录的路径 |
| 连线 | 用 USB 线把板子的下载串口接到工位电脑，115200 8N1 |

串口只传输 Flash Writer 和 spiloader 两个文件，按 115200 计，AI2H 约 33 秒，AI2N 约 74 秒，另加握手和擦写时间。

## 1. 进入下载模式

板子断电，将 **DSW1 第 4 位拨到 OFF、第 5 位拨到 ON**，接好下载串口，给板子上电，等电脑识别出串口（Linux 一般为 `/dev/ttyUSB0` 或 `/dev/ttyACM0`，Windows 为某个 COM 口）。

## 2. 写入

### Linux 工位

在文件管理器中打开 `tools/linux_pc`，双击 **flash-spiloader.sh**，选择**在终端中运行**。

1. 按板子型号选 **1（BPI-AI2H）** 或 **2（BPI-AI2N）**。只接了一个 USB 串口时会自动选用它；有多个时，选本工位下载口的编号。
2. 终端显示 `press RESET now` 后，按一次板上的 **RESET**。
3. 依次出现 `Boot ROM download handshake received.`、`Flash Writer started on RZ/V2H`（AI2N 为 `RZ/V2N`）和 `spiloader TX` 进度。保持供电，不要再按 RESET。
4. 出现 **Spiloader programmed.** 后按回车关闭窗口，给板子断电。

也可以从包含 `tools/` 的目录打开终端，带参数运行：

```sh
cd tools/linux_pc
sh flash-spiloader.sh ai2h --serial /dev/ttyUSB0
```

### Windows 工位

1. 首次在这台电脑上使用时，用记事本打开 `tools/windows_pc` 中本板的宏（AI2H 为 `ai2h-spiloader.ttl`，AI2N 为 `ai2n-spiloader.ttl`），把第 2 行 `com_port = '3'` 改成本工位下载口的 COM 号，保存。
2. 双击本板的宏，用 **Tera Term Macro** 打开。
3. 在 **Download mode** 提示框核对板型和 COM 口，点 **OK**，然后按一次板上的 **RESET**。
4. 保持供电，等 **Done** 窗口显示 **Spiloader programmed.**，点确定，给板子断电。

## 3. 切回正常启动

断电后把 **DSW1 第 4、5 位都拨回 OFF**。接下来：

- **新板**：按[产线烧录](factory-sd-sop.md)第 2 节插入 SD 工位卡，启动 SPIOS 并烧写 BL2、FIP 和 SPIOS。
- **只是 spiloader 损坏的板子**：板载 Flash 中其余部分没有变化，可以直接上电，按[冷启动检查](README.md#写入后的冷启动检查)确认。如果仍然无法启动，再用 SD 工位卡重新烧写。

## 出错时

| 现象 | 处理 |
| --- | --- |
| `No USB serial port detected` 或 **Cannot open the configured COM port** | 检查 USB 线和驱动。Linux 检查 `dialout` 权限；Windows 检查宏里的 COM 号 |
| `SHA-256 mismatch` 或 **Missing Flash Writer or invalid spiloader file** | `out/` 中的 spiloader 和 `SHA256SUMS` 不配套，或者 `tools/flash-writer/` 不完整。重新领取本板的构建产物 |
| 等待握手超时（`Download mode handshake ... timed out`） | DSW1 第 4 位应为 OFF、第 5 位为 ON。断电后重新上电，再按 RESET |
| `Identify chip` 超时，或 Product Code 不符 | 选的板型和实物不一致，重新选择板型 |
| **Stopped**、**Programming stopped**、`Verify Error` 或擦写失败 | 保留画面，交给工位负责人 |

Flash Writer 提示 `Clear OK?(y/n)` 时，工具会自动回答 `y`，先擦除 spiloader 所在范围再写入，不需要人工操作。
