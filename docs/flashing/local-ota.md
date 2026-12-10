# 从 SD 卡或 U 盘本地更新 SPIOS

板子已经能进入 SPIOS 首页时使用。可以断网操作，允许同版重装和升级，不接受比当前运行版本更旧的包。

## 1. 在电脑上准备数据盘

1. 领取本板的 `spios-ai2h-v1.0-rc47.tar` 和同名 `.sha256`，放在同一个目录，然后在该目录执行：

   ```sh
   sha256sum -c spios-ai2h-v1.0-rc47.tar.sha256
   ```

   看到 `OK` 才继续。

2. 插入 FAT32 或 ext4 格式的 SD 卡或 U 盘，记下挂载目录（下例为 `/mnt/card`），把 tar 解到盘的根目录：

   ```sh
   tar -xf spios-ai2h-v1.0-rc47.tar -C /mnt/card
   ```

   盘的根目录应直接看到下面三个文件，`.img.gz` 保持压缩状态：

   ```text
   SD 卡或 U 盘根目录/
   ├── spios-ai2h-v1.0-rc47-factory.img.gz
   ├── spios-update.json
   └── spios-update.json.minisig
   ```

3. 安全弹出数据盘。SD 工位卡上已经有这三个文件，可以直接当数据盘使用。

## 2. 在板上更新

1. 板子进入 SPIOS 首页后，插入数据盘。点 **System info → About SPIOS → Update SPIOS → Local storage**，选择数据盘所在的分区。
2. 等板子验签并检查镜像。在 **Update SPIOS firmware?** 页核对板型、目标版本和 `Partitions`。板上 BL2、FIP 与新版相同时只写 `user`，env 保留；不同时写 `user, fip, bl2`，并提示会清除已保存的 U-Boot env。[写入范围](README.md#写入范围)
3. 点 **Write firmware to SPI flash**，保持供电，等出现 **SPIOS update verified**。
4. 关机，拔掉数据盘，再上电，按[冷启动检查](README.md#写入后的冷启动检查)核对版本为 `v1.0-rc47`。

## 出错时

| 提示 | 处理 |
| --- | --- |
| 找不到清单，或签名、长度、SHA-256 不符 | 三个文件必须在同一分区的根目录，并且来自同一个 tar。重新解包后再试 |
| `... is older than installed ...` | 包的版本比正在运行的 SPIOS 旧，本地更新不接受降级 |
| `insufficient RAM to stage SPIOS firmware` | 板上可用内存不够暂存镜像。重启后直接进入更新，不要先打开其他功能 |
