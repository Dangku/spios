# SPIOS 烧录与更新指南

适用于 BPI-AI2H 和 BPI-AI2N。先从[双板共用的 GitHub Release](https://github.com/Dangku/spios/releases/tag/v1.0-rc48) 领取固件，按下表中的板子状态打开对应指南。

| 板子现在的状态 | 谁来操作 | 指南 |
| --- | --- | --- |
| 新板 SPI Flash 为空，或 spiloader 已损坏 | 产线操作员 | [产线烧录：串口写 spiloader，再插 SD 工位卡烧写 SPIOS](factory-sd-sop.md) |
| 只需要补写或修复 spiloader | 工位负责人 | [串口单独烧写 spiloader](spiloader-serial.md) |
| 已写好 spiloader，等待烧写 SPIOS | 产线操作员 | [产线烧录](factory-sd-sop.md)，从第 2 节开始 |
| 能启动 Armbian | 工程员 | [在 Armbian 下烧录整片 SPI Flash](armbian-flash.md) |
| 能进入 SPIOS，更新包在 SD 卡或 U 盘上（可以同版重装） | 操作员 | [本地 OTA](local-ota.md) |
| 能进入 SPIOS 且已联网，服务器上有更高版本 | 操作员 | [网络 OTA](network-ota.md) |

产线开工前，工程员先按[制作 SD 工位卡](sd-boot-flash.md)为每种板型准备卡片。烧录工具的入口见 [tools](../../tools/README.md)。

## 如何进入 SPIOS

适用于 BPI-AI2H 和 BPI-AI2N。接好 HDMI 显示器，DSW1 第 4、5 位都在 **OFF**。

| 想要的结果 | 操作 |
| --- | --- |
| 板上没有可启动的系统 | 直接上电。U-Boot 依次尝试 SD、NVMe、USB、eMMC，都无法引导时自动进入板载 SPIOS。 |
| 板上已有系统，想直接进入板载 SPIOS | 断电，按住 **REC** 键再上电，保持 3 秒后松开。REC 键在载板上两个 USB Host 接口之间。 |
| 正在运行 Linux，想重启到板载 SPIOS | 执行 `sudo reboot spios`。只对这一次重启有效。 |
| 板载 SPIOS 未安装或无法启动 | 插入本板的 [SPIOS SD 启动卡](sd-boot-flash.md)，松开 REC 键上电。此时运行的是卡上的 SPIOS。 |

- **REC 键**只在 U-Boot 启动时检测一次。接了调试串口时，看到 `SPIOS requested` 就可以松开。如果仍进入了其他系统，断电后重试。
- **`reboot spios`** 需要当前系统的内核和设备树支持。如果重启后仍回到原系统，改用 REC 键。
- 前三种方式都要求板载 SPI Flash 已写入 SPIOS。如果 SD 卡或 eMMC 带有较旧的 U-Boot，REC 键和 `reboot spios` 可能无效。遇到这种情况，先拔掉 SD 卡再试。

## 各指南使用的文件

RC45 的工位需要两部分：从 Release 正文的「下载烧录工具和手册」链接解压工具包，保留其中的 `docs/flashing/` 和 `tools/`；从同一 Release 的 Assets 领取本板固件。公开 Release 可用浏览器直接下载。可在联网电脑取齐后复制到离线工位。

**准备完整工位。** 以下命令在 Linux 电脑上、工具包里能看到 `tools/` 的目录执行，需已登录 GitHub CLI。将第一行设为实际板型 `ai2h` 或 `ai2n`。在新解压的工具目录运行，避免混入旧版固件。

```bash
board=ai2h
base=spios-$board-v1.0-rc48
out=out/bpi-$board
loader=$out/components/bootloader
mkdir -p "$loader" "$out/sdboot"
gh release download v1.0-rc48 -R Dangku/spios -D "$out" \
  -p "$base.tar" -p "$base.tar.sha256" -p "$base-sdboot.tar.gz" \
  -p "spiloader-bananapi-$board.srec" -p SHA256SUMS
(cd "$out" && sha256sum -c --ignore-missing SHA256SUMS && sha256sum -c "$base.tar.sha256")
cp "$out/spiloader-bananapi-$board.srec" "$out/SHA256SUMS" "$loader/"
tar -xzf "$out/$base-sdboot.tar.gz" -C "$out/sdboot"
(cd "$out/sdboot" && sha256sum -c SHA256SUMS)
```

每条命令成功、所有领取的文件显示 `OK` 后继续。Windows 工位也可在浏览器下载本板 `.srec` 和 Release 的 `SHA256SUMS`，放进工具目录下的 `out/bpi-<板型>/components/bootloader/`；用 `Get-FileHash -Algorithm SHA256` 核对 srec 后按[串口指南](spiloader-serial.md)运行宏。串口工具随附本板 Flash Writer。仅做本地更新的板子只需[工厂 tar 和同名校验文件](local-ota.md)。

| 文件 | 用途 |
| --- | --- |
| `spios-ai2h-v1.0-rc48.tar` 和同名 `.sha256` | 发布包，内含三个文件：压缩整片镜像 `spios-ai2h-v1.0-rc48-factory.img.gz`、更新清单 `spios-update.json`、签名 `spios-update.json.minisig`。Armbian 烧录工具直接读取 tar。SD 工位卡、本地 OTA 和网络 OTA 都使用解出来的三个文件。 |
| `boot.scr`、`spios-ai2h-v1.0-rc48.itb` 和同名 `.sha256` | 从 SD 卡运行 SPIOS，只在 SD 工位卡上使用 |
| `components/bootloader/bpi-ai2h-512b.img.gz` | SD 卡启动区（BL2 + FIP），写在空板工位卡的扇区 1 |
| `components/bootloader/spiloader-bananapi-ai2h.srec` | 串口工位写入的 spiloader |

## 写入范围

SPI Flash 有 64 MiB，分五个区：spiloader（`0x0`）、BL2（`0x20000`）、FIP（`0x60000`）、U-Boot env（`0x7E0000`）、SPIOS（`0x800000`）。

- **Armbian 整片烧录**写入全部五个区，env 会恢复为擦除状态。
- **SPIOS 菜单中的本地 OTA 和网络 OTA**每次都写入 SPIOS。BL2、FIP 只在板上内容与新版不同时一起写入，同时清除已保存的 U-Boot env；相同则跳过，env 保留。默认构建不写 spiloader。确认页的 `Partitions` 一行就是本次要写的区。
- 升级由板上正在运行的 SPIOS 执行。RC46 及更早的版本不做比较，会写入 SPIOS、BL2、FIP，并清除 env。

## 写入后的冷启动检查

1. 关机、断电，拔掉 SD 工位卡或数据盘。正常启动时，DSW1 第 4、5 位都在 **OFF**。
2. 上电进入板载 SPIOS。如果板上有可以启动的系统盘，按住 **REC** 键再上电。[进入 SPIOS 的方式](#如何进入-spios)
3. 接了调试串口时，应看到 `run boot_spios`，以及从 SPI 偏移 `0x800000` 读取 FIT 后的 `Read: OK`。
4. 在 HDMI 首页打开 **System info → About SPIOS**，核对版本。
