# 产线烧录 SPIOS（BPI-AI2H / BPI-AI2N）

准备：一张与板型相同、标有本批批准版本的 SD 工位卡（由工程员按[制作 SD 工位卡](sd-boot-flash.md)准备），一台 HDMI 显示器，一个 USB 鼠标。已经写好本版 spiloader 的板子从第 2 节开始。

## 1. 空板先烧 spiloader

板子断电，用 USB 线把下载串口接到工位电脑，**DSW1 第 4 位拨到 OFF、第 5 位拨到 ON**，然后上电。按[串口单独烧写 spiloader](spiloader-serial.md#2-写入)运行本工位的工具：Linux 双击 `tools/linux_pc/flash-spiloader.sh`，Windows 用 Tera Term Macro 打开本板的 `.ttl` 宏，按提示按一次 **RESET**。

出现 **Spiloader programmed.** 后断电。如果显示错误、**Stopped** 或 **Programming stopped**，保留画面，交给工位负责人。

## 2. 插卡启动 SPIOS

板子断电，把 **DSW1 第 4、5 位都拨到 OFF**，插入本板型的工位 SD 卡。松开 **REC** 键，上电。等 HDMI 出现 SPIOS 首页，确认左上角的板名与实物一致。

## 3. 在屏幕上烧写板载 Flash

1. 保持卡插在板上。点 **System info → About SPIOS → Update SPIOS → Local storage**，选工位 **SD 卡第一分区**。
2. 等待文件检查。出现 **Update SPIOS firmware?** 后，核对板型和目标版本与工位卡标签一致。当前版本与目标版本相同也可以继续。
3. 点 **Write firmware to SPI flash**。保持供电，等屏幕显示 **SPIOS update verified**，表示本次写入的分区都已回读通过。如果显示错误，保留画面，把板子交给工位负责人。

这里必须选 **Local storage**。如果改选 **Network update**，因为工位卡和服务器上的版本相同，界面会显示 **SPIOS is up to date**，不会写入 Flash。

## 4. 拔卡，确认板子能独立启动

返回首页，点右上角电源图标，选 **Power off**，在确认页再点一次 **Power off**。关机后断电，拔出工位 SD 卡，再上电。如果板上 eMMC 已经装了操作系统，按住 **REC** 键（载板上两个 USB Host 接口之间）再上电，保持 3 秒后松开，进入 SPIOS。

HDMI 应再次显示 SPIOS 首页。点 **System info → About SPIOS**，确认版本与工位卡标签一致。拔卡后无法启动或版本不符的板子，标记为待处理。
