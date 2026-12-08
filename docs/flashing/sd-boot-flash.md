# 制作 SD 工位卡

由工程员在 Linux 电脑上制作，每种板型、每个版本各做一张。做好的卡交给产线按[产线烧录](factory-sd-sop.md)使用。工位卡做两件事：一是让 SPIOS 从卡上运行，二是提供写入板载 Flash 的本地更新包。全程可以离线完成。

工位卡分两种：

| 卡型 | 适用的板子 | 卡上内容 |
| --- | --- | --- |
| **空板工位卡**（产线默认） | 只写了 spiloader 的新板 | 扇区 1 的启动区（BL2 + FIP）+ FAT32 第一分区里的五个文件 |
| **普通工位卡** | 板载 Flash 中已有能读 SD 卡的 U-Boot | 只需 FAT32 第一分区里的五个文件 |

上电后，spiloader 依次尝试 SD、eMMC，最后才读 SPI，所以空板工位卡上的 BL2 和 FIP 会优先启动。

## 1. 领取并核对文件

把**同一板型、同一版本**的下列文件放进电脑上的同一个目录，例如 `~/spios-card/ai2h`。完成[工位准备](README.md#各指南使用的文件)后，从 `out/bpi-ai2h/sdboot/` 复制解出的文件，再从 `out/bpi-ai2h/` 复制工厂 tar 和同名校验文件到制卡目录；AI2N 将路径中的 `ai2h` 换成 `ai2n`。自行构建时，从 `out/bpi-ai2h/` 和其中的 `components/bootloader/` 取。

| 用途 | AI2H RC44 |
| --- | --- |
| SD 启动脚本 | `boot.scr` |
| 从 SD 运行的 SPIOS 及其校验文件 | `spios-ai2h-v1.0-rc44.itb`、`spios-ai2h-v1.0-rc44.itb.sha256` |
| 写入 Flash 的发布包及其校验文件 | `spios-ai2h-v1.0-rc44.tar`、`spios-ai2h-v1.0-rc44.tar.sha256` |
| 空板工位卡的启动区（普通工位卡不需要） | `bpi-ai2h-512b.img.gz` 及同目录的 `SHA256SUMS` |

两块板的启动脚本都叫 `boot.scr`，里面写死了板型、ITB 文件名和长度。换板型或换版本时，脚本和 ITB 要一起换。

在该目录打开终端执行：

```sh
cd ~/spios-card/ai2h
sha256sum -c spios-ai2h-v1.0-rc44.itb.sha256 spios-ai2h-v1.0-rc44.tar.sha256
sha256sum -c --ignore-missing SHA256SUMS
```

每一行都显示 `OK` 才继续。

## 2. 空板工位卡：分区并写启动区

普通工位卡跳过本节，只需一张第一分区为 FAT32 的卡。卡上如果已有其他系统的 `boot.scr`，换一张卡，以免覆盖原来的启动脚本。

插入 SD 卡，用 `lsblk` 找到卡的设备名。以下以 `/dev/sdX` 为例，**执行前换成实际设备名，确认不是电脑的系统盘**。下面的命令会清空整张卡：

```sh
sudo umount /dev/sdX?* 2>/dev/null
echo 'start=32768, type=c' | sudo sfdisk /dev/sdX
gzip -dc bpi-ai2h-512b.img.gz | sudo dd of=/dev/sdX bs=512 seek=1 conv=fsync
sudo mkfs.vfat -F 32 -n SPIOS /dev/sdX1
```

- `sfdisk` 在扇区 0 写 MBR，第一分区从 16 MiB 处开始。
- `dd` 从扇区 1 写入启动区，保留扇区 0 的 MBR，写入长度约 8 MiB，不会碰到 16 MiB 处的分区。
- 最后在第一分区建 FAT32 文件系统。

## 3. 复制五个文件

挂载卡的第一分区，例如用文件管理器打开它，或者执行 `sudo mount /dev/sdX1 /mnt`。然后：

1. 把 `boot.scr` 和 `spios-ai2h-v1.0-rc44.itb` 按原名复制到分区根目录。
2. 把 tar 里的三个文件解到同一个根目录，`.img.gz` 保持压缩状态。用命令行时执行 `sudo tar -xf spios-ai2h-v1.0-rc44.tar -C /mnt`。

打开卡，根目录应直接看到下面五个文件。两个 `.sha256` 文件留在电脑上即可。

```text
SD 卡第一分区（FAT32）
├── boot.scr
├── spios-ai2h-v1.0-rc44.itb
├── spios-ai2h-v1.0-rc44-factory.img.gz
├── spios-update.json
└── spios-update.json.minisig
```

卸载分区（`sudo umount /mnt`）或安全弹出，给卡贴上板型和版本标签。

## 4. 首张卡试用

每批第一张卡按[产线烧录](factory-sd-sop.md)第 2–4 节完整走一遍。接上调试串口可以看到以下标志：

| 阶段 | 串口应出现 | 异常时检查 |
| --- | --- | --- |
| 从卡启动 | `SPIOS SD test: loading spios-ai2h-v1.0-rc44.itb`，随后 HDMI 出现 SPIOS 首页 | 显示 `SPIOS requested`、`run boot_spios`，说明走了板载 SPI 路径：确认 REC 键已松开，断电重试。显示 `missing or wrong size`：脚本和 ITB 不配套。显示 `wrong device or board`：卡和板型不一致 |
| 拔卡后启动 | `run boot_spios`，从 SPI 偏移 `0x800000` 读取 FIT 后 `Read: OK` | 参考[冷启动检查](README.md#写入后的冷启动检查) |

从卡启动时，**About SPIOS** 显示的是卡上的版本，不是板载 Flash 里的版本。
