# 在 Armbian 下烧录整片 SPI Flash

适用于能启动 Armbian 的 BPI-AI2H 或 BPI-AI2N。会覆盖整颗 64 MiB SPI Flash，包括 spiloader 和已保存的 U-Boot env。先从救援 SD 卡或其他启动盘进入目标板的 Armbian，接好 HDMI 显示器，供烧录后检查用。以下命令都在**这块板的 Armbian 终端**执行。

## 1. 安装依赖，领取工具

```sh
sudo apt install git python3 minisign mtd-utils
cd ~
git clone --branch bpi-renesas https://github.com/Dangku/spios.git
```

离线工位可以直接复制工程员提供的 `spios` 目录，保留完整的 `tools/`，其中已带烧录脚本与更新公钥。

## 2. 放好发布包并验包

以下按 AI2H 举例，AI2N 将路径和文件名中的 `ai2h` 换成 `ai2n`。从 Release 领取本板的 tar 和同名校验文件，原样放到 `~/spios/out/bpi-ai2h/`；缺少目录时先执行 `mkdir -p ~/spios/out/bpi-ai2h`。如果已在本机构建并签发，这一步已经完成。

```text
spios/
├── tools/linux_board/flash-spios.sh
├── tools/keys/spios-update.pub
└── out/bpi-ai2h/
    ├── spios-ai2h-v1.0-rc44.tar
    └── spios-ai2h-v1.0-rc44.tar.sha256
```

```sh
cd ~/spios/out/bpi-ai2h
sha256sum -c spios-ai2h-v1.0-rc44.tar.sha256
```

看到 `spios-ai2h-v1.0-rc44.tar: OK` 才继续。校验失败时，重新领取同一板型、同一版本的 tar 和校验文件。

## 3. 烧录

```sh
cd ~/spios
sudo sh tools/linux_board/flash-spios.sh
```

脚本从设备树识别本板，读取 `out/bpi-<板型>/` 中唯一的 tar。验签、核对板型后打印 `Factory image SHA-256`，然后提示 `Type ai2h to proceed:`。输入板型并回车，保持供电。

## 4. 确认完成

1. 终端依次打印 `Verified user`、`Verified env`、`Verified fip`、`Verified bl2`、`Verified spiloader`，然后回到命令提示符。这五行是各分区写入后的回读结果。
2. 执行 `sudo poweroff`。关机后断电，拔掉救援 SD 卡和其他能启动的外接盘，再按[冷启动检查](README.md#写入后的冷启动检查)上电，核对版本为 `v1.0-rc44`。如果 eMMC 里有能启动的系统，板子会先进入那个系统，此时断电，按住 [REC 键](README.md#如何进入-spios)再上电，保持 3 秒后松开，即可进入 SPIOS。

## 其他用法

| 需要做的事 | 在 `~/spios` 执行 |
| --- | --- |
| 使用其他位置的 tar，或目录里有多个 tar | `sudo sh tools/linux_board/flash-spios.sh /mnt/usb/spios-ai2h-v1.0-rc44.tar` |
| 只验签和检查发布包，不打开 Flash | `sh tools/linux_board/flash-spios.sh --check` |
| 不擦写，只把板载 Flash 与发布包逐区比对 | `sudo sh tools/linux_board/flash-spios.sh --verify` |
