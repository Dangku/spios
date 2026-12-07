# SPIOS 烧录工具

| 工位 | 启动哪个文件 | 默认读取的板型产物 |
| --- | --- | --- |
| Linux 电脑，串口写空板首段 | [linux_pc/flash-spiloader.sh](linux_pc/flash-spiloader.sh)，需 Python 3 与 pyserial | 选择板型后，读取 `out/bpi-<板型>/components/bootloader/spiloader-bananapi-<板型>.srec` 和同目录 SHA256SUMS |
| Windows 电脑，串口写空板首段 | 用 Tera Term Macro 打开 [AI2H](windows_pc/ai2h-spiloader.ttl) 或 [AI2N](windows_pc/ai2n-spiloader.ttl) 宏 | 同板的 spiloader S-record |
| 目标板已运行 Armbian，写整片 NOR | [linux_board/flash-spios.sh](linux_board/flash-spios.sh) | 按实际板型读取 `out/bpi-<板型>/` 中唯一的发行 tar，也可直接传入 tar 路径 |

以上路径从 SPIOS 项目目录起算。构建电脑上，工具直接使用本次输出。准备另一台工位时，复制完整的 `tools/`，其中已包含[整片镜像验签公钥](keys/spios-update.pub)，将选定板型的输出目录放在同级的 `out/` 下。串口工位使用的原版 Flash Writer 已在 `tools/flash-writer/` 内。自定义输出位置时将环境变量 `OUT` 指向包含各个 `bpi-*` 目录的绝对路径。

[串口单烧 spiloader](../docs/flashing/spiloader-serial.md) · [空板产线操作](../docs/flashing/factory-sd-sop.md) · [SD 工位卡制作](../docs/flashing/sd-boot-flash.md) · [Armbian 整片烧录](../docs/flashing/armbian-flash.md)
